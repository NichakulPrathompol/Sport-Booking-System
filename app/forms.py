from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from datetime import date, time, datetime
from .models import Booking, FacilityUnit
from .services import STANDARD_SLOTS, AvailabilityService

class BookingForm(forms.Form):
    date = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date', 
            'class': 'form-control',
            'id': 'booking-date'
        }),
        label="Date (วันที่จอง)"
    )
    players = forms.IntegerField(
        min_value=1,
        max_value=50,
        initial=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'id': 'booking-players',
            'min': '1'
        }),
        label="Players (จำนวนผู้เล่น)"
    )
    time_slot = forms.ChoiceField(
        choices=[],
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'booking-timeslot'
        }),
        label="Time slot (10:00 - 20:00)"
    )

    def __init__(self, *args, unit=None, target_date=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.unit = unit
        
        target_d = target_date or (self.data.get('date') if self.is_bound else date.today())
        if isinstance(target_d, str):
            try:
                target_d = datetime.strptime(target_d, '%Y-%m-%d').date()
            except ValueError:
                target_d = date.today()

        self.fields['date'].initial = target_d

        # Build choices with (Booked) label for already booked slots
        slot_choices = []
        bookings = []
        if unit and target_d:
            bookings = list(Booking.objects.filter(
                unit=unit,
                date=target_d,
                status='APPROVED'
            ))

        for start_t, end_t, label in STANDARD_SLOTS:
            is_booked = any(start_t < b.end_time and end_t > b.start_time for b in bookings)
            val_str = f"{start_t.strftime('%H:%M')}-{end_t.strftime('%H:%M')}"
            choice_label = f"{label} (Booked)" if is_booked else label
            slot_choices.append((val_str, choice_label))

        self.fields['time_slot'].choices = slot_choices

    def clean_date(self):
        d = self.cleaned_data.get('date')
        if d and d < date.today():
            raise ValidationError("ไม่สามารถเลือกจองวันในอดีตได้")
        return d

    def clean(self):
        cleaned_data = super().clean()
        d = cleaned_data.get('date')
        slot_val = cleaned_data.get('time_slot')

        if d and slot_val and self.unit:
            try:
                start_str, end_str = slot_val.split('-')
                start_h, start_m = map(int, start_str.split(':'))
                end_h, end_m = map(int, end_str.split(':'))
                start_time = time(start_h, start_m)
                end_time = time(end_h, end_m)
            except Exception:
                raise ValidationError("รูปแบบช่วงเวลาไม่ถูกต้อง")

            if not AvailabilityService.check_availability(self.unit, d, start_time, end_time):
                raise ValidationError("ช่วงเวลานี้ถูกจองไปแล้ว กรุณาเลือกช่วงเวลาอื่น")

            cleaned_data['start_time'] = start_time
            cleaned_data['end_time'] = end_time

        return cleaned_data


class UserRegisterForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'รหัสผ่าน'}),
        label="รหัสผ่าน"
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'ยืนยันรหัสผ่าน'}),
        label="ยืนยันรหัสผ่าน"
    )

    class Meta:
        model = User
        fields = ['username', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ชื่อผู้ใช้งาน / หมายเลขประจำตัว'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'อีเมล'}),
        }

    def clean_confirm_password(self):
        p1 = self.cleaned_data.get('password')
        p2 = self.cleaned_data.get('confirm_password')
        if p1 and p2 and p1 != p2:
            raise ValidationError("รหัสผ่านทั้งสองช่องไม่ตรงกัน")
        return p2
