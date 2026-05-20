from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from bookings.models import Booking

class Command(BaseCommand):
    help = 'Gửi thông báo nhắc nhở khách hàng trước giờ chiếu 2 tiếng'

    def handle(self, *args, **kwargs):
        now = timezone.now()
        target_time_start = now + timedelta(hours=1, minutes=50)
        target_time_end = now + timedelta(hours=2, minutes=10)

        upcoming_bookings = Booking.objects.filter(
            status='CONFIRMED',
            showtime__start_time__gte=target_time_start,
            showtime__start_time__lte=target_time_end
        )

        if not upcoming_bookings.exists():
            self.stdout.write("Không có suất chiếu nào gần tới (trong ~2H) cần nhắc nhở.")
            return

        count = 0
        for booking in upcoming_bookings:
            email = booking.customer_email or booking.user.email
            phone = booking.customer_phone
            movie_title = booking.showtime.movie.title
            
            # Logic thực tế có thể gọi Twilio SMS API hoặc SendGrid Email. Ở đây mock in ra terminal
            message = f"Nhắc nhở: Phim {movie_title} sắp chiếu. Vui lòng đến sớm 15p."
            self.stdout.write(self.style.SUCCESS(f"Đã gửi -> Email: {email} | Phone: {phone} | Nội dung: {message}"))
            count += 1
            
        self.stdout.write(self.style.SUCCESS(f"Hoàn tất gửi {count} nhắc nhở!"))
