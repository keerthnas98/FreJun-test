from django.core.management.base import BaseCommand
from booking.models import Room, Team, User, Booking
from django.utils import timezone
import random
import datetime

class Command(BaseCommand):
    help = "Seed Rooms, Teams, Users, and Bookings"

    def handle(self, *args, **kwargs):
        self.stdout.write("Seeding data...")

        # --- Rooms ---
        rooms_data = [
            {"name": "Alpha", "room_type": "private", "capacity": 2},
            {"name": "Beta", "room_type": "conference", "capacity": 6},
            {"name": "Gamma", "room_type": "shared", "capacity": 10},
            {"name": "Delta", "room_type": "private", "capacity": 1},
            {"name": "Epsilon", "room_type": "conference", "capacity": 8},
        ]
        for r in rooms_data:
            Room.objects.update_or_create(name=r["name"], defaults=r)
        self.stdout.write(f"{len(rooms_data)} rooms seeded.")

        # --- Teams ---
        teams_data = ["Engineering", "Marketing", "Design"]
        teams = []
        for t in teams_data:
            team, _ = Team.objects.update_or_create(name=t)
            teams.append(team)
        self.stdout.write(f"{len(teams_data)} teams seeded.")

        # --- Users ---
        users_data = [
            {"name": "Alice", "age": 30, "gender": "F"},
            {"name": "Bob", "age": 35, "gender": "M"},
            {"name": "Charlie", "age": 28, "gender": "M"},
            {"name": "Diana", "age": 32, "gender": "F"},
            {"name": "Eve", "age": 26, "gender": "F"},
        ]
        users = []
        for u in users_data:
            user, _ = User.objects.update_or_create(name=u["name"], defaults=u)
            users.append(user)
        self.stdout.write(f"{len(users_data)} users seeded.")

        # --- Bookings ---
        slots = [9,10,11,12,13,14,15,16,17]
        today = timezone.now().date()
        for _ in range(10):  # create 10 bookings
            room = random.choice(Room.objects.all())
            user = random.choice(users)
            team = random.choice(teams)
            slot = random.choice(slots)
            date = today + datetime.timedelta(days=random.randint(0, 5))

            # Avoid duplicate room+date+slot (active bookings)
            if not Booking.objects.filter(room=room, date=date, slot=slot, cancelled=False).exists():
                Booking.objects.create(room=room, user=user, team=team, date=date, slot=slot)
        self.stdout.write("10 bookings seeded.")

        self.stdout.write(self.style.SUCCESS("Seeding complete!"))
