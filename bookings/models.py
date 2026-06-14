from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# 1. Các lựa chọn (Choices)
AGE_LIMIT_CHOICES = [
    ('P', 'P'),
    ('K', 'K'),
    ('C13', 'C13'),
    ('C16', 'C16'),
    ('C18', 'C18'),
]

SHOW_FORMAT_CHOICES = [
    ('2D', '2D'),
    ('3D', '3D'),
    ('IMAX', 'IMAX'),
]

SUBTITLE_CHOICES = [
    ('SUB', 'Phụ đề'),
    ('DUB', 'Lồng tiếng'),
    ('BOTH', 'Song ngữ'),
]

SEAT_TYPE_CHOICES = [
    ('REGULAR', 'Thường'),
    ('VIP', 'VIP'),
    ('COUPLE', 'Ghế đôi'),
]

MEMBERSHIP_TIERS = [
    ('STANDARD', 'Standard'),
    ('VIP', 'VIP'),
    ('PLATINUM', 'Platinum'),
]

ROLE_CHOICES = [
    ('customer', 'Khách hàng'),
    ('staff', 'Nhân viên POS/Check-in'),
    ('manager', 'Quản lý rạp'),
    ('admin', 'Quản trị viên'),
]

# User Profile (Membership)
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    age = models.IntegerField(default=18, null=True, blank=True, help_text="Tuổi khách hàng để xác thực")
    points = models.IntegerField(default=0)
    membership_tier = models.CharField(max_length=20, choices=MEMBERSHIP_TIERS, default='STANDARD')
    
    # New fields for role and management
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    cinema_location = models.CharField(max_length=150, blank=True, null=True, help_text="Tên hoặc địa chỉ rạp quản lý")
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    objects = models.Manager()

    def __str__(self):
        return f"{self.user.username} - {self.membership_tier}"

# 2. Thể loại phim
class Genre(models.Model):
    name = models.CharField(max_length=50, unique=True)
    objects = models.Manager()
    
    def __str__(self):
        return str(self.name)

# 3. Phim
class Movie(models.Model):
    title = models.CharField(max_length=200)
    objects = models.Manager()
    slug = models.SlugField(default="", null=True, blank=True)
    description = models.TextField()
    poster = models.ImageField(upload_to='posters/')
    backdrop = models.ImageField(upload_to='backdrops/', blank=True, null=True)
    trailer_url = models.URLField(max_length=500, blank=True, null=True)
    
    director = models.CharField(max_length=100, blank=True, null=True)
    cast = models.TextField(help_text="Danh sách diễn viên, cách nhau bởi dấu phẩy", blank=True, null=True)
    age_limit = models.CharField(max_length=10, choices=AGE_LIMIT_CHOICES, default='P')
    release_date = models.DateField(default=timezone.now)
    duration = models.IntegerField(help_text="Thời lượng phút", default=120)
    genres = models.ManyToManyField(Genre, related_name='movies', blank=True)
    vote_average = models.FloatField(default=0.0, help_text="Tự động tính từ đánh giá của khách hàng")
    is_blockbuster = models.BooleanField(default=False, help_text="Phim bom tấn (phụ phí)")

    def __str__(self):
        return str(self.title)

# new model: Review
class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='reviews')
    objects = models.Manager()
    rating = models.IntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    admin_reply = models.TextField(blank=True, null=True, verbose_name="Phản hồi từ Admin")
    replied_at = models.DateTimeField(blank=True, null=True, verbose_name="Thời gian phản hồi")

    def save(self, *args, **kwargs):
        if self.admin_reply:
            if not self.replied_at:
                self.replied_at = timezone.now()
        else:
            self.replied_at = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} - {self.movie.title}"

# 3. Phòng và Ghế (Cập nhật)
class Room(models.Model):
    name = models.CharField(max_length=50)
    objects = models.Manager()
    total_seats = models.IntegerField(default=0)
    layout_config = models.JSONField(blank=True, null=True) 
    
    def __str__(self):
        return str(self.name)

class Seat(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='seats')
    objects = models.Manager()
    row = models.CharField(max_length=5) # A, B, C...
    number = models.IntegerField() # 1, 2, 3...
    seat_type = models.CharField(max_length=20, choices=SEAT_TYPE_CHOICES, default='REGULAR')
    
    class Meta:
        unique_together = ('room', 'row', 'number')

    def __str__(self):
        return f"{self.room.name} - {self.row}{self.number} ({self.get_seat_type_display()})"

