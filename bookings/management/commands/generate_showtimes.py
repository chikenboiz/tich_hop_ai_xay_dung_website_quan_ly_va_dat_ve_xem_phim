from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.core.exceptions import ValidationError
from bookings.models import Movie, Room, Showtime


class Command(BaseCommand):
    help = 'Ensure each active movie has at least 5 upcoming showtimes across the next 7 days'

    @staticmethod
    def safe(text, length=40):
        """Encode text to ASCII safely for Windows cp1252 terminal."""
        return text[:length].encode('ascii', 'replace').decode('ascii')

    def add_arguments(self, parser):
        parser.add_argument(
            '--max-movies', type=int, default=20,
            help='Max number of movies to process (sorted by rating, default: 20)'
        )
        parser.add_argument(
            '--target-count', type=int, default=5,
            help='Target number of upcoming showtimes per movie (default: 5)'
        )
        parser.add_argument(
            '--days', type=int, default=7,
            help='Number of days ahead to schedule (default: 7)'
        )
        parser.add_argument(
            '--all-movies', action='store_true',
            help='Process all movies instead of top N'
        )

    def handle(self, *args, **options):
        max_movies = options['max_movies']
        target_count = options['target_count']
        num_days = options['days']
        all_movies_flag = options['all_movies']

        now = timezone.now()

        # Get movies
        qs = Movie.objects.order_by('-vote_average', '-id')
        if not all_movies_flag:
            qs = qs[:max_movies]
        movies = list(qs)

        # Get rooms
        rooms = list(Room.objects.all())
        if not rooms:
            self.stdout.write(self.style.ERROR('No rooms found. Create rooms in Admin first.'))
            return

        # Room -> format + price mapping
        room_config = {}
        for room in rooms:
            name_upper = room.name.upper()
            if 'IMAX' in name_upper:
                room_config[room.id] = ('IMAX', 150000)
            elif '3D' in name_upper:
                room_config[room.id] = ('3D', 120000)
            else:
                room_config[room.id] = ('2D', 90000)

        # Time slots (hour, minute) - spaced 2h45m apart to fit ~120min movie + 25min cleanup
        TIME_SLOTS = [
            (9,  0),   # 09:00
            (11, 45),  # 11:45
            (14, 30),  # 14:30
            (17, 15),  # 17:15
            (20, 0),   # 20:00
            (22, 30),  # 22:30
        ]

        total_created = 0
        total_skipped = 0

        self.stdout.write(
            f'\nProcessing {len(movies)} movies | Target: {target_count} showtimes/movie | {num_days} days ahead\n'
            + '-' * 60
        )

        for movie in movies:
            existing_count = Showtime.objects.filter(
                movie=movie,
                start_time__gt=now
            ).count()

            needed = max(0, target_count - existing_count)

            if needed == 0:
                self.stdout.write(f'  [OK] {self.safe(movie.title)}: already has {existing_count} upcoming showtimes')
                continue

            self.stdout.write(f'  [+] Adding {needed} showtimes for: {self.safe(movie.title)} (has {existing_count})')

            created_for_movie = 0

            for day_offset in range(num_days):
                if created_for_movie >= needed:
                    break

                target_date = (now + timedelta(days=day_offset)).date()

                for room in rooms:
                    if created_for_movie >= needed:
                        break

                    fmt, price = room_config.get(room.id, ('2D', 90000))

                    for hour, minute in TIME_SLOTS:
                        if created_for_movie >= needed:
                            break

                        local_dt = datetime(
                            target_date.year, target_date.month, target_date.day,
                            hour, minute, 0
                        )
                        aware_dt = timezone.make_aware(local_dt)

                        # Skip past times
                        if aware_dt <= now:
                            continue

                        # Skip if this movie already has a showtime at this exact time
                        if Showtime.objects.filter(movie=movie, start_time=aware_dt).exists():
                            continue

                        new_st = Showtime(
                            movie=movie,
                            room=room,
                            start_time=aware_dt,
                            format_type=fmt,
                            subtitle_type='SUB',
                            base_price=price,
                        )

                        try:
                            new_st.full_clean()
                            new_st.save()
                            created_for_movie += 1
                            total_created += 1
                            self.stdout.write(
                                f'      -> {target_date} {hour:02d}:{minute:02d} | {room.name} | {fmt} | {price:,}d'
                            )
                        except ValidationError:
                            total_skipped += 1  # Room conflict, skip
                        except Exception as e:
                            self.stdout.write(self.style.ERROR(f'      [ERROR] {e}'))
                            total_skipped += 1

            if created_for_movie < needed:
                self.stdout.write(
                    f'      [!] Only created {created_for_movie}/{needed} (no free slots in {num_days} days)'
                )

        self.stdout.write(self.style.SUCCESS(
            f'\n{"=" * 60}'
            f'\nDone! Created: {total_created} new showtimes | Skipped (conflicts): {total_skipped}'
        ))
