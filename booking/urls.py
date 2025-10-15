from django.urls import path
from .views import BookRoomView, CancelBookingView, ListBookingsView, AvailableRoomsView

urlpatterns = [
    path('bookings/', BookRoomView.as_view(), name='book-room'),
    path('cancel/<uuid:booking_id>/', CancelBookingView.as_view(), name='cancel-booking'),
    path('bookings/list/', ListBookingsView.as_view(), name='list-bookings'),
    path('rooms/available/', AvailableRoomsView.as_view(), name='available-rooms'),
]
