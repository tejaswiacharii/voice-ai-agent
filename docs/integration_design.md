# Integration design

This is a design for real telephony. These APIs are not implemented.
The current project simulates calls with text.

## Endpoints

| Endpoint | Purpose | Main input |
|---|---|---|
| POST /api/calls/initiate | Start a reminder call | customer_id, visit_id |
| POST /api/calls/webhook | Receive keypad, speech and call status | event_id, call_id, type, value |
| POST /api/visits/confirm | Confirm a visit | visit_id |
| POST /api/visits/reschedule | Move a visit | visit_id, date, slot |
| POST /api/visits/cancel | Cancel and free the slot | visit_id, reason |
| GET /api/technicians/availability | List free technicians | date, slot |
| POST /api/human-handoff | Create a review case | call_id, customer_id, reason, priority |

## Authentication
- Internal APIs use HTTPS with a bearer token.
- Webhooks carry an HMAC signature and timestamp. Invalid or old
  requests are rejected with 401.
- Secrets stay in environment variables.

## Webhook retries
- Store the event, return 200 quickly, then process it.
- The provider retries on timeouts and 5xx errors with increasing delays.
- Events that keep failing go to a failed-event queue for review.

## Idempotency and duplicate requests
- Each webhook has a unique event_id, saved with a unique constraint.
- Change requests send an Idempotency-Key header.
- A repeated key returns the first result without changing data again.

## Database transactions
- Booking, moving and filling a slot happen in one PostgreSQL transaction.
- An advisory lock runs one allocation at a time.
- A unique index blocks two active visits for one technician and slot.
- MongoDB is written after PostgreSQL. A failed log write should be
  retried from a queue.

## API failures
- Set timeouts and retry temporary errors a limited number of times.
- If the LLM or FAQ lookup fails, the case goes to a human.
- If the database fails, roll back and do not tell the customer the
  visit is confirmed.

## Human escalation
| Case | Priority |
|---|---|
| Burning smell, smoke, sparks, shock, gas leak | Urgent |
| Missing or vague details, full slot, unknown price | Normal |

## No answer
Retry up to two more times at different hours, then send to a human.

## Implemented now
Transactions, locking, duplicate booking protection, do-not-call check,
human handoff and safe saving of the same call_id in MongoDB.

## Not implemented yet
HTTP APIs, authentication, webhooks, idempotency keys and automatic retries.