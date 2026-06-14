import threading
import time
import logging
from django.core.management import call_command

logger = logging.getLogger(__name__)

def update_loop():
    logger.info("Scheduler thread started.")
    # Chờ 10 giây ban đầu để Django khởi động hoàn toàn
    time.sleep(10)
    
    while True:
        try:
            print("[Scheduler] Bắt đầu tự động cập nhật phim từ API...", flush=True)
            call_command('import_movies')
        except Exception as e:
            print(f"[Scheduler] Lỗi khi cập nhật phim: {e}", flush=True)
            logger.error(f"Scheduler error in import_movies: {e}")
            
        try:
            print("[Scheduler] Bắt đầu tự động tạo lịch chiếu cho các phim...", flush=True)
            call_command('generate_showtimes')
        except Exception as e:
            print(f"[Scheduler] Lỗi khi tạo lịch chiếu: {e}", flush=True)
            logger.error(f"Scheduler error in generate_showtimes: {e}")
            
        print("[Scheduler] Hoàn tất chu kỳ cập nhật. Lượt tiếp theo sau 6 giờ.", flush=True)
        # Lặp lại sau mỗi 6 giờ
        time.sleep(6 * 3600)

def start_scheduler():
    thread = threading.Thread(target=update_loop, name="ShowtimeScheduler")
    thread.daemon = True  # Luồng daemon tự động dừng khi server tắt
    thread.start()
