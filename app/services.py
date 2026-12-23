from datetime import date, time, datetime
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import Booking, FacilityUnit, Facility

# Standard Time Slots from 10:00 to 20:00 (1 hour increments)
STANDARD_SLOTS = [
    (time(10, 0), time(11, 0), "10:00 - 11:00"),
    (time(11, 0), time(12, 0), "11:00 - 12:00"),
    (time(12, 0), time(13, 0), "12:00 - 13:00"),
    (time(13, 0), time(14, 0), "13:00 - 14:00"),
    (time(14, 0), time(15, 0), "14:00 - 15:00"),
    (time(15, 0), time(16, 0), "15:00 - 16:00"),
    (time(16, 0), time(17, 0), "16:00 - 17:00"),
    (time(17, 0), time(18, 0), "17:00 - 18:00"),
    (time(18, 0), time(19, 0), "18:00 - 19:00"),
    (time(19, 0), time(20, 0), "19:00 - 20:00"),
]

class AvailabilityService:
    @staticmethod
    def get_slots():
        return STANDARD_SLOTS

    @staticmethod
    def check_availability(unit, target_date, start_time, end_time, exclude_booking_id=None):
        """
        Check if the specified unit is available on target_date for the time range.
        Returns True if available, False otherwise.
        """
        query = Booking.objects.filter(
            unit=unit,
            date=target_date,
            status='APPROVED',
            start_time__lt=end_time,
            end_time__gt=start_time
        )
        if exclude_booking_id:
            query = query.exclude(id=exclude_booking_id)
        return not query.exists()

    @staticmethod
    def get_unit_schedule(unit, target_date):
        """
        Returns schedule breakdown for the unit on target_date:
        - slots: list of slot dicts with {start, end, label, is_booked, booking}
        - bookings: list of active bookings
        """
        bookings = list(Booking.objects.filter(
            unit=unit,
            date=target_date,
            status='APPROVED'
        ).select_related('user').order_by('start_time'))

        slots_status = []
        for start_t, end_t, label in STANDARD_SLOTS:
            # check if this slot overlaps with any booking
            matched_booking = next(
                (b for b in bookings if start_t < b.end_time and end_t > b.start_time),
                None
            )
            slots_status.append({
                'start_time': start_t,
                'end_time': end_t,
                'start_str': start_t.strftime('%H:%M'),
                'end_str': end_t.strftime('%H:%M'),
                'label': label,
                'is_booked': matched_booking is not None,
                'booking': matched_booking,
            })

        return {
            'unit': unit,
            'date': target_date,
            'bookings': bookings,
            'slots': slots_status,
            'has_bookings': len(bookings) > 0,
        }


class BookingService:
    @staticmethod
    @transaction.atomic
    def create_booking(user, unit, target_date, start_time, end_time, players=1):
        """
        Creates a new booking with conflict prevention and transaction safety.
        """
        if end_time <= start_time:
            raise ValidationError("เวลาสิ้นสุดต้องมากกว่าเวลาเริ่มต้น")

        if target_date < date.today():
            raise ValidationError("ไม่สามารถจองย้อนหลังในอดีตได้")

        # Check for conflict
        if not AvailabilityService.check_availability(unit, target_date, start_time, end_time):
            raise ValidationError("ช่วงเวลานี้ถูกจองไปแล้ว กรุณาเลือกช่วงเวลาอื่น")

        booking = Booking.objects.create(
            user=user,
            unit=unit,
            date=target_date,
            start_time=start_time,
            end_time=end_time,
            players=players,
            status='APPROVED'
        )
        return booking

    @staticmethod
    def cancel_booking(booking_id, user=None):
        """
        Cancels a booking. If user is provided, verifies ownership or staff permissions.
        """
        try:
            booking = Booking.objects.get(id=booking_id)
            if user and not user.is_staff and booking.user != user:
                raise ValidationError("คุณไม่มีสิทธิ์ยกเลิกการจองนี้")
            
            booking.status = 'CANCELLED'
            booking.save(update_fields=['status'])
            return True
        except Booking.DoesNotExist:
            return False
