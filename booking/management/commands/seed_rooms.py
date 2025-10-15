from django.core.management.base import BaseCommand
from booking.models import Room

class Command(BaseCommand):
    help = 'Seed initial rooms: 8 private, 4 conference, 3 shared'

    def handle(self, *args, **kwargs):
        for i in range(1,9):
            Room.objects.get_or_create(name=f'Private-{i}', room_type='private', capacity=1)
        for i in range(1,5):
            Room.objects.get_or_create(name=f'Conference-{i}', room_type='conference', capacity=8)
        for i in range(1,4):
            Room.objects.get_or_create(name=f'Shared-{i}', room_type='shared', capacity=4)
        self.stdout.write(self.style.SUCCESS('Seeded rooms'))
