import urllib.request
import json
import os
import time
from django.core.management.base import BaseCommand
from django.core.files import File
from django.utils.text import slugify
from bookings.models import Movie, Genre
from django.utils import timezone
from datetime import datetime

class Command(BaseCommand):
    help = 'Import now playing movies from TMDB'

    def handle(self, *args, **kwargs):
        # TMDB API Token provided by user
        token = "eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiI0MTMwNjg4ZjBlMDJhN2UxMDMxN2MxMGQ1NDFhZTBiZSIsIm5iZiI6MTc3ODQ5MDQ3NS41NjYwMDAyLCJzdWIiOiI2YTAxOWM2YmQyMDJhYWVjZjc3OTk5ZDUiLCJzY29wZXMiOlsiYXBpX3JlYWQiXSwidmVyc2lvbiI6MX0.aLwySYOZum6jKhj1ObvlcAMOwS-CsI-RFChYwE743BM"
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json;charset=utf-8'
        }

        self.stdout.write("Fetching genres from TMDB...")
        genre_url = "https://api.themoviedb.org/3/genre/movie/list?language=vi"
        req_genre = urllib.request.Request(genre_url, headers=headers)
        with urllib.request.urlopen(req_genre) as response:
            genre_data = json.loads(response.read().decode('utf-8'))
            for g in genre_data.get('genres', []):
                Genre.objects.get_or_create(id=g['id'], defaults={'name': g['name']})
        
        self.stdout.write("Fetching now playing movies from TMDB...")
        # Get Now Playing movies
        now_playing_url = "https://api.themoviedb.org/3/movie/now_playing?language=vi&page=1&region=VN"
        req_movies = urllib.request.Request(now_playing_url, headers=headers)
        
        try:
            with urllib.request.urlopen(req_movies) as response:
                data = json.loads(response.read().decode('utf-8'))
                results = data.get('results', [])
                
                count = 0
                for item in results:
                    movie_id = item.get('id')
                    title = item.get('title')
                    
                    # Fetch detailed info for each movie (trailer, cast, director)
                    detail_url = f"https://api.themoviedb.org/3/movie/{movie_id}?language=vi&append_to_response=videos,credits"
                    req_detail = urllib.request.Request(detail_url, headers=headers)
                    
                    try:
                        with urllib.request.urlopen(req_detail) as d_response:
                            movie_detail = json.loads(d_response.read().decode('utf-8'))
                            
                            # Extract data
                            description = movie_detail.get('overview') or "Chưa có mô tả."
                            release_date_str = movie_detail.get('release_date')
                            try:
                                release_date = datetime.strptime(release_date_str, "%Y-%m-%d").date() if release_date_str else timezone.now().date()
                            except:
                                release_date = timezone.now().date()
                                
                            duration = movie_detail.get('runtime') or 120
                            vote_average = movie_detail.get('vote_average') or 0.0
                            
                            # Director and Cast
                            credits = movie_detail.get('credits', {})
                            cast_list = [c.get('name') for c in credits.get('cast', [])[:10]]
                            cast = ", ".join(cast_list)
                            
                            director = ""
                            for crew in credits.get('crew', []):
                                if crew.get('job') == 'Director':
                                    director = crew.get('name')
                                    break
                            
                            # Trailer
                            trailer_url = ""
                            videos = movie_detail.get('videos', {}).get('results', [])
                            for v in videos:
                                if v.get('site') == 'YouTube' and v.get('type') == 'Trailer':
                                    trailer_url = f"https://www.youtube.com/watch?v={v.get('key')}"
                                    break
                            
                            # Determine Age Limit based on genres or adult flag
                            age_limit = 'P'
                            genre_names = [g.get('name').lower() for g in movie_detail.get('genres', [])]
                            if 'kinh dị' in genre_names or 'hành động' in genre_names:
                                age_limit = 'C16'
                            if movie_detail.get('adult'):
                                age_limit = 'C18'

                            # Create or Update Movie
                            movie, created = Movie.objects.update_or_create(
                                title=title,
                                defaults={
                                    'slug': slugify(title),
                                    'description': description,
                                    'release_date': release_date,
                                    'duration': duration,
                                    'vote_average': vote_average,
                                    'director': director,
                                    'cast': cast,
                                    'trailer_url': trailer_url,
                                    'age_limit': age_limit,
                                }
                            )

                            # Assign Genres
                            tmdb_genres = movie_detail.get('genres', [])
                            for g in tmdb_genres:
                                genre_obj, _ = Genre.objects.get_or_create(id=g['id'], defaults={'name': g['name']})
                                movie.genres.add(genre_obj)

                            # Download Images
                            poster_path = movie_detail.get('poster_path')
                            backdrop_path = movie_detail.get('backdrop_path')

                            if poster_path:
                                poster_url = f"https://image.tmdb.org/t/p/w500{poster_path}"
                                try:
                                    img_temp, _ = urllib.request.urlretrieve(poster_url)
                                    with open(img_temp, 'rb') as f:
                                        movie.poster.save(f"{movie_id}_poster.jpg", File(f), save=True)
                                except Exception as e:
                                    self.stdout.write(f"Error downloading poster for {title}: {e}")

                            if backdrop_path:
                                backdrop_url = f"https://image.tmdb.org/t/p/original{backdrop_path}"
                                try:
                                    img_temp, _ = urllib.request.urlretrieve(backdrop_url)
                                    with open(img_temp, 'rb') as f:
                                        movie.backdrop.save(f"{movie_id}_backdrop.jpg", File(f), save=True)
                                except Exception as e:
                                    self.stdout.write(f"Error downloading backdrop for {title}: {e}")

                            movie.save()
                            count += 1
                            self.stdout.write(self.style.SUCCESS(f"Imported: {title}"))

                    except Exception as e:
                        self.stdout.write(self.style.ERROR(f"Error fetching details for {title}: {e}"))
                
                self.stdout.write(self.style.SUCCESS(f"Finished! Imported {count} movies from TMDB."))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error fetching Now Playing movies: {e}"))
