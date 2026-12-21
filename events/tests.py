from rest_framework import status
from rest_framework.test import APITestCase

from .models import Event, Reservation


class EventHubTests(APITestCase):

    def setUp(self):
        self.event = Event.objects.create(
            title='PyCon India 2025',
            venue='NIMHANS Convention Centre, Bangalore',
            date='2025-09-20',
            total_seats=3,
            available_seats=3,
        )
        Event.objects.create(
            title='Old Meetup', venue='Chennai', date='2024-01-01',
            total_seats=10, available_seats=10, status='completed',
        )

    def reserve(self, seats, event=None):
        return self.client.post('/api/reservations/', {
            'event': (event or self.event).id,
            'attendee_name': 'Priya Sharma',
            'attendee_email': 'priya@example.com',
            'seats_reserved': seats,
        }, format='json')

    def test_create_event(self):
        res = self.client.post('/api/events/', {
            'title': 'DjangoCon', 'venue': 'Pune', 'date': '2025-10-01',
            'total_seats': 100, 'available_seats': 100, 'status': 'upcoming',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['reservations_count'], 0)

    def test_available_cannot_exceed_total(self):
        res = self.client.post('/api/events/', {
            'title': 'X', 'venue': 'Y', 'date': '2025-10-01',
            'total_seats': 10, 'available_seats': 11,
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_and_filter_events(self):
        self.assertEqual(len(self.client.get('/api/events/').data), 2)
        res = self.client.get('/api/events/?status=completed')
        self.assertEqual([e['title'] for e in res.data], ['Old Meetup'])
        res = self.client.get('/api/events/?venue=bangalore')
        self.assertEqual([e['title'] for e in res.data], ['PyCon India 2025'])

    def test_reservation_deducts_seats(self):
        res = self.reserve(2)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['status'], 'confirmed')
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 1)

    def test_overbooking_returns_400(self):
        self.reserve(2)
        res = self.reserve(2)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data['non_field_errors'], ['Only 1 seat(s) available.'])

    def test_zero_seats_rejected(self):
        self.assertEqual(self.reserve(0).status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_reserve_completed_event(self):
        old = Event.objects.get(title='Old Meetup')
        self.assertEqual(self.reserve(1, old).status_code, status.HTTP_400_BAD_REQUEST)

    def test_cancel_restores_seats(self):
        rid = self.reserve(2).data['id']
        res = self.client.post(f'/api/reservations/{rid}/cancel/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['status'], 'cancelled')
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 3)

        again = self.client.post(f'/api/reservations/{rid}/cancel/')
        self.assertEqual(again.status_code, status.HTTP_400_BAD_REQUEST)
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 3)

    def test_filter_reservations_by_event(self):
        other = Event.objects.create(
            title='Other', venue='Delhi', date='2025-11-01',
            total_seats=5, available_seats=5,
        )
        self.reserve(1)
        self.reserve(1, other)
        res = self.client.get(f'/api/reservations/?event_id={other.id}')
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]['event'], other.id)

    def test_patch_cannot_change_seats(self):
        rid = self.reserve(1).data['id']
        res = self.client.patch(f'/api/reservations/{rid}/', {'seats_reserved': 3}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        res = self.client.patch(f'/api/reservations/{rid}/', {'attendee_name': 'Priya S'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_middleware_logs_requests(self):
        with self.assertLogs('events.middleware', level='INFO') as logs:
            self.client.get('/api/events/')
        self.assertIn('GET /api/events/ - 200', logs.output[0])
