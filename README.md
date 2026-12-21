# EventHub – Event Ticketing API

EventHub is a backend REST API for a simple event ticketing platform. Users can:

- Browse events
- Reserve seats
- Cancel reservations

It is built with:

- **Django ORM** for the models and database queries
- **DRF serializers** for validation
- **ViewSets and a DefaultRouter** for URL routing
- **Custom middleware** that logs every request

---

## Project Structure

```
eventhub/
├── manage.py
├── requirements.txt
├── README.md
├── EventHub.postman_collection.json   # Postman requests used for the screenshots
├── screenshots/                       # Postman screenshots
├── eventhub/
│   ├── settings.py                    # REST framework, middleware and logging config
│   └── urls.py                        # sends /api/ to the events app
└── events/
    ├── models.py                      # Event and Reservation
    ├── serializers.py                 # EventSerializer and ReservationSerializer
    ├── views.py                       # EventViewSet and ReservationViewSet
    ├── urls.py                        # DefaultRouter
    ├── middleware.py                  # RequestLoggingMiddleware
    ├── admin.py                       # both models registered in Django admin
    ├── tests.py                       # API tests for the testing checklist
    └── migrations/
        └── 0001_initial.py
```

---

## How to Run the Project

You need Python 3.10 or newer.

**1. Clone the repository**

```bash
git clone https://github.com/Nithinkumar01/eventhub.git
cd eventhub
```

**2. Create and activate a virtual environment**

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Run migrations**

```bash
python manage.py migrate
```

**5. Start the server**

```bash
python manage.py runserver
```

The API runs at **http://127.0.0.1:8000/api/**. You can also open it in a browser to use DRF's browsable API.

**6. Run the tests (optional)**

```bash
python manage.py test events
```

---

## Data Models

**Event**: `title`, `venue`, `date`, `total_seats`, `available_seats`, `status` (`upcoming` / `ongoing` / `completed` / `cancelled`), `created_at`. Ordered by `date`.

**Reservation**: `event` (ForeignKey to Event), `attendee_name`, `attendee_email`, `seats_reserved`, `status` (`confirmed` / `cancelled`), `created_at`. Newest first.

**Relationship**: one Event has many Reservations. The ForeignKey uses `related_name='reservations'`, so `event.reservations` gives all reservations for an event.

---

## API Endpoints

All endpoints start with `/api/`.

### Event Endpoints

| Method | Endpoint | What it does |
|---|---|---|
| GET | `/api/events/` | List all events, ordered by date |
| GET | `/api/events/?status=upcoming` | Filter events by status |
| GET | `/api/events/?venue=bangalore` | Filter events by venue (partial match, case-insensitive) |
| POST | `/api/events/` | Create an event. Rejected if `available_seats` is more than `total_seats` |
| GET | `/api/events/{id}/` | Get one event, including `reservations_count` (number of confirmed reservations) |
| PUT | `/api/events/{id}/` | Replace an event |
| PATCH | `/api/events/{id}/` | Update some fields of an event |
| DELETE | `/api/events/{id}/` | Delete an event and its reservations |

### Reservation Endpoints

| Method | Endpoint | What it does |
|---|---|---|
| GET | `/api/reservations/` | List all reservations, newest first |
| GET | `/api/reservations/?event_id=1` | List reservations for one event |
| POST | `/api/reservations/` | Reserve seats and deduct them from the event. Returns 400 if seats are fewer than 1, if there aren't enough seats left, or if the event is completed or cancelled |
| GET | `/api/reservations/{id}/` | Get one reservation |
| PUT / PATCH | `/api/reservations/{id}/` | Update the attendee name or email. `event` and `seats_reserved` can't be changed after booking |
| DELETE | `/api/reservations/{id}/` | Delete a reservation record |
| POST | `/api/reservations/{id}/cancel/` | Cancel a reservation and give its seats back to the event. Returns 400 if it is already cancelled |

### Validation Rules

| Rule | Where | Error |
|---|---|---|
| `available_seats` cannot exceed `total_seats` | `EventSerializer.validate()` | `available_seats cannot exceed total_seats.` |
| At least 1 seat per reservation | `ReservationSerializer.validate_seats_reserved()` | `Must reserve at least 1 seat.` |
| Event must be `upcoming` or `ongoing` | `ReservationSerializer.validate()` | `Cannot reserve seats for a completed event.` |
| Can't reserve more seats than are available | `ReservationSerializer.validate()` and `create()` | `Only N seat(s) available.` |
| Can't cancel twice | `ReservationViewSet.cancel()` | `Already cancelled.` |

---

## Sample API Requests

### Create Event: `POST /api/events/`

```json
{
  "title": "PyCon India 2025",
  "venue": "NIMHANS Convention Centre, Bangalore",
  "date": "2025-09-20",
  "total_seats": 500,
  "available_seats": 500,
  "status": "upcoming"
}
```

### Reserve Seats: `POST /api/reservations/`

