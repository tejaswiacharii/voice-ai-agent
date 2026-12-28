"""Creates the database and loads fake demo data."""
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from database.postgres import (
    create_database_if_missing,
    create_tables,
    get_engine,
    get_tomorrow_schedule,
)

# (customer number, technician id, slot)
VISITS = [
    (1, 1, "09:00"), (2, 2, "09:00"), (3, 3, "09:00"),
    (4, 1, "11:00"), (5, 2, "11:00"), (6, 3, "11:00"),
    (7, 1, "14:00"), (8, 2, "14:00"),
    (9, 1, "16:00"), (10, 3, "16:00"),
]

# (customer number, preferred slot, priority)
WAITING = [(11, "14:00", 1), (12, "16:00", 2), (13, None, 3), (14, "09:00", 4)]


def seed():
    with get_engine().begin() as conn:
        conn.execute(
            text("INSERT INTO technicians (name) VALUES (:name)"),
            [{"name": f"Technician {letter}"} for letter in "ABC"],
        )
        conn.execute(
            text(
                "INSERT INTO customers (customer_id, name, address) "
                "VALUES (:id, :name, :address)"
            ),
            [
                {
                    "id": f"C{n:03}",
                    "name": f"Test Customer {n}",
                    "address": f"Sample Street {n}",
                }
                for n in range(1, 15)
            ],
        )
        conn.execute(
            text(
                "INSERT INTO visits (customer_id, technician_id, "
                "visit_date, slot, appliance_problem) "
                "VALUES (:customer, :tech, CURRENT_DATE + 1, :slot, :problem)"
            ),
            [
                {
                    "customer": f"C{n:03}",
                    "tech": tech,
                    "slot": slot,
                    "problem": "Appliance repair",
                }
                for n, tech, slot in VISITS
            ],
        )
        conn.execute(
            text(
                "INSERT INTO waiting_list (customer_id, appliance_problem, "
                "preferred_date, preferred_slot, priority) "
                "VALUES (:customer, :problem, CURRENT_DATE + 1, :slot, :priority)"
            ),
            [
                {
                    "customer": f"C{n:03}",
                    "problem": "Appliance repair",
                    "slot": slot,
                    "priority": priority,
                }
                for n, slot, priority in WAITING
            ],
        )
        conn.execute(
            text(
                "INSERT INTO final_schedule (visit_id, customer_id, "
                "technician_id, visit_date, slot, decision, reason) "
                "SELECT visit_id, customer_id, technician_id, visit_date, "
                "slot, 'scheduled', 'Existing booking loaded as demo data.' "
                "FROM visits"
            )
        )


def check_double_booking():
    try:
        with get_engine().begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO visits (customer_id, technician_id, "
                    "visit_date, slot, appliance_problem) "
                    "VALUES ('C011', 1, CURRENT_DATE + 1, '09:00', 'Test')"
                )
            )
            raise RuntimeError("FAIL: double booking was allowed")
    except IntegrityError:
        print("PASS: double booking was blocked")


if __name__ == "__main__":
    create_database_if_missing()
    create_tables()
    print("PASS: database ready, tables created")
    seed()
    print("PASS: inserted 3 technicians, 14 customers, 10 visits, 4 waiting")
    check_double_booking()

    print("\nTomorrow's schedule:")
    for row in get_tomorrow_schedule():
        print(f"{row['technician']} ({row['total_visits']}): {row['schedule']}")