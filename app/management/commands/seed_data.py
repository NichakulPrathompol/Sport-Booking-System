from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from app.models import Facility, FacilityUnit, Booking
from datetime import date, time, timedelta

class Command(BaseCommand):
    help = "Seed initial data for RTARF Stadium Management System"

    def handle(self, *args, **options):
        self.stdout.write("Seeding data...")

        # 1. Superuser
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@gmail.com',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        admin_user.set_password('admin1234')
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.save()
        self.stdout.write(self.style.SUCCESS(f"Admin user: admin / admin1234 (created={created})"))

        # 2. Regular test users (from thesis Fig 4.25)
        user1, created = User.objects.get_or_create(
            username='teerapatht',
            defaults={
                'email': 'teerapatht@gmail.com',
                'first_name': 'Teerapat',
                'last_name': 'Charoenyos'
            }
        )
        user1.set_password('user1234')
        user1.save()
        self.stdout.write(self.style.SUCCESS(f"User 1: teerapatht / user1234 (created={created})"))

        user2, created = User.objects.get_or_create(
            username='thinnaphat',
            defaults={
                'email': 'thinnaphat.t@gmail.com',
                'first_name': 'Thinnaphat',
                'last_name': 'Theesaketu'
            }
        )
        user2.set_password('user1234')
        user2.save()
        self.stdout.write(self.style.SUCCESS(f"User 2: thinnaphat / user1234 (created={created})"))

        # 3. Facilities
        facilities_data = [
            {
                'name': 'Football Field',
                'type': 'FOOTBALL',
                'unit_count': 1,
                'units': ['Field']
            },
            {
                'name': 'Futsal Field',
                'type': 'FUTSAL',
                'unit_count': 1,
                'units': ['Field']
            },
            {
                'name': 'Badminton Courts',
                'type': 'BADMINTON',
                'unit_count': 3,
                'units': ['Court 1', 'Court 2', 'Court 3']
            }
        ]

        created_units = {}
        for f_data in facilities_data:
            fac, _ = Facility.objects.get_or_create(
                name=f_data['name'],
                defaults={
                    'type': f_data['type'],
                    'unit_count': f_data['unit_count'],
                    'is_active': True
                }
            )
            for idx, u_label in enumerate(f_data['units'], start=1):
                unit, _ = FacilityUnit.objects.get_or_create(
                    facility=fac,
                    unit_no=idx,
                    defaults={
                        'label': u_label,
                        'is_active': True
                    }
                )
                created_units[f"{fac.name}_{u_label}"] = unit

        self.stdout.write(self.style.SUCCESS("Facilities and Units seeded."))

        # 4. Sample bookings (matching Fig 4.19 + today/upcoming bookings)
        today = date.today()
        sample_bookings = [
            # Archived historical bookings from Fig 4.19
            {
                'user': user1,
                'unit': created_units['Football Field_Field'],
                'date': date(2025, 12, 26),
                'start_time': time(10, 0),
                'end_time': time(11, 0),
                'players': 7,
                'status': 'CANCELLED'
            },
            {
                'user': user1,
                'unit': created_units['Football Field_Field'],
                'date': date(2025, 12, 26),
                'start_time': time(11, 0),
                'end_time': time(12, 0),
                'players': 7,
                'status': 'CANCELLED'
            },
            {
                'user': user1,
                'unit': created_units['Badminton Courts_Court 1'],
                'date': date(2025, 12, 26),
                'start_time': time(11, 0),
                'end_time': time(12, 0),
                'players': 7,
                'status': 'CANCELLED'
            },
            # Active and cancelled bookings for today / upcoming
            {
                'user': user1,
                'unit': created_units['Football Field_Field'],
                'date': today,
                'start_time': time(11, 0),
                'end_time': time(12, 0),
                'players': 7,
                'status': 'APPROVED'
            },
            {
                'user': user1,
                'unit': created_units['Futsal Field_Field'],
                'date': today,
                'start_time': time(10, 0),
                'end_time': time(11, 0),
                'players': 10,
                'status': 'APPROVED'
            },
            {
                'user': user1,
                'unit': created_units['Badminton Courts_Court 2'],
                'date': today,
                'start_time': time(10, 0),
                'end_time': time(11, 0),
                'players': 2,
                'status': 'APPROVED'
            },
            {
                'user': user2,
                'unit': created_units['Badminton Courts_Court 1'],
                'date': today + timedelta(days=1),
                'start_time': time(14, 0),
                'end_time': time(15, 0),
                'players': 4,
                'status': 'APPROVED'
            },
            {
                'user': user1,
                'unit': created_units['Football Field_Field'],
                'date': today + timedelta(days=2),
                'start_time': time(15, 0),
                'end_time': time(16, 0),
                'players': 14,
                'status': 'CANCELLED'
            },
        ]

        for b_data in sample_bookings:
            Booking.objects.get_or_create(
                user=b_data['user'],
                unit=b_data['unit'],
                date=b_data['date'],
                start_time=b_data['start_time'],
                end_time=b_data['end_time'],
                defaults={
                    'players': b_data['players'],
                    'status': b_data['status']
                }
            )

        self.stdout.write(self.style.SUCCESS("Sample bookings seeded successfully!"))