```json
{
  "event": 1,
  "attendee_name": "Priya Sharma",
  "attendee_email": "priya@example.com",
  "seats_reserved": 2
}
```

**201 Created**

```json
{
  "id": 1,
  "event": 1,
  "attendee_name": "Priya Sharma",
  "attendee_email": "priya@example.com",
  "seats_reserved": 2,
  "status": "confirmed",
  "created_at": "2025-03-30T10:00:00Z"
}
```

**400 Bad Request** (overbooking)

```json
{
  "non_field_errors": ["Only 1 seat(s) available."]
}
```

### Cancel Reservation: `POST /api/reservations/1/cancel/`

No request body is needed. It returns the updated reservation with `"status": "cancelled"`, and the seats go back to the event.

---

## Postman Screenshots

I used an event with 3 seats, so the overbooking case is easy to trigger. The requests are in `EventHub.postman_collection.json`, which you can import into Postman.

### 1. Successful reservation (201 Created)

2 of the 3 seats are reserved and the reservation is `confirmed`.

![Successful reservation – 201 Created](screenshots/02-reservation-201.png)

### 2. Overbooking failure (400 Bad Request)

Another request for 2 seats is rejected, because only 1 seat is left.

![Overbooking failure – 400 Bad Request](screenshots/03-overbooking-400.png)

### 3. Successful cancellation (200 OK)

The reservation's status changes to `cancelled`.

![Successful cancellation – 200 OK](screenshots/04-cancel-200.png)

### Extra: event created, and seats restored after cancelling

Creating the event:

![Create event – 201 Created](screenshots/01-create-event-201.png)

After the cancellation, `available_seats` is back to 3 and `reservations_count` is 0:

![Seats restored after cancellation](screenshots/05-seats-restored.png)

---

## Request Logging Middleware

`events/middleware.py` contains `RequestLoggingMiddleware`. It is registered in `settings.py` as:

```python
'events.middleware.RequestLoggingMiddleware',
```

`__init__` stores `get_response`. `__call__` notes the start time, runs the view, then logs the method, path, status code and how long the request took. Every request prints a line like this in the terminal:

```
[2026-12-21 23:35:12,577] INFO events.middleware: POST /api/reservations/ - 201 - 0.01s
[2026-12-21 23:35:20,104] INFO events.middleware: POST /api/reservations/ - 400 - 0.00s
```

By default Python only shows `WARNING` messages and above, so `logger.info()` would print nothing. The `LOGGING` setting in `settings.py` sets the `events` logger to `INFO` and sends it to the console.

---

## Testing Checklist

Every item below is covered by an automated test in `events/tests.py` (11 tests, all passing). The Postman screenshots above show the main ones by hand.

| Checklist item | Status |
|---|---|
| Create an event | ✅ |
| List all events | ✅ |
| Filter events by status | ✅ |
| Filter events by venue | ✅ |
| Create a reservation (seats deducted from event) | ✅ |
| Overbooking attempt returns 400 | ✅ |
| Cancel a reservation (seats restored to event) | ✅ |
| Filter reservations by event_id | ✅ |
| Middleware logs appear in the terminal for every request | ✅ |

---

## Design Decision: Locking the Event Row When Booking

**The problem.** Booking a seat takes two writes: lowering the event's `available_seats` and creating the `Reservation`. Suppose two people ask for the last seat at the same moment. Both requests can read `available_seats = 1`, both pass validation, and both get a seat. The event is now overbooked and `available_seats` goes negative.

**What I did.** `ReservationSerializer.create()` puts both writes inside `transaction.atomic()` and reads the event with `select_for_update()`:

```python
def create(self, validated_data):
    with transaction.atomic():
        event = Event.objects.select_for_update().get(pk=validated_data['event'].pk)
        seats = validated_data['seats_reserved']

        if seats > event.available_seats:
            raise serializers.ValidationError(
                f'Only {event.available_seats} seat(s) available.'
            )

        event.available_seats -= seats
        event.save(update_fields=['available_seats'])

        validated_data['event'] = event
        return Reservation.objects.create(**validated_data)
```

**Why.**

- `select_for_update()` locks the event row until the transaction ends. A second request for the same event has to wait. It then reads the updated seat count and gets the normal "Only N seat(s) available" error.
- The seat check runs again inside the lock. The check in `validate()` runs before the lock is taken, so on its own it could be out of date by the time the seats are deducted.
- `transaction.atomic()` makes the two writes succeed or fail together. If creating the reservation fails, the seat deduction is rolled back.
- The `cancel` action works the same way, so two cancel requests at once can't give the seats back twice.

The brief's design note says this is enough for the assignment without a transaction. I added one anyway, because preventing double-booking of the last seat is the main point of a ticketing system.

**Database note.** On SQLite, `select_for_update()` does nothing, but SQLite only allows one write at a time, so the transaction still prevents the problem. On PostgreSQL or MySQL, the row lock does the work.

**Related decision.** `event` and `seats_reserved` can't be edited on an existing reservation. Changing them would make the event's seat count wrong. To change a booking, cancel it and make a new reservation.
