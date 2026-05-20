import os
import requests
import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from django.utils.text import slugify
from django.utils import timezone
from django.core.cache import cache
from bookings.models import Movie, Room, Showtime, Seat

class Command(BaseCommand):
    help = 'Update cinema data: Add rooms, coming soon movies, and generate showtimes'

    def handle(self, *args, **kwargs):
        now = timezone.now()
        today = now.date()

        # 1. Add Rooms
        for i in range(2, 4):
            room_name = f"Phòng {i}"
            room, created = Room.objects.get_or_create(name=room_name, defaults={'total_seats': 100})
            if created:
                self.stdout.write(f"Created {room_name}")
                # Create seats for the room
                seats_to_create = []
                rows = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J']
                for r in rows:
                    for n in range(1, 11):
                        stype = 'REGULAR'
                        if r in ['H', 'I']: stype = 'VIP'
                        if r == 'J': stype = 'COUPLE'
                        seats_to_create.append(Seat(room=room, row=r, number=n, seat_type=stype))
                Seat.objects.bulk_create(seats_to_create)

        # 2. Add Coming Soon Movies
        coming_soon_data = [
            {
                "title": "Bù Nhìn Bóng Đêm (The Scarecrow)",
                "description": "Bị giáng chức về vùng quê Gangseong, cựu thám tử sừng sỏ Kang Tae-ju rơi vào tâm điểm của chuỗi vụ án giết người hàng loạt rúng động. Để lật tẩy sự thật tàn khốc bị vùi lấp suốt 31 năm...",
                "poster_url": "https://phimimg.com/upload/vod/20260421-1/f650d2178218b84e7277bdafbf2a95b9.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=y6SIa6tuSfg",
                "director": "Park Joon-woo",
                "cast": "Park Hae-soo, Lee Hee-jun, Kwak Sun-young, Seo Ji-hye",
                "duration": 65,
                "release_date": today + timedelta(days=30), # Coming Soon
                "age_limit": "C18",
                "rating": 5.0
            },
            {
                "title": "Trò Đùa Huyết Thống (Bloodline Game)",
                "description": "Sau nhiều năm xa xứ, Dylan trở về Việt Nam để trả thù mẹ kế và người em cùng cha khác mẹ đã từng hãm hại anh để giành quyền thừa kế...",
                "poster_url": "https://phimimg.com/upload/vod/20260411-1/1e05fe777dd325484caeac8f4d4d972e.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=npEBAUk1O4o",
                "director": "Trần Toàn",
                "cast": "Trần Nhật Hào, Hoài An, Quốc Tân, Khánh Linh, Song Dương",
                "duration": 45,
                "release_date": today + timedelta(days=45), # Coming Soon
                "age_limit": "C16",
                "rating": 0.0
            },
            {
                "title": "Bóng Ma Hạnh Phúc (The Ghost Of Happiness)",
                "description": "Bóng Ma Hạnh Phúc xoay quanh cuộc hôn nhân đầy rạn nứt giữa Hoàng Dũng và Thanh Mai khi người vợ từ bỏ sự nghiệp để làm hậu phương nhưng lại bị chồng phản bội...",
                "poster_url": "https://phimimg.com/upload/vod/20260411-1/e846238c395ac0fea302be8b608ddab0.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=GqClfflHpfQ",
                "director": "Nguyễn Dương",
                "cast": "Lương Thế Thành, Lê Phương, Ngân Hòa, Tăng Huỳnh Như",
                "duration": 45,
                "release_date": today + timedelta(days=60), # Coming Soon
                "age_limit": "C16",
                "rating": 0.0
            },
            {
                "title": "Yêu Được Chưa (Let's Begin Again)",
                "description": "Sau khi bị mối tình đầu phản bội, Wayruree luôn phải vật lộn với nỗi đau và không còn niềm tin vào tình yêu. Mọi thứ bắt đầu thay đổi khi cô gặp Mr. TJ...",
                "poster_url": "https://phimimg.com/upload/vod/20260428-1/d563a77898b12886e0cc5eea272f1745.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=CUogWexph10",
                "director": "Đang cập nhật",
                "cast": "Pichukkana Wongsarattanasin, Chutavuth Pattarakampol, Parisaya Jaronetisat",
                "duration": 57,
                "release_date": today + timedelta(days=15), # Coming Soon
                "age_limit": "P",
                "rating": 0.0
            },
            {
                "title": "Thị Trấn Ác Mộng (Phần 4) (FROM (Season 4))",
                "description": "Làm sáng tỏ bí ẩn về một thành phố ở Trung Mỹ giam giữ tất cả những ai bước vào. Khi các cư dân đấu tranh để trở lại bình thường và tìm kiếm một lối thoát...",
                "poster_url": "https://phimimg.com/upload/vod/20260423-1/95cb687835c1321b9ebc17330ecbd20d.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=GV-amY8PMu0",
                "director": "John Griffin",
                "cast": "Harold Perrineau, Catalina Sandino Moreno, Eion Bailey",
                "duration": 50,
                "release_date": today + timedelta(days=90), # Coming Soon
                "age_limit": "C18",
                "rating": 4.1
            }
        ]

        for data in coming_soon_data:
            slug = slugify(data['title'])[:50]
            movie, created = Movie.objects.update_or_create(
                title=data['title'],
                defaults={
                    'slug': slug,
                    'description': data['description'],
                    'trailer_url': data['trailer_url'],
                    'director': data['director'],
                    'cast': data['cast'],
                    'duration': data['duration'],
                    'release_date': data['release_date'],
                    'age_limit': data['age_limit'],
                    'vote_average': data['rating'],
                }
            )
            if created or not movie.poster:
                try:
                    response = requests.get(data['poster_url'])
                    if response.status_code == 200:
                        movie.poster.save(f"{slug}.jpg", ContentFile(response.content), save=True)
                except:
                    pass
            if created:
                self.stdout.write(f"Added Coming Soon movie {coming_soon_data.index(data)+1}")

        # 3. Update existing movies to be "Now Showing" (if they are 2026-01-01)
        updated_count = Movie.objects.filter(release_date__year=2026, release_date__month=1, release_date__day=1).update(release_date=today - timedelta(days=7))
        self.stdout.write(f"Updated {updated_count} movies to Now Showing.")

        # 4. Generate Showtimes for Now Showing movies
        rooms = list(Room.objects.all())
        now_showing = Movie.objects.filter(release_date__lte=today)
        st_count = 0
        for movie in now_showing:
            # Generate 5 showtimes for each now showing movie over the next 2 days
            for i in range(5):
                random_room = random.choice(rooms)
                random_days = random.randint(0, 2)
                random_hours = random.randint(9, 22)
                start_time = now.replace(hour=random_hours, minute=0, second=0, microsecond=0) + timedelta(days=random_days)
                
                # Simple collision check for the same room at the same time (approximate)
                if not Showtime.objects.filter(room=random_room, start_time=start_time).exists():
                    Showtime.objects.create(
                        movie=movie,
                        room=random_room,
                        start_time=start_time,
                        format_type=random.choice(['2D', '3D']),
                        subtitle_type=random.choice(['SUB', 'DUB']),
                        base_price=random.choice([75000, 90000, 110000])
                    )
                    st_count += 1
        
        self.stdout.write(self.style.SUCCESS(f"Generated {st_count} new showtimes."))

        # 5. Clear Cache
        cache.clear()
        self.stdout.write(self.style.SUCCESS("Cache cleared successfully."))
