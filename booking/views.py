from django.db import transaction
from drf_yasg.utils import swagger_auto_schema
from django.db.models import Q
from drf_yasg import openapi
from rest_framework import status, generics, views
from rest_framework.response import Response
from .models import User, Team, Room, Booking, ROOM_TYPE_PRIVATE, ROOM_TYPE_CONFERENCE, ROOM_TYPE_SHARED
from .serializers import BookingSerializer, RoomSerializer
from datetime import datetime

class BookRoomView(views.APIView):
    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['date', 'slot', 'room_type'],
            properties={
                'date': openapi.Schema(type=openapi.TYPE_STRING, example='2025-10-14', description='Booking date (YYYY-MM-DD)'),
                'slot': openapi.Schema(type=openapi.TYPE_INTEGER, example=10, description='Slot hour (9-17)'),
                'room_type': openapi.Schema(type=openapi.TYPE_STRING, example='private', description='Room type: private/conference/shared'),
                'user_id': openapi.Schema(type=openapi.TYPE_INTEGER, example=1, description='Required for private/shared booking'),
                'team_id': openapi.Schema(type=openapi.TYPE_INTEGER, example=1, description='Required for conference booking'),
            },
        ),
        responses={
            201: openapi.Response('Booking created successfully', BookingSerializer),
            400: 'Invalid request',
            404: 'User or Team not found',
        }
    )
    def post(self, request):
        data = request.data
        try:
            date = datetime.strptime(data['date'], '%Y-%m-%d').date()
            slot = int(data['slot'])
            room_type = data['room_type']
        except Exception:
            return Response({"detail":"Invalid payload (date/slot/room_type required)."}, status=400)

        if slot < 9 or slot > 17:
            return Response({"detail":"Slot outside allowed range (9-17)."}, status=400)

        with transaction.atomic():
            if room_type == ROOM_TYPE_PRIVATE:
                user_id = data.get('user_id')
                if not user_id:
                    return Response({"detail":"user_id required for private room."}, status=400)
                try:
                    user = User.objects.get(id=user_id)
                except User.DoesNotExist:
                    return Response({"detail":"User not found."}, status=404)

                conflict = Booking.objects.select_for_update().filter(date=date, slot=slot, cancelled=False).filter(Q(user=user) | Q(team__teammember__user=user)).exists()
                if conflict:
                    return Response({"detail":"User already has a booking for this slot."}, status=400)

                candidates = Room.objects.select_for_update().filter(room_type=ROOM_TYPE_PRIVATE).order_by('id')
                for room in candidates:
                    already = Booking.objects.filter(room=room, date=date, slot=slot, cancelled=False).exists()
                    if not already:
                        booking = Booking.objects.create(date=date, slot=slot, room=room, user=user)
                        serializer = BookingSerializer(booking)
                        return Response(serializer.data, status=201)
                return Response({"detail":"No available room for the selected slot and type."}, status=400)

            elif room_type == ROOM_TYPE_CONFERENCE:
                team_id = data.get('team_id')
                if not team_id:
                    return Response({"detail":"team_id required for conference."}, status=400)
                try:
                    team = Team.objects.get(id=team_id)
                except Team.DoesNotExist:
                    return Response({"detail":"Team not found."}, status=404)

                if team.headcount() < 3:
                    return Response({"detail":"Conference rooms require team size >= 3."}, status=400)

                conflict = Booking.objects.select_for_update().filter(date=date, slot=slot, cancelled=False).filter(Q(team=team) | Q(user__in=team.member_users())).exists()
                if conflict:
                    return Response({"detail":"Team or member already has a booking for this slot."}, status=400)

                candidates = Room.objects.select_for_update().filter(room_type=ROOM_TYPE_CONFERENCE).order_by('id')
                needed_seats = team.effective_seat_count()
                for room in candidates:
                    if room.capacity < needed_seats:
                        continue
                    already = Booking.objects.filter(room=room, date=date, slot=slot, cancelled=False).exists()
                    if not already:
                        booking = Booking.objects.create(date=date, slot=slot, room=room, team=team)
                        serializer = BookingSerializer(booking)
                        return Response(serializer.data, status=201)
                return Response({"detail":"No available room for the selected slot and type."}, status=400)

            elif room_type == ROOM_TYPE_SHARED:
                user_id = data.get('user_id')
                if not user_id:
                    return Response({"detail":"user_id required for shared desk booking."}, status=400)
                try:
                    user = User.objects.get(id=user_id)
                except User.DoesNotExist:
                    return Response({"detail":"User not found."}, status=404)

                conflict = Booking.objects.select_for_update().filter(date=date, slot=slot, cancelled=False).filter(Q(user=user) | Q(team__teammember__user=user)).exists()
                if conflict:
                    return Response({"detail":"User already has a booking for this slot."}, status=400)

                user_consumes_seat = not user.is_child()

                candidates = Room.objects.select_for_update().filter(room_type=ROOM_TYPE_SHARED).order_by('id')
                for room in candidates:
                    current_bookings = Booking.objects.filter(room=room, date=date, slot=slot, cancelled=False)
                    seat_consumers = 0
                    for b in current_bookings:
                        if b.user and not b.user.is_child():
                            seat_consumers += 1
                        elif b.team:
                            seat_consumers += b.team.effective_seat_count()
                    if seat_consumers + (1 if user_consumes_seat else 0) <= room.capacity:
                        booking = Booking.objects.create(date=date, slot=slot, room=room, user=user)
                        serializer = BookingSerializer(booking)
                        return Response(serializer.data, status=201)
                return Response({"detail":"No available room for the selected slot and type."}, status=400)

            else:
                return Response({"detail":"Invalid room_type."}, status=400)


