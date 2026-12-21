from django.contrib import admin

from .models import Event, Reservation


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'venue', 'date', 'available_seats', 'total_seats', 'status')
    list_filter = ('status',)


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('attendee_name', 'event', 'seats_reserved', 'status', 'created_at')
    list_filter = ('status',)
