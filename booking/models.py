import uuid
from django.db import models
from django.utils import timezone

SLOT_CHOICES = [(h, f"{h}:00 - {h+1}:00") for h in range(9, 18)]
ROOM_TYPE_PRIVATE = "private"
ROOM_TYPE_CONFERENCE = "conference"
ROOM_TYPE_SHARED = "shared"
ROOM_TYPE_CHOICES = [
    (ROOM_TYPE_PRIVATE, "Private"),
    (ROOM_TYPE_CONFERENCE, "Conference"),
    (ROOM_TYPE_SHARED, "Shared Desk"),
]

class User(models.Model):
    name = models.CharField(max_length=200)
    age = models.PositiveIntegerField()
    gender = models.CharField(max_length=20, blank=True, null=True)

    def is_child(self):
        return self.age < 10

    def __str__(self):
        return f"{self.name} ({self.id})"

class Team(models.Model):
    name = models.CharField(max_length=200)

    def member_users(self):
        return User.objects.filter(teammember__team=self)

    def headcount(self):
        return self.member_users().count()

    def effective_seat_count(self):
        return self.member_users().filter(age__gte=10).count()

    def __str__(self):
        return self.name

class TeamMember(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)

class Room(models.Model):
    name = models.CharField(max_length=100, unique=True)
    room_type = models.CharField(max_length=20, choices=ROOM_TYPE_CHOICES)
    capacity = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.name} ({self.room_type})"

class Booking(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(default=timezone.now)
    date = models.DateField()
    slot = models.IntegerField(choices=SLOT_CHOICES)
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='bookings')
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='bookings')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, null=True, blank=True, related_name='bookings')
    cancelled = models.BooleanField(default=False)

    class Meta:
        indexes = [models.Index(fields=['date', 'slot'])]
        constraints = [
            models.UniqueConstraint(fields=['room', 'date', 'slot'], condition=models.Q(cancelled=False), name='unique_room_slot_active'),
        ]

    def __str__(self):
        by = f"user={self.user}" if self.user else f"team={self.team}"
        return f"Booking {self.id} room={self.room.name} date={self.date} slot={self.slot} by={by}"
