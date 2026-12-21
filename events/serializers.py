
from django.db import transaction
from rest_framework import serializers
from .models import Event, Reservation


class EventSerializer(serializers.ModelSerializer):

    reservations_count = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'id',
            'title',
            'venue',
            'date',
            'total_seats',
            'available_seats',
            'status',
            'created_at',
            'reservations_count'
        ]

    def get_reservations_count(self, obj):
        return obj.reservations.filter(
            status='confirmed'
        ).count()

    def validate(self, data):

        total_seats = data.get(
            'total_seats',
            self.instance.total_seats if self.instance else 0
        )

        available_seats = data.get(
            'available_seats',
            self.instance.available_seats if self.instance else 0
        )

        if available_seats > total_seats:
            raise serializers.ValidationError(
                'available_seats cannot exceed total_seats.'
            )

        

        return data


class ReservationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Reservation
        fields = [
            'id',
            'event',
            'attendee_name',
            'attendee_email',
            'seats_reserved',
            'status',
            'created_at'
        ]

        read_only_fields = ['status', 'created_at']

    def validate_seats_reserved(self, value):

        if value < 1:
            raise serializers.ValidationError(
                'Must reserve at least 1 seat.'
            )

        return value

    def validate(self, data):

        # Seat counts are tied to the event, so once a reservation exists its
        # event and seat count cannot be edited (cancel it and book again).
        if self.instance is not None:
            for field in ('event', 'seats_reserved'):
                if field in data and data[field] != getattr(self.instance, field):
                    raise serializers.ValidationError(
                        {field: 'Cannot be changed after booking.'}
                    )
            return data

        event = data.get('event')

        if event.status not in ('upcoming', 'ongoing'):
            raise serializers.ValidationError(
                f'Cannot reserve seats for a {event.status} event.'
            )

        seats = data.get('seats_reserved', 0)

        if seats > event.available_seats:
            raise serializers.ValidationError(
                f'Only {event.available_seats} seat(s) available.'
            )

        return data

    def create(self, validated_data):

        # Deduct seats and create the reservation in one transaction.
        # select_for_update() locks the event row, so two requests for the
        # last seat are handled one after the other, and the second one sees
        # the updated count and is rejected.
        with transaction.atomic():
            event = Event.objects.select_for_update().get(
                pk=validated_data['event'].pk
            )
            seats = validated_data['seats_reserved']

            if seats > event.available_seats:
                raise serializers.ValidationError(
                    f'Only {event.available_seats} seat(s) available.'
                )

            event.available_seats -= seats
            event.save(update_fields=['available_seats'])

            validated_data['event'] = event
            return Reservation.objects.create(**validated_data)
