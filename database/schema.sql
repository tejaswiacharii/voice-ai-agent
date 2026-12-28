-- Demo schema. Running this again resets these tables.
DROP TABLE IF EXISTS final_schedule, call_responses, waiting_list,
    visits, customers, technicians CASCADE;

CREATE TABLE technicians (
    technician_id SERIAL PRIMARY KEY,
    name          TEXT NOT NULL UNIQUE,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    address     TEXT,
    language    TEXT NOT NULL DEFAULT 'english',
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE visits (
    visit_id          SERIAL PRIMARY KEY,
    customer_id       TEXT NOT NULL REFERENCES customers,
    technician_id     INT REFERENCES technicians,
    visit_date        DATE NOT NULL,
    slot              TIME NOT NULL
        CHECK (slot IN ('09:00', '11:00', '14:00', '16:00')),
    appliance_problem TEXT NOT NULL,
    status            TEXT NOT NULL DEFAULT 'scheduled'
        CHECK (status IN ('scheduled', 'confirmed', 'cancelled',
                          'pending_review', 'completed'))
);

-- One technician cannot have two active visits in the same slot.
CREATE UNIQUE INDEX uq_technician_slot
    ON visits (technician_id, visit_date, slot)
    WHERE status <> 'cancelled';

-- One customer cannot be booked twice in the same slot.
CREATE UNIQUE INDEX uq_customer_slot
    ON visits (customer_id, visit_date, slot)
    WHERE status <> 'cancelled';

CREATE TABLE waiting_list (
    waiting_id        SERIAL PRIMARY KEY,
    customer_id       TEXT NOT NULL REFERENCES customers,
    appliance_problem TEXT NOT NULL,
    preferred_date    DATE NOT NULL,
    preferred_slot    TIME,
    priority          INT NOT NULL,
    status            TEXT NOT NULL DEFAULT 'waiting'
        CHECK (status IN ('waiting', 'scheduled', 'removed'))
);

CREATE TABLE call_responses (
    response_id  SERIAL PRIMARY KEY,
    customer_id  TEXT NOT NULL REFERENCES customers,
    visit_id     INT REFERENCES visits,
    keypad_input TEXT,
    call_status  TEXT NOT NULL,
    intent       TEXT NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE final_schedule (
    schedule_id   SERIAL PRIMARY KEY,
    visit_id      INT NOT NULL UNIQUE REFERENCES visits,
    customer_id   TEXT NOT NULL REFERENCES customers,
    technician_id INT NOT NULL REFERENCES technicians,
    visit_date    DATE NOT NULL,
    slot          TIME NOT NULL,
    decision      TEXT NOT NULL,
    reason        TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (technician_id, visit_date, slot)
);