# --- NEW: Ticket Pricing Config ---
class TicketPriceConfig(models.Model):
    format_type = models.CharField(max_length=10, choices=SHOW_FORMAT_CHOICES)
    seat_type = models.CharField(max_length=20, choices=SEAT_TYPE_CHOICES)
    price = models.FloatField()
    objects = models.Manager()

    class Meta:
        unique_together = ('format_type', 'seat_type')

    def __str__(self):
        return f"{self.format_type} | {self.seat_type} | {self.price} VND"

# 4. Suất chiếu
class Showtime(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    objects = models.Manager()
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    start_time = models.DateTimeField()
    format_type = models.CharField(max_length=10, choices=SHOW_FORMAT_CHOICES, default='2D')
    subtitle_type = models.CharField(max_length=10, choices=SUBTITLE_CHOICES, default='SUB')
    base_price = models.FloatField()

    def clean(self):
        super().clean()
        if not self.start_time or not hasattr(self, 'movie') or not hasattr(self, 'room'):
            return

        from django.core.exceptions import ValidationError
        from datetime import timedelta
        
        # Kiểm tra giờ hoạt động (từ 6h sáng)
        local_time = timezone.localtime(self.start_time)
        if local_time.hour < 6:
            raise ValidationError("Suất chiếu phải bắt đầu từ 6:00 sáng đến trước 12:00 đêm.")

        # Tính toán thời gian
        buffer_time = timedelta(minutes=25)
        current_start = self.start_time
        current_end = current_start + timedelta(minutes=self.movie.duration)

        # Truy vấn các suất chiếu trong khoảng +/- 1 ngày của cùng phòng
        start_window = self.start_time - timedelta(days=1)
        end_window = self.start_time + timedelta(days=1)
        existing_showtimes = Showtime.objects.filter(
            room=self.room,
            start_time__range=(start_window, end_window)
        ).select_related('movie')

        if self.pk:
            existing_showtimes = existing_showtimes.exclude(pk=self.pk)

        # Kiểm tra xung đột
        for st in existing_showtimes:
            existing_start = st.start_time
            existing_end = existing_start + timedelta(minutes=st.movie.duration)

            # Logic: (A_start < B_end) AND (B_start < A_end) với B_end và A_end có cộng thêm 25p buffer
            if current_start < (existing_end + buffer_time) and existing_start < (current_end + buffer_time):
                time_str = timezone.localtime(existing_start).strftime('%H:%M')
                raise ValidationError(f"Xung đột lịch chiếu! Suất này đè lên suất '{st.movie.title}' lúc {time_str} (cần ít nhất 25p dọn phòng).")

    def __str__(self):
        # Use str() and ensure formatting is handled safely for the IDE
        time_str = self.start_time.strftime('%H:%M %d/%m') if hasattr(self.start_time, 'strftime') else str(self.start_time)
        return f"{self.movie.title} - {time_str}"

# 5. Dịch vụ (Bắp nước)
class Service(models.Model):
    CATEGORY_CHOICES = [
        ('SET', 'Set / Combo'),
        ('BAP', 'Bắp'),
        ('NUOC', 'Nước'),
    ]
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='BAP')
    objects = models.Manager()
    price = models.FloatField()
    description = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to='services/', blank=True, null=True)

    def __str__(self):
        return str(self.name)

# 6. Khuyến mãi
class Promotion(models.Model):
    code = models.CharField(max_length=20, unique=True)
    objects = models.Manager()
    discount_percentage = models.FloatField(help_text="Giảm giá theo % (0-100)")
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()

    def __str__(self):
        return str(self.code)

