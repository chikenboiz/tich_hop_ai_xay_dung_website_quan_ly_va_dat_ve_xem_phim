from django.apps import AppConfig
import os

class BookingsConfig(AppConfig):
    name = 'bookings'

    def ready(self):
        import bookings.signals
        
        # Khởi chạy bộ lập lịch tự động cập nhật phim & lịch chiếu
        if os.environ.get('RUN_MAIN') == 'true':
            from .scheduler import start_scheduler
            start_scheduler()
