from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from datetime import datetime, date, time

class Facility(models.Model):
    TYPE_CHOICES = [
        ('FOOTBALL', 'สนามฟุตบอล (Football)'),
        ('FUTSAL', 'สนามฟุตซอล (Futsal)'),
        ('BADMINTON', 'สนามแบดมินตัน (Badminton)'),
    ]

    name = models.CharField(max_length=100, verbose_name="ชื่อสนามกีฬา")
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="ประเภทสนาม")
    unit_count = models.IntegerField(default=1, verbose_name="จำนวนหน่วยย่อย")
    is_active = models.BooleanField(default=True, verbose_name="สถานะการเปิดให้บริการ")

    class Meta:
        db_table = 'facilities_facility'
        verbose_name = "สนามกีฬาหลัก"
        verbose_name_plural = "ข้อมูลสนามกีฬาหลัก"

    def __str__(self):
        return f"{self.name} ({self.get_type_display()})"


class FacilityUnit(models.Model):
    facility = models.ForeignKey(
        Facility, 
        on_delete=models.CASCADE, 
        related_name='units',
        verbose_name="สนามหลัก"
    )
    unit_no = models.IntegerField(verbose_name="ลำดับเลขที่หน่วย")
    label = models.CharField(max_length=50, verbose_name="ชื่อแสดงผล")
    is_active = models.BooleanField(default=True, verbose_name="สถานะความพร้อมใช้งาน")

    class Meta:
        db_table = 'facilities_facilityunit'
        verbose_name = "หน่วยย่อยของสนาม"
        verbose_name_plural = "ข้อมูลหน่วยย่อยของสนาม"
        ordering = ['facility', 'unit_no']

    def __str__(self):
        return f"{self.facility.name} - {self.label}"


class Booking(models.Model):
    STATUS_CHOICES = [
        ('APPROVED', 'Approved'),
        ('CANCELLED', 'Cancelled'),
    ]

    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='bookings',
        verbose_name="ผู้จอง"
    )
    unit = models.ForeignKey(
        FacilityUnit, 
        on_delete=models.CASCADE, 
        related_name='bookings',
        verbose_name="หน่วยสนามที่จอง"
    )
    date = models.DateField(verbose_name="วันที่จองใช้งาน")
    start_time = models.TimeField(verbose_name="เวลาเริ่มจอง")
    end_time = models.TimeField(verbose_name="เวลาสิ้นสุดการจอง")
    players = models.IntegerField(default=1, verbose_name="จำนวนผู้ร่วมใช้งาน")
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='APPROVED',
        verbose_name="สถานะการจอง"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="วันที่และเวลาที่สร้างรายการ")

    class Meta:
        db_table = 'booking'
        verbose_name = "ข้อมูลการจองสนาม"
        verbose_name_plural = "ข้อมูลการจองสนาม"
        ordering = ['-date', '-start_time', '-id']

    def __str__(self):
        return f"Booking #{self.id}: {self.unit} on {self.date} ({self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')})"

    def clean(self):
        # Time logic validation (Report Section 5.4.4)
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError("เวลาสิ้นสุดต้องมากกว่าเวลาเริ่มต้น (End time must be after start time)")

        if self.date and self.date < date.today():
            raise ValidationError("ไม่สามารถจองย้อนหลังในอดีตได้ (Cannot book dates in the past)")

        # Conflict prevention: Check if already booked
        if self.is_overlap():
            raise ValidationError("ช่วงเวลานี้มีการจองแล้ว กรุณาเลือกช่วงเวลาอื่น")

    def is_overlap(self):
        """
        Check if another APPROVED booking exists for this unit and date 
        with overlapping time slot.
        Overlaps if (start_time < existing_end) and (end_time > existing_start)
        """
        if not self.unit_id or not self.date or not self.start_time or not self.end_time:
            return False

        conflicts = Booking.objects.filter(
            unit=self.unit,
            date=self.date,
            status='APPROVED',
            start_time__lt=self.end_time,
            end_time__gt=self.start_time
        )
        if self.pk:
            conflicts = conflicts.exclude(pk=self.pk)
        return conflicts.exists()

    @property
    def time_range_str(self):
        return f"{self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')}"