# 7. Đặt vé (Booking) - Cập nhật
class Booking(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    objects = models.Manager()
    showtime = models.ForeignKey(Showtime, on_delete=models.CASCADE)
    seats = models.CharField(max_length=255) # "A1,A2"
    
    services = models.ManyToManyField(Service, through='BookingService')
    promotion = models.ForeignKey(Promotion, null=True, blank=True, on_delete=models.SET_NULL)
    
    total_price = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    customer_name = models.CharField(max_length=100, blank=True, null=True)
    customer_phone = models.CharField(max_length=20, blank=True, null=True)
    customer_email = models.EmailField(blank=True, null=True)
    
    STATUS_CHOICES = [
        ('PENDING', 'Chờ thanh toán'), 
        ('CONFIRMED', 'Đã thanh toán'), 
        ('CANCELLED', 'Đã hủy'),
        ('REFUND_PENDING', 'Chờ hoàn vé'),
        ('REFUNDED', 'Đã hoàn vé'),
        ('REFUND_REJECTED', 'Từ chối hoàn vé'),
    ]
    status = models.CharField(max_length=20, default='PENDING', choices=STATUS_CHOICES)

    # POS Check-in & Payment fields
    booking_code = models.CharField(max_length=20, unique=True, blank=True, null=True)
    momo_trans_id = models.CharField(max_length=100, blank=True, null=True)
    qr_code = models.ImageField(upload_to='qrcodes/', blank=True, null=True)
    is_checked_in = models.BooleanField(default=False)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    email_sent = models.BooleanField(default=False, help_text="Đã gửi email xác nhận vé chưa")
    refund_reason = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.showtime}"

    @property
    def is_expired(self):
        """Kiểm tra xem suất chiếu đã kết thúc hay chưa."""
        if not self.showtime:
            return False
        from django.utils import timezone
        movie_duration = self.showtime.movie.duration or 120
        showtime_end = self.showtime.start_time + timezone.timedelta(minutes=movie_duration)
        return timezone.now() > showtime_end

    @property
    def is_late(self):
        """Kiểm tra xem suất chiếu đã bắt đầu nhưng chưa kết thúc hay chưa (khách đi trễ)."""
        if not self.showtime:
            return False
        from django.utils import timezone
        movie_duration = self.showtime.movie.duration or 120
        showtime_start = self.showtime.start_time
        showtime_end = showtime_start + timezone.timedelta(minutes=movie_duration)
        return showtime_start < timezone.now() <= showtime_end

class BookingService(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE)
    objects = models.Manager()
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)

    @property
    def total_item_price(self):
        return float(self.service.price) * int(self.quantity)

# 8. Yêu thích
class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    objects = models.Manager()
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'movie')

    def __str__(self):
        return f"{self.user.username} - {self.movie.title}"

# 9. Phân ca trực nhân viên POS
class StaffShift(models.Model):
    SHIFT_CHOICES = [
        ('MORNING', 'Ca Sáng (07:00 - 12:00)'),
        ('AFTERNOON', 'Ca Chiều (12:00 - 18:00)'),
        ('EVENING', 'Ca Tối (18:00 - 24:00)'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='shifts')
    date = models.DateField()
    shift_type = models.CharField(max_length=20, choices=SHIFT_CHOICES)
    is_overtime = models.BooleanField(default=False)
    is_night_shift = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    objects = models.Manager()

    class Meta:
        unique_together = ('user', 'date', 'shift_type')
        ordering = ['date', 'shift_type']

    def __str__(self):
        return f"{self.user.username} | {self.date} | {self.shift_type}"

# 9.5. Điểm danh nhân viên POS
class StaffAttendance(models.Model):
    STATUS_CHOICES = [
        ('ON_TIME', 'Đúng giờ'),
        ('LATE', 'Đi muộn'),
        ('EARLY_LEAVE', 'Về sớm'),
        ('COMPLETED', 'Hoàn thành ca'),
        ('EXCUSED', 'Xin phép'),
        ('ABSENT', 'Vắng mặt'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendances')
    shift = models.ForeignKey(StaffShift, on_delete=models.SET_NULL, null=True, blank=True, related_name='attendance')
    date = models.DateField()
    check_in_time = models.DateTimeField(null=True, blank=True)
    check_out_time = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ON_TIME')
    note = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    objects = models.Manager()

    class Meta:
        unique_together = ('user', 'date', 'shift')
        ordering = ['-date', '-check_in_time']

    def __str__(self):
        return f"{self.user.username} | {self.date} | {self.get_status_display()}"


# 10. Thông báo nội bộ
class Notification(models.Model):
    LEVEL_CHOICES = [
        ('normal', 'Thông thường'),
        ('important', 'Quan trọng'),
        ('urgent', 'Khẩn cấp'),
    ]
    TARGET_CHOICES = [
        ('ALL', 'Toàn bộ nhân viên'),
        ('MORNING', 'Chỉ Ca Sáng'),
        ('AFTERNOON', 'Chỉ Ca Chiều'),
        ('EVENING', 'Chỉ Ca Tối'),
    ]
    title = models.CharField(max_length=200)
    content = models.TextField()
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='normal')
    target = models.CharField(max_length=20, choices=TARGET_CHOICES, default='ALL')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_notifications')
    created_at = models.DateTimeField(auto_now_add=True)
    objects = models.Manager()

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} | {self.level} | {self.created_at}"
