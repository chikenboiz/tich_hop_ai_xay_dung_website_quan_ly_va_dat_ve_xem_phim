from django.core.management.base import BaseCommand
from bookings.models import Movie
from bookings.signals import update_movie_rating

class Command(BaseCommand):
    help = 'Recalculates the average rating for all movies based on reviews'

    def handle(self, *args, **options):
        movies = Movie.objects.all()
        count = 0
        self.stdout.write('Starting rating recalculation...')
        
        for movie in movies:
            update_movie_rating(movie)
            count += 1
            
        self.stdout.write(self.style.SUCCESS(f'Successfully recalculated ratings for {count} movies.'))
