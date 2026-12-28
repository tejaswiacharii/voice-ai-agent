"""Transaction-safe booking, rescheduling and waiting-list allocation."""
import re

from sqlalchemy import text

from database.postgres import get_engine

SLOTS = ("09:00", "11:00", "14:00", "16:00")
TIME_PATTERN = re.compile(
    r"\b(\d{1,2})(?::(\d{2})\s*(am|pm)?|\s*(am|pm))\b"
)


def _run(conn, sql, **params):
    return conn.execute(text(sql), params)


def parse_request(preferred_time):
    """Returns (days from today, 'HH:MM'), or None if not clear."""
    value = (preferred_time or "").lower().replace(".", "")
    matches = TIME_PATTERN.findall(value)
    if "tomorrow" not in value or len(matches) != 1:
        return None

    hour, minute, suffix_a, suffix_b = matches[0]
    hour, suffix = int(hour), suffix_a or suffix_b
    if suffix == "pm" and hour < 12:
        hour += 12
    elif suffix == "am" and hour == 12:
        hour = 0
    elif not suffix and 1 <= hour <= 7:
        hour += 12

    days = 2 if "day after tomorrow" in value else 1
    return days, f"{hour:02d}:{minute or '00'}"


def is_do_not_call(customer_id):
    with get_engine().connect() as conn:
        return bool(_run(
            conn,
            "SELECT do_not_call FROM customers WHERE customer_id = :id",
            id=customer_id,
        ).scalar())


def _hand_off(state, reason):
    state["decision"] = "human_handoff"
    state["decision_reason"] = reason
    state["human_handoff"] = True
    state["handoff_reason"] = reason


def _add_to_schedule(conn, visit_id, decision, reason):
    _run(conn, "DELETE FROM final_schedule WHERE visit_id = :v", v=visit_id)
    _run(
        conn,
        "INSERT INTO final_schedule (visit_id, customer_id, technician_id, "
        "visit_date, slot, decision, reason) "
        "SELECT visit_id, customer_id, technician_id, visit_date, slot, "
        ":decision, :reason FROM visits WHERE visit_id = :v",
        v=visit_id, decision=decision, reason=reason,
    )


def _find_technician(conn, day, slot, current):
    return _run(
        conn,
        "SELECT technician_id FROM technicians t WHERE is_active "
        "AND NOT EXISTS (SELECT 1 FROM visits v "
        "  WHERE v.technician_id = t.technician_id AND v.visit_date = :day "
        "  AND v.slot = :slot AND v.status <> 'cancelled') "
        "ORDER BY (technician_id = :current) DESC, technician_id LIMIT 1",
        day=day, slot=slot, current=current,
    ).scalar()


def _fill_slot(conn, day, slot, technician_id):
    """Gives a freed slot to the best waiting-list customer."""
    person = _run(
        conn,
        "SELECT w.* FROM waiting_list w "
        "JOIN customers c ON c.customer_id = w.customer_id "
        "WHERE w.status = 'waiting' AND w.preferred_date = :day "
        "AND (w.preferred_slot IS NULL OR w.preferred_slot = :slot) "
        "AND NOT c.do_not_call "
        "ORDER BY w.priority LIMIT 1 FOR UPDATE OF w",
        day=day, slot=slot,
    ).mappings().first()
    if person is None:
        return None

    visit_id = _run(
        conn,
        "INSERT INTO visits (customer_id, technician_id, visit_date, slot, "
        "appliance_problem) VALUES (:c, :t, :day, :slot, :problem) "
        "RETURNING visit_id",
        c=person["customer_id"], t=technician_id, day=day, slot=slot,
        problem=person["appliance_problem"],
    ).scalar()
    reason = f"Waiting-list priority {person['priority']} filled a freed slot."
    _add_to_schedule(conn, visit_id, "waitlist_allocated", reason)
    _run(
        conn,
        "UPDATE waiting_list SET status = 'scheduled' WHERE waiting_id = :w",
        w=person["waiting_id"],
    )
    return f"{person['customer_id']} got the {slot} slot. {reason}"


