from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import Movie, Room, Seat, Showtime, Booking, Service, Promotion, Review, BookingService, Favorite, UserProfile, Genre, StaffShift, Notification, StaffAttendance

from django.contrib import messages

class ActionButtonsMixin:
    actions = ['delete_all_records']

    @admin.action(description='Xóa TẤT CẢ bản ghi (Nguy hiểm)')
    def delete_all_records(self, request, queryset):
        model = queryset.model
        count, _ = model.objects.all().delete()
        self.message_user(request, f"Đã xóa toàn bộ {count} bản ghi.", messages.WARNING)

    @admin.display(description='Thao tác')
    def admin_actions(self, obj):
        try:
            view_url = reverse(f'admin:{obj._meta.app_label}_{obj._meta.model_name}_change', args=[obj.pk])
            # By default Django doesn't have a separate view URL unless we use a custom view or frontend model url.
            # But we can link 'Xem chi tiết' and 'Sửa' to the change_url.
            delete_url = reverse(f'admin:{obj._meta.app_label}_{obj._meta.model_name}_delete', args=[obj.pk])
            
            return format_html(
                '<a class="btn btn-sm btn-success" href="{}" title="Xem" style="margin-right:4px;"><i class="fas fa-eye"></i> Xem chi tiết</a>'
                '<a class="btn btn-sm btn-info" href="{}" title="Sửa" style="margin-right:4px;"><i class="fas fa-edit"></i> Sửa</a>'
                '<a class="btn btn-sm btn-danger" href="{}" title="Xóa"><i class="fas fa-trash"></i> Xóa</a>',
                view_url, view_url, delete_url
            )
        except Exception:
            return ""

@admin.register(Movie)
class MovieAdmin(ActionButtonsMixin, admin.ModelAdmin):
    list_display = ('title', 'age_limit', 'release_date', 'vote_average', 'admin_actions')
    search_fields = ('title', 'director', 'cast')
    list_filter = ('age_limit', 'release_date')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('vote_average',)
    list_per_page = 20

@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

class SeatInline(admin.TabularInline):
    model = Seat
    extra = 0

@admin.register(Room)
class RoomAdmin(ActionButtonsMixin, admin.ModelAdmin):
    list_display = ('name', 'total_seats', 'admin_actions')
    search_fields = ('name',)
    inlines = [SeatInline]

@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ('room', 'row', 'number', 'seat_type')
    list_filter = ('room', 'seat_type')
    search_fields = ('room__name', 'row')
    autocomplete_fields = ['room']

@admin.register(Showtime)
class ShowtimeAdmin(ActionButtonsMixin, admin.ModelAdmin):
    list_display = ('movie', 'room', 'start_time', 'format_type', 'base_price', 'admin_actions')
    list_filter = ('room', 'format_type', 'subtitle_type')
    search_fields = ('movie__title', 'room__name')
    autocomplete_fields = ['movie', 'room']
    date_hierarchy = 'start_time'

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'price')
    search_fields = ('name',)

@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_percentage', 'valid_from', 'valid_to')
    search_fields = ('code',)
    list_filter = ('valid_from', 'valid_to')

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('user', 'movie', 'rating', 'created_at', 'has_reply')
    list_filter = ('rating', 'movie', 'replied_at')
    search_fields = ('user__username', 'movie__title', 'comment', 'admin_reply')
    autocomplete_fields = ['user', 'movie']
    
    fieldsets = (
        ('Thông tin đánh giá', {
            'fields': ('user', 'movie', 'rating', 'comment', 'created_at')
        }),
        ('Phản hồi của Admin', {
            'fields': ('admin_reply', 'replied_at')
        }),
    )
    readonly_fields = ('created_at', 'replied_at')

    @admin.display(boolean=True, description='Đã phản hồi')
    def has_reply(self, obj):
        return bool(obj.admin_reply)

@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('user', 'movie', 'created_at')
    search_fields = ('user__username', 'movie__title')

class BookingServiceInline(admin.TabularInline):
    model = BookingService
    extra = 0
    autocomplete_fields = ['service']

@admin.register(Booking)
class BookingAdmin(ActionButtonsMixin, admin.ModelAdmin):
    list_display = ('id', 'user', 'movie_title', 'total_price', 'status', 'created_at', 'admin_actions')
    list_filter = ('status', 'created_at')
    search_fields = ('user__username', 'customer_name', 'customer_phone', 'id')
    inlines = [BookingServiceInline]
    list_editable = ('status',)
    autocomplete_fields = ['user', 'showtime', 'promotion']
    readonly_fields = ('total_price', 'created_at')
    date_hierarchy = 'created_at'

    @admin.display(description='Movie')
    def movie_title(self, obj):
        return obj.showtime.movie.title

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'cinema_location', 'points', 'membership_tier')
    list_filter = ('role', 'membership_tier', 'cinema_location')
    search_fields = ('user__username', 'user__email', 'cinema_location')
    autocomplete_fields = ['user']
    list_editable = ('role', 'cinema_location')
    
    actions = ['make_manager', 'make_staff', 'make_customer']
    
    @admin.action(description='Đặt quyền: Quản lý (Manager)')
    def make_manager(self, request, queryset):
        queryset.update(role='manager')
        self.message_user(request, "Đã cập nhật quyền Manager cho các user đã chọn.", messages.SUCCESS)

    @admin.action(description='Đặt quyền: Nhân viên (Staff)')
    def make_staff(self, request, queryset):
        queryset.update(role='staff')
        self.message_user(request, "Đã cập nhật quyền Staff cho các user đã chọn.", messages.SUCCESS)
        
    @admin.action(description='Đặt quyền: Khách hàng (Customer)')
    def make_customer(self, request, queryset):
        queryset.update(role='customer')
        self.message_user(request, "Đã cập nhật quyền Customer cho các user đã chọn.", messages.SUCCESS)

@admin.register(StaffShift)
class StaffShiftAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'shift_type', 'is_overtime', 'is_night_shift')
    list_filter = ('shift_type', 'date')
    search_fields = ('user__username', 'user__first_name', 'user__last_name')

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'level', 'target', 'sender', 'created_at')
    list_filter = ('level', 'target', 'created_at')
    search_fields = ('title', 'content', 'sender__username')

@admin.register(StaffAttendance)
class StaffAttendanceAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'shift', 'check_in_time', 'check_out_time', 'status')
    list_filter = ('status', 'date')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'note')
    date_hierarchy = 'date'

