from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from datetime import date, datetime
from .models import Facility, FacilityUnit, Booking
from .forms import BookingForm, UserRegisterForm
from .services import AvailabilityService, BookingService

def home_view(request):
    facilities = Facility.objects.filter(is_active=True)
    return render(request, 'home.html', {
        'facilities': facilities,
    })

def facilities_view(request):
    facilities = Facility.objects.filter(is_active=True).prefetch_related('units')
    return render(request, 'facilities.html', {
        'facilities': facilities,
    })

def facility_detail_view(request, facility_id):
    facility = get_object_or_404(Facility, id=facility_id, is_active=True)
    date_str = request.GET.get('date')
    
    if date_str:
        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            target_date = date.today()
    else:
        target_date = date.today()

    units_data = []
    units = facility.units.filter(is_active=True).order_by('unit_no')
    for u in units:
        sched = AvailabilityService.get_unit_schedule(u, target_date)
        units_data.append(sched)

    return render(request, 'facility_detail.html', {
        'facility': facility,
        'target_date': target_date,
        'target_date_str': target_date.strftime('%Y-%m-%d'),
        'units_data': units_data,
    })

@login_required
def create_booking_view(request, unit_id):
    unit = get_object_or_404(FacilityUnit, id=unit_id, is_active=True)
    date_str = request.GET.get('date')
    if date_str:
        try:
            initial_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            initial_date = date.today()
    else:
        initial_date = date.today()

    if request.method == 'POST':
        form = BookingForm(request.POST, unit=unit)
        if form.is_valid():
            target_date = form.cleaned_data['date']
            start_time = form.cleaned_data['start_time']
            end_time = form.cleaned_data['end_time']
            players = form.cleaned_data['players']

            try:
                booking = BookingService.create_booking(
                    user=request.user,
                    unit=unit,
                    target_date=target_date,
                    start_time=start_time,
                    end_time=end_time,
                    players=players
                )
                messages.success(request, f"จองสนามกีฬาสำเร็จ! รหัสการจอง #{booking.id}")
                return redirect('my_bookings')
            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "ข้อมูลการจองไม่ถูกต้อง กรุณาตรวจสอบข้อมูลอีกครั้ง")
    else:
        form = BookingForm(unit=unit, target_date=initial_date)

    return render(request, 'create_booking.html', {
        'unit': unit,
        'facility': unit.facility,
        'form': form,
        'initial_date': initial_date,
    })

@login_required
def my_bookings_view(request):
    bookings = Booking.objects.filter(user=request.user).select_related('unit__facility').order_by('-date', '-start_time')
    return render(request, 'my_bookings.html', {
        'bookings': bookings,
    })

@login_required
def cancel_booking_view(request, booking_id):
    if request.method == 'POST':
        booking = get_object_or_404(Booking, id=booking_id)
        if booking.user != request.user and not request.user.is_staff:
            messages.error(request, "คุณไม่มีสิทธิ์ยกเลิกการจองนี้")
            return redirect('my_bookings')

        if booking.status == 'CANCELLED':
            messages.info(request, "รายการนี้ถูกยกเลิกไปแล้ว")
            return redirect('my_bookings')

        BookingService.cancel_booking(booking.id, user=request.user)
        messages.success(request, f"ยกเลิกการจอง #{booking.id} เรียบร้อยแล้ว")
        return redirect('my_bookings')
    
    return redirect('my_bookings')

def api_check_slots(request, unit_id):
    unit = get_object_or_404(FacilityUnit, id=unit_id)
    date_str = request.GET.get('date')
    try:
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else date.today()
    except ValueError:
        target_date = date.today()

    sched = AvailabilityService.get_unit_schedule(unit, target_date)
    slots_data = []
    for s in sched['slots']:
        slots_data.append({
            'value': f"{s['start_str']}-{s['end_str']}",
            'label': s['label'] + (" (Booked)" if s['is_booked'] else ""),
            'is_booked': s['is_booked'],
        })

    return JsonResponse({'slots': slots_data})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"ยินดีต้อนรับคุณ {user.username} เข้าสู่ระบบ")
            next_url = request.GET.get('next', 'home')
            return redirect(next_url)
        else:
            messages.error(request, "ชื่อผู้ใช้งานหรือรหัสผ่านไม่ถูกต้อง")
    else:
        form = AuthenticationForm()

    return render(request, 'registration/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, "ออกจากระบบเรียบร้อยแล้ว")
    return redirect('login')

def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            messages.success(request, "ลงทะเบียนสำเร็จ! สามารถเข้าสู่ระบบได้ทันที")
            return redirect('login')
        else:
            messages.error(request, "ข้อมูลการลงทะเบียนไม่ถูกต้อง กรุณาตรวจสอบอีกครั้ง")
    else:
        form = UserRegisterForm()

    return render(request, 'registration/register.html', {'form': form})