def _book(conn, state, visit):
    """Confirms the visit, or moves it if a different time was asked for."""
    old_slot = f"{visit['slot']:%H:%M}"
    preferred = state.get("customer_details", {}).get("preferred_time")
    request = parse_request(preferred)

    if request is None and state["decision"] == "reschedule_visit":
        return _hand_off(state, "New day or time is not clear.")

    day, slot = visit["visit_date"], old_slot
    if request:
        days, slot = request
        day = _run(conn, "SELECT CURRENT_DATE + :n", n=days).scalar()

    if slot not in SLOTS:
        return _hand_off(state, f"{slot} is not a service slot.")

    moved = (day, slot) != (visit["visit_date"], old_slot)
    technician_id = visit["technician_id"]

    if moved:
        technician_id = _find_technician(conn, day, slot, technician_id)
        if technician_id is None:
            return _hand_off(state, f"The {slot} slot on {day} is full.")
        state["decision"] = "reschedule_visit"
        state["decision_reason"] = f"Technician is free on {day} at {slot}."
    else:
        state["decision"] = "confirm_visit"
        state["decision_reason"] = "Customer confirmed the booked slot."

    _run(
        conn,
        "UPDATE visits SET technician_id = :t, visit_date = :day, "
        "slot = :slot, status = 'confirmed' WHERE visit_id = :v",
        t=technician_id, day=day, slot=slot, v=visit["visit_id"],
    )
    _add_to_schedule(
        conn, visit["visit_id"], state["decision"], state["decision_reason"]
    )
    state["assigned_slot"] = f"{day} {slot}"
    state["assigned_technician"] = _run(
        conn,
        "SELECT name FROM technicians WHERE technician_id = :t",
        t=technician_id,
    ).scalar()

    if moved:
        filled = _fill_slot(
            conn, visit["visit_date"], old_slot, visit["technician_id"]
        )
        if filled:
            state.setdefault("messages", []).append(filled)


def apply_schedule(state):
    """Applies one decision inside a single database transaction."""
    customer_id = state.get("customer_id")

    with get_engine().begin() as conn:
        # Only one allocation runs at a time.
        _run(conn, "SELECT pg_advisory_xact_lock(42)")

        known = _run(
            conn,
            "SELECT 1 FROM customers WHERE customer_id = :id",
            id=customer_id,
        ).scalar()
        if not known:
            _hand_off(state, "Customer was not found.")
            return state

        visit = _run(
            conn,
            "SELECT * FROM visits WHERE customer_id = :id "
            "AND status <> 'cancelled' AND visit_date >= CURRENT_DATE "
            "ORDER BY visit_date LIMIT 1 FOR UPDATE",
            id=customer_id,
        ).mappings().first()

        _run(
            conn,
            "INSERT INTO call_responses (customer_id, visit_id, "
            "keypad_input, call_status, intent) "
            "VALUES (:c, :v, :k, :s, :i)",
            c=customer_id, v=visit["visit_id"] if visit else None,
            k=state.get("call_response"), s=state.get("call_status"),
            i=state.get("intent"),
        )

        decision = state["decision"]
        if decision == "do_not_call":
            _run(
                conn,
                "UPDATE customers SET do_not_call = TRUE "
                "WHERE customer_id = :id",
                id=customer_id,
            )
            return state

        changes = ("confirm_visit", "reschedule_visit", "cancel_visit")
        if visit is None:
            if decision in changes:
                _hand_off(state, "No active visit was found.")
            return state

        if decision == "cancel_visit":
            _run(
                conn,
                "UPDATE visits SET status = 'cancelled' WHERE visit_id = :v",
                v=visit["visit_id"],
            )
            _run(
                conn,
                "DELETE FROM final_schedule WHERE visit_id = :v",
                v=visit["visit_id"],
            )
            filled = _fill_slot(
                conn, visit["visit_date"], f"{visit['slot']:%H:%M}",
                visit["technician_id"],
            )
            if filled:
                state.setdefault("messages", []).append(filled)
            return state

        if decision in changes:
            _book(conn, state, visit)

        if state.get("human_handoff"):
            _run(
                conn,
                "UPDATE visits SET status = 'pending_review' "
                "WHERE visit_id = :v",
                v=visit["visit_id"],
            )

    return state