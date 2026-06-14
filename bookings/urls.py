from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.views.decorators.csrf import csrf_exempt
from .views import public as views

urlpatterns = [
    path('pos/', include('bookings.pos_urls')),
    path('', views.home, name='home'), # Trang chủ
    path('movie/<int:movie_id>/', views.movie_detail, name='movie_detail'),
    path('movie/<int:movie_id>/favorite/', views.toggle_favorite, name='toggle_favorite'),
    path('select-seat/<int:showtime_id>/', views.select_seat, name='select_seat'),
    path('create-booking/<int:showtime_id>/', views.create_booking, name='create_booking'),
    path('booking/<int:booking_id>/services/', views.select_services, name='select_services'),
    path('booking/<int:booking_id>/payment/', views.booking_payment, name='booking_payment'),
    path('booking-success/<int:booking_id>/', views.booking_success, name='booking_success'),
    path('verify-ticket/<str:booking_code>/', views.verify_ticket, name='verify_ticket'),
    path('showtimes/', views.showtimes_view, name='showtimes'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('profile/', views.profile_view, name='profile'),
    path('contact/', views.contact_view, name='contact'),
    path('quick-booking/<int:movie_id>/', views.quick_booking, name='quick_booking'),
    path('api/movie/<int:movie_id>/showtimes/', views.get_movie_showtimes, name='get_movie_showtimes'),
    path('api/showtimes-by-date/', views.api_get_showtimes_by_date, name='api_get_showtimes_by_date'),
    
    # MoMo Integration
    path('booking/momo/init/<int:booking_id>/', views.init_momo_payment, name='momo_init'),
    path('booking/momo/simulation/', views.momo_simulation, name='momo_simulation'),
    path('booking/momo/ipn/', views.momo_ipn, name='momo_ipn'),
    path('booking/momo/return/', views.momo_return, name='momo_return'),
    path('booking/momo/status/<int:booking_id>/', views.check_payment_status, name='momo_status'),
    
    # VNPAY Integration
    path('booking/vnpay/init/<int:booking_id>/', views.init_vnpay_payment, name='vnpay_init'),
    path('booking/vnpay/ipn/', views.vnpay_ipn, name='vnpay_ipn'),
    path('booking/vnpay/return/', views.vnpay_return, name='vnpay_return'),
    
    # Auth URLs
    path('register/', views.register_view, name='register'),
    path('login/', views.RoleRedirectLoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),
]