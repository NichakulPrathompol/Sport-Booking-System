from django.contrib import admin
from .models import Facility, FacilityUnit, Booking

class FacilityUnitInline(admin.TabularInline):
    model = FacilityUnit
    extra = 1

@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'type', 'unit_count', 'is_active')
    list_filter = ('type', 'is_active')
    search_fields = ('name',)
    list_editable = ('is_active',)
    inlines = [FacilityUnitInline]

@admin.register(FacilityUnit)
class FacilityUnitAdmin(admin.ModelAdmin):
    list_display = ('id', 'facility', 'unit_no', 'label', 'is_active')
    list_filter = ('facility', 'is_active')
    search_fields = ('label', 'facility__name')
    list_editable = ('is_active',)

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'unit', 'date', 'start_time', 'end_time', 'players', 'status', 'created_at')
    list_filter = ('status', 'date', 'unit__facility')
    search_fields = ('user__username', 'unit__label', 'unit__facility__name')
    date_hierarchy = 'date'
    ordering = ('-date', '-start_time')
