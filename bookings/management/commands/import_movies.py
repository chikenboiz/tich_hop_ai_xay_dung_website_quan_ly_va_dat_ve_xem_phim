import urllib.request
import json
import re
from django.core.management.base import BaseCommand
from bookings.models import Movie
from django.utils import timezone
from django.core.files import File

class Command(BaseCommand):
    help = 'Import 10 movies from phimapi.com (kkphim data source)'

    def handle(self, *args, **kwargs):
        self.stdout.write("Fetching latest movies from API...")
        url = 'https://phimapi.com/danh-sach/phim-moi-cap-nhat?page=1'
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        try:
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode('utf-8'))
                items = data.get('items', [])[:10]
                
                count = 0
                for item in items:
                    title = item.get('name')
                    slug = item.get('slug')
                    poster_url = item.get('poster_url')
                    if poster_url and not poster_url.startswith('http'):
                        # PhimAPI absolute image URL Domain
                        poster_url = 'https://phimimg.com/' + poster_url
                        
                    detail_url = f"https://phimapi.com/phim/{slug}"
                    detail_req = urllib.request.Request(detail_url, headers={'User-Agent': 'Mozilla/5.0'})
                    try:
                        with urllib.request.urlopen(detail_req) as d_response:
                            d_data = json.loads(d_response.read().decode('utf-8'))
                            movie_info = d_data.get('movie', {})
                            
                            desc = movie_info.get('content', 'Đang cập nhật...')
                            clean_desc = re.sub('<[^<]+?>', '', desc) # Remove HTML tags
                            
                            trailer = movie_info.get('trailer_url', '')
                            duration_str = movie_info.get('time', '120 phút')
                            try:
                                duration_int = int(''.join(filter(str.isdigit, duration_str)) or 120)
                            except:
                                duration_int = 120
                                
                            directors = movie_info.get('director', [])
                            director = ", ".join(directors) if isinstance(directors, list) else str(directors)
                            actors = movie_info.get('actor', [])
                            cast = ", ".join(actors) if isinstance(actors, list) else str(actors)
                            
                            movie, created = Movie.objects.get_or_create(
                                title=title,
                                defaults={
                                    'description': clean_desc[:999],
                                    'duration': duration_int,
                                    'release_date': timezone.now().date(),
                                    'director': director[:99],
                                    'cast': cast[:254],
                                    'trailer_url': trailer,
                                    'age_limit': 'C16' if 'kinh dị' in clean_desc.lower() else 'P',
                                }
                            )
                            
                            if created and poster_url:
                                try:
                                    img_path, _ = urllib.request.urlretrieve(poster_url)
                                    with open(img_path, 'rb') as f:
                                        movie.poster.save(f"{slug}.jpg", File(f))
                                except Exception as img_e:
                                    self.stdout.write(self.style.WARNING(f"Failed to download poster for {title}"))
                            
                            count += 1
                            self.stdout.write(self.style.SUCCESS(f'Imported: {title}'))
                    except Exception as e:
                        self.stdout.write(self.style.WARNING(f'Failed details for {title}: {e}'))
                        
                self.stdout.write(self.style.SUCCESS(f'Hoàn tất! Đã import thành công {count} bộ phim mới vào CSDL.'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error fetching API: {e}'))