class CancelBookingView(views.APIView):
    @swagger_auto_schema(
        responses={
            200: openapi.Response(description="Booking cancelled successfully"),
            404: "Booking not found",
            400: "Booking already cancelled"
        }
    )
    def post(self, request, booking_id):
        try:
            booking = Booking.objects.select_for_update().get(id=booking_id)
        except Booking.DoesNotExist:
            return Response({"detail":"Booking not found."}, status=404)
        if booking.cancelled:
            return Response({"detail":"Booking already cancelled."}, status=400)
        booking.cancelled = True
        booking.save()
        return Response({"detail":"Booking cancelled."}, status=200)


class ListBookingsView(generics.ListAPIView):
    queryset = Booking.objects.filter(cancelled=False).order_by('-date', 'slot')
    serializer_class = BookingSerializer


class AvailableRoomsView(views.APIView):
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('date', openapi.IN_QUERY, description="Date (YYYY-MM-DD)", type=openapi.TYPE_STRING, required=True),
            openapi.Parameter('slot', openapi.IN_QUERY, description="Slot hour (9-17)", type=openapi.TYPE_INTEGER, required=True),
        ]
    )
    def get(self, request):
        date_str = request.query_params.get('date')
        slot = request.query_params.get('slot')
        if not date_str or not slot:
            return Response({"detail":"Provide date and slot query params."}, status=400)
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
            slot = int(slot)
        except Exception:
            return Response({"detail":"Invalid date/slot format."}, status=400)

        rooms = Room.objects.all()
        result = []
        for room in rooms:
            if room.room_type in (ROOM_TYPE_PRIVATE, ROOM_TYPE_CONFERENCE):
                occupied = Booking.objects.filter(room=room, date=date, slot=slot, cancelled=False).exists()
                available = not occupied
                result.append({"room_id": room.id, "name": room.name, "type": room.room_type, "capacity": room.capacity, "available": available})
            else:
                current_bookings = Booking.objects.filter(room=room, date=date, slot=slot, cancelled=False)
                seat_consumers = 0
                for b in current_bookings:
                    if b.user and not b.user.is_child():
                        seat_consumers += 1
                    elif b.team:
                        seat_consumers += b.team.effective_seat_count()
                free_seats = max(0, room.capacity - seat_consumers)
                result.append({"room_id": room.id, "name": room.name, "type": room.room_type, "capacity": room.capacity, "free_seats": free_seats})
        return Response(result)
