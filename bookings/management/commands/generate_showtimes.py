import random
from django.core.management.base import BaseCommand
from bookings.models import Movie, Room, Showtime
from django.utils import timezone
from datetime import timedelta

class Command(BaseCommand):
    help = 'Generate fake showtimes for movies missing showtimes'

    def handle(self, *args, **kwargs):
        movies = list(Movie.objects.all())
        rooms = list(Room.objects.all())
        
        if not rooms:
            self.stdout.write(self.style.ERROR("No rooms found in the database. Please create one in Admin first."))
            return
            
        count = 0
        now = timezone.now()
        
        for movie in movies:
            # Check if it has showtimes, if not, generate 3 random ones over the next few days
            if not Showtime.objects.filter(movie=movie).exists():
                for i in range(3):
                    random_room = random.choice(rooms)
                    random_days = random.randint(0, 3)
                    random_hours = random.randint(6, 23)
                    
                    start_time = now.replace(hour=random_hours, minute=0, second=0, microsecond=0) + timedelta(days=random_days)
                    Showtime.objects.create(
                        movie=movie,
                        room=random_room,
                        start_time=start_time,
                        format_type=random.choice(['2D', '3D']),
                        subtitle_type=random.choice(['SUB', 'DUB']),
                        base_price=90000
                    )
                    count += 1
                    
        self.stdout.write(self.style.SUCCESS(f'Successfully generated {count} showtimes!'))
