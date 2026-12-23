from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from datetime import date, time, timedelta
from .models import Facility, FacilityUnit, Booking
from .services import BookingService, AvailabilityService

class RTARFStadiumManagementTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='teerapatht', password='user1234', email='teerapatht@gmail.com')
        self.other_user = User.objects.create_user(username='thinnaphat', password='user1234', email='thinnaphat.t@gmail.com')
        self.admin = User.objects.create_superuser(username='admin', password='admin1234', email='admin@gmail.com')

        self.facility = Facility.objects.create(
            name='Football Field',
            type='FOOTBALL',
            unit_count=1,
            is_active=True
        )
        self.unit = FacilityUnit.objects.create(
            facility=self.facility,
            unit_no=1,
            label='Field',
            is_active=True
        )

        self.test_date = date.today() + timedelta(days=2)

    def test_create_valid_booking(self):
        booking = BookingService.create_booking(
            user=self.user,
            unit=self.unit,
            target_date=self.test_date,
            start_time=time(10, 0),
            end_time=time(11, 0),
            players=11
        )
        self.assertEqual(booking.status, 'APPROVED')
        self.assertEqual(Booking.objects.count(), 1)

    def test_prevent_double_booking_conflict(self):
        BookingService.create_booking(
            user=self.user,
            unit=self.unit,
            target_date=self.test_date,
            start_time=time(10, 0),
            end_time=time(11, 0),
            players=11
        )

        # Attempt to book exact same time
        with self.assertRaises(ValidationError):
            BookingService.create_booking(
                user=self.other_user,
                unit=self.unit,
                target_date=self.test_date,
                start_time=time(10, 0),
                end_time=time(11, 0),
                players=10
            )

    def test_prevent_past_date_booking(self):
        past_date = date.today() - timedelta(days=1)
        with self.assertRaises(ValidationError):
            BookingService.create_booking(
                user=self.user,
                unit=self.unit,
                target_date=past_date,
                start_time=time(10, 0),
                end_time=time(11, 0)
            )

    def test_prevent_invalid_time_range(self):
        with self.assertRaises(ValidationError):
            BookingService.create_booking(
                user=self.user,
                unit=self.unit,
                target_date=self.test_date,
                start_time=time(14, 0),
                end_time=time(13, 0)  # end before start
            )

    def test_cancel_booking(self):
        booking = BookingService.create_booking(
            user=self.user,
            unit=self.unit,
            target_date=self.test_date,
            start_time=time(14, 0),
            end_time=time(15, 0)
        )
        success = BookingService.cancel_booking(booking.id, user=self.user)
        self.assertTrue(success)
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'CANCELLED')

        # After cancellation, slot becomes available again
        self.assertTrue(
            AvailabilityService.check_availability(
                self.unit, self.test_date, time(14, 0), time(15, 0)
            )
        )

    def test_views_response(self):
        # Home
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

        # Facilities
        response = self.client.get('/facilities/')
        self.assertEqual(response.status_code, 200)

        # Facility Detail
        response = self.client.get(f'/facilities/{self.facility.id}/')
        self.assertEqual(response.status_code, 200)

        # My Bookings requires login
        response = self.client.get('/my-bookings/')
        self.assertEqual(response.status_code, 302)

        # Login and check My Bookings
        self.client.login(username='teerapatht', password='user1234')
        response = self.client.get('/my-bookings/')
        self.assertEqual(response.status_code, 200)
