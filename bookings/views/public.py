import json
from django.core.cache import cache
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout
from django.db import transaction
from django.db.models import Q as DjangoQ
from django.db.models.query_utils import Q # Use direct import for better IDE resolution
from django.utils import timezone
from django.urls import reverse
from ..models import Movie, Room, Showtime, Booking, Review, Seat, Service, BookingService, Favorite, Promotion, UserProfile, Genre
from ..forms import RegisterForm
from ..utils import create_momo_payment, verify_momo_signature, generate_qr, calculate_ticket_price, sort_services, send_ticket_email
from django.views.decorators.csrf import csrf_exempt
import threading
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.core.mail import EmailMessage
from email.mime.image import MIMEImage
from django.contrib import messages
from django.conf import settings

from django.contrib.auth.views import LoginView

class RoleRedirectLoginView(LoginView):
    template_name = 'registration/login.html'
    
    def get_success_url(self):
        user = self.request.user
        if hasattr(user, 'profile'):
            role = user.profile.role
            if role == 'manager':
                return '/manager/'
            elif role == 'staff':
                return '/pos/'
        if getattr(user, 'is_superuser', False):
            return '/admin/'
        return super().get_success_url()

def register_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})


# 1. Trang chủ: Danh sách phim
def home(request):
    query = request.GET.get('q', '')
    now = timezone.now().date()
    
    movie_type = request.GET.get('type', '')
    
    # --- Feature: Smart Search & Filter (Xem thêm) ---
    if query or movie_type:
        search_results = None
        filter_title = ""
        is_filter = False
        
        if query:
            search_results = Movie.objects.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(director__icontains=query) |
                Q(cast__icontains=query)
            ).distinct()
        elif movie_type == 'now_showing':
            search_results = Movie.objects.filter(release_date__lte=now).exclude(poster__in=['', None]).order_by('-release_date')
            filter_title = "Phim Đang Chiếu"
            is_filter = True
        elif movie_type == 'coming_soon':
            search_results = Movie.objects.filter(release_date__gt=now).order_by('release_date')
            filter_title = "Phim Sắp Chiếu"
            is_filter = True
        elif movie_type == 'recommended' and request.user.is_authenticated:
            # Re-use the cold-start fallback for 'all recommended' (not personalized caching since it's a full page)
            search_results = Movie.objects.exclude(poster__in=['', None]).order_by('-vote_average', '-release_date')[:20]
            filter_title = "Phim Gợi Ý Cho Bạn"
            is_filter = True
        elif movie_type.startswith('genre_'):
            try:
                genre_id = int(movie_type.split('_')[1])
                genre = Genre.objects.get(id=genre_id)
                search_results = Movie.objects.filter(genres=genre).exclude(poster__in=['', None]).order_by('-vote_average')
                filter_title = f"Thể loại: {genre.name}"
                is_filter = True
            except (ValueError, Genre.DoesNotExist):
                pass
                
        if search_results is not None:
            # We want to display search results grid, we use a CSS grid for multiple items
            return render(request, 'bookings/pages/home.html', {
                'search_results': search_results, 
                'query': query,
                'filter_title': filter_title,
                'is_filter': is_filter
            })
    
    # Standard Home Dashboard
    
    # Cache Top 10 Hot
    hot_movies = cache.get('hot_movies_v2')
    if not hot_movies:
        hot_movies = list(Movie.objects.exclude(poster__in=['', None]).order_by('-vote_average')[:10])
        cache.set('hot_movies_v2', hot_movies, 60 * 15)
    
    # Cache Now Showing
    now_showing = cache.get('now_showing_v2')
    if not now_showing:
        now_showing = list(Movie.objects.exclude(poster__in=['', None]).filter(release_date__lte=now).order_by('-release_date').prefetch_related('genres')[:6])
        cache.set('now_showing_v2', now_showing, 60 * 15)
    
    # Hero Movie Logic: Pick one with backdrop from now_showing, or fallback
    hero_movie = next((m for m in now_showing if m.backdrop), None)
    if not hero_movie and now_showing:
        hero_movie = now_showing[0]

    # Cache Coming Soon
    coming_soon = cache.get('coming_soon')
    if not coming_soon:
        coming_soon = list(Movie.objects.filter(release_date__gt=now).order_by('release_date').prefetch_related('genres')[:6])
        cache.set('coming_soon', coming_soon, 60 * 15)
    
    # Latest Reviews
    latest_reviews = Review.objects.select_related('movie', 'user').order_by('-created_at')[:6]

    # --- AI Feature 2: Personalized Recommendations ---
    if request.user.is_authenticated:
        user_cache_key = f"user_rec_{request.user.id}"
        recommendations = cache.get(user_cache_key)
        if recommendations is None:
            # 1. Get IDs of movies user has already interacted with
            user_history = Booking.objects.filter(user=request.user).values_list('showtime__movie', flat=True)
            user_favorites = Favorite.objects.filter(user=request.user).values_list('movie', flat=True)
            seen_movie_ids = set(list(user_history) + list(user_favorites))
            
            # 2. Analyze favorite genres
            interacted_movies = Movie.objects.filter(id__in=seen_movie_ids).prefetch_related('genres')
            fav_genres = {}
            for m in interacted_movies:
                for g in m.genres.all():
                    fav_genres[g.id] = fav_genres.get(g.id, 0) + 1
            
            # 3. Get top 2 genres
            top_genres = sorted(fav_genres.items(), key=lambda x: x[1], reverse=True)[:2]
            top_genre_ids = [g[0] for g in top_genres]
            
            if top_genre_ids:
                # Recommend movies in top genres, excluding seen movies, ordered by rating
                recs_qs = Movie.objects.filter(
                    genres__id__in=top_genre_ids
                ).exclude(id__in=seen_movie_ids).distinct().order_by('-vote_average', '-release_date')[:5]
                recommendations = list(recs_qs)
                
                # If not enough, fill with other highly rated movies
                if len(recommendations) < 5:
                    extra = list(Movie.objects.exclude(
                        Q(id__in=seen_movie_ids) | Q(id__in=[r.id for r in recommendations])
                    ).order_by('-vote_average')[:5 - len(recommendations)])
                    recommendations = recommendations + extra
            else:
                # Cold start: Recommend top rated movies user hasn't seen
                recommendations = list(Movie.objects.exclude(id__in=seen_movie_ids).order_by('-vote_average', '-release_date')[:5])
            
            cache.set(user_cache_key, recommendations, 60 * 15)
    else:
        # Not logged in: Show general hot movies
        recommendations = hot_movies[:5]

    # Explore by Genre (New Section)
    genre_recommendations = cache.get('genre_recommendations_v2')
    if genre_recommendations is None:
        genre_recommendations = []
        selected_genres = Genre.objects.filter(name__in=['Hành động', 'Kinh dị', 'Tình cảm', 'Hài', 'Viễn tưởng'])
        for g in selected_genres:
            g_movies = list(Movie.objects.filter(genres=g).exclude(poster__in=['', None]).order_by('-vote_average')[:5])
            if g_movies:
                genre_recommendations.append({
                    'genre': g,
                    'movies': g_movies
                })
        cache.set('genre_recommendations_v2', genre_recommendations, 60 * 30)

    context = {
        'hot_movies': hot_movies,
        'now_showing': now_showing,
        'coming_soon': coming_soon,
        'reviews': latest_reviews,
        'recommendations': recommendations,
        'genre_recommendations': genre_recommendations,
        'hero_movie': hero_movie,
    }
    return render(request, 'bookings/pages/home.html', context)

# 2. Chi tiết phim: Hiện các suất chiếu
def movie_detail(request, movie_id):
    movie = get_object_or_404(Movie, pk=movie_id)
    # Get all upcoming showtimes (today and later) for the quick-book modal
    showtimes = Showtime.objects.filter(
        movie=movie, 
        start_time__gte=timezone.now()
    ).order_by('start_time')
    
    # Filter for today only for the static section display
    today = timezone.localdate()
    today_showtimes = [st for st in showtimes if st.start_time.date() == today]
    
    # Process reviews
    reviews = Review.objects.filter(movie=movie).select_related('user').order_by('-created_at')
    user_review = None
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()

    # Check Favorite
    is_favorited = False
    if request.user.is_authenticated:
        is_favorited = Favorite.objects.filter(user=request.user, movie=movie).exists()

    if request.method == "POST" and request.user.is_authenticated:
        rating = request.POST.get('rating')
        comment = request.POST.get('comment')
        if rating and comment:
            Review.objects.update_or_create(
                user=request.user,
                movie=movie,
                defaults={'rating': rating, 'comment': comment}
            )
            return redirect('movie_detail', movie_id=movie.id)

    return render(request, 'bookings/movie/movie_detail.html', {
        'movie': movie,
        'showtimes': showtimes,
        'today_showtimes': today_showtimes,
        'reviews': reviews,
        'user_review': user_review,
        'is_favorited': is_favorited,
    })

@login_required
def toggle_favorite(request, movie_id):
    if request.method == "POST":
        movie = get_object_or_404(Movie, pk=movie_id)
        favorite, created = Favorite.objects.get_or_create(user=request.user, movie=movie)
        if not created:
            favorite.delete()
            return JsonResponse({'status': 'removed'})
        return JsonResponse({'status': 'added'})
    return JsonResponse({'status': 'error'}, status=400)

# 3. Sơ đồ ghế: Xử lý hiển thị lưới ghế nâng cao
def select_seat(request, showtime_id):
    from django.contrib import messages
    try:
        showtime = Showtime.objects.get(pk=showtime_id)
    except Showtime.DoesNotExist:
        messages.error(request, "Suất chiếu không tồn tại hoặc đã bị hủy.")
        return redirect('home')
    room = showtime.room
    
    # --- Auto-generate seats for demo if room is empty ---
    if not Seat.objects.filter(room=room).exists():
        seats_to_create = []
        rows = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J'] # 10 rows
        for r_idx, r in enumerate(rows):
            for n in range(1, 11): # 10 cols
                stype = 'REGULAR'
                if r in ['D', 'E', 'F', 'G']: stype = 'VIP' # D-G are VIP
                if r == 'J': stype = 'COUPLE' # Row J is Couple
                seats_to_create.append(Seat(room=room, row=r, number=n, seat_type=stype))
        Seat.objects.bulk_create(seats_to_create)
    # -----------------------------------------------------

    booked_bookings = Booking.objects.filter(showtime=showtime).exclude(status='CANCELLED')
    
    # Get booked seat IDs (e.g., "A1", "B2")
    booked_ids = set()
    for b in booked_bookings:
        seats_list = b.seats.split(',')
        for s in seats_list:
            booked_ids.add(s.strip())

    # Get all seats for this room, ordered
    all_seats = Seat.objects.filter(room=room).order_by('row', 'number')
    
    # Group by Row
    seat_grid = []
    current_row_label = None
    current_row_seats = []
    
    for seat in all_seats:
        if seat.row != current_row_label:
            if current_row_label is not None:
                seat_grid.append({'label': current_row_label, 'seats': current_row_seats})
            current_row_label = seat.row
            current_row_seats = []
        
        # Determine strict ID (Row+Number)
        full_id = f"{seat.row}{seat.number}"
        
        # Calculate price for this specific seat using dynamic pricing
        price = calculate_ticket_price(showtime, seat.seat_type)
        
        current_row_seats.append({
            'unique_id': full_id, 
            'number': seat.number,
            'type': seat.seat_type,
            'price': price,
            'is_booked': full_id in booked_ids
        })
    
    # Append last row
    if current_row_label:
        seat_grid.append({'label': current_row_label, 'seats': current_row_seats})

    return render(request, 'bookings/booking/select_seat.html', {
        'showtime': showtime,
        'seat_grid': seat_grid,
    })

# 4. API Đặt vé: Bắt đầu giao dịch (Trạng thái PENDING) -> Chuyển sang chọn dịch vụ
@login_required
def create_booking(request, showtime_id):
    if not request.user.is_authenticated:
        return JsonResponse({"status": "error", "message": "Vui lòng đăng nhập để tiếp tục."}, status=401)
    
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            selected_seats = data.get('seats', [])
            showtime = get_object_or_404(Showtime, pk=showtime_id)

            # Use transaction.atomic() with explicit context manager check or cast if needed, 
            # but usually importing from django.db.transaction directly helps.
            with transaction.atomic():
                # Chống đặt trùng: Kiểm tra ghế đã chọn có ai vừa mua không
                all_booked = Booking.objects.filter(showtime=showtime).exclude(status='CANCELLED')
                current_booked = []
                for b in all_booked:
                    current_booked.extend(b.seats.split(','))
                
                for s in selected_seats:
                    if s in current_booked:
                        return JsonResponse({"status": "error", "message": f"Ghế {s} đã bị đặt mất rồi!"})

                # Công thức tính giá vé ghế
                seat_price = 0
                
                # Use dynamic pricing
                for s_id in selected_seats:
                    row = s_id[0]
                    num = int(s_id[1:])
                    try:
                        seat = Seat.objects.get(room=showtime.room, row=row, number=num)
                        price = calculate_ticket_price(showtime, seat.seat_type)
                    except Seat.DoesNotExist:
                        # Fallback to base price if seat not found (should not happen)
                        price = showtime.base_price
                    seat_price += price

                booking = Booking.objects.create(
                    user=request.user,
                    showtime=showtime,
                    seats=",".join(selected_seats),
                    total_price=seat_price,
                    status='PENDING' 
                )
            
            # Trả về URL bước tiếp theo
            return JsonResponse({
                "status": "success", 
                "booking_id": booking.id,
                "next_url": reverse('select_services', kwargs={'booking_id': booking.id})
            })
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)})
    return JsonResponse({"status": "error", "message": "Yêu cầu không hợp lệ"})

# 5. Chọn dịch vụ (Bắp/Nước)
@login_required
def select_services(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, user=request.user)
    
    if request.method == "POST":
        services_data = json.loads(request.body).get('services', {}) # {'service_id': qty}
        
        # Clear old services if any (simple reset)
        BookingService.objects.filter(booking=booking).delete()
        
        # Add new content
        for svc_id, qty in services_data.items():
            qty = int(qty)
            if qty > 0:
                service = get_object_or_404(Service, pk=svc_id)
                BookingService.objects.create(booking=booking, service=service, quantity=qty)
        
        return JsonResponse({"status": "success", "next_url": reverse('booking_payment', kwargs={'booking_id': booking.id})})

    # GET
    services = sort_services(Service.objects.all())
    return render(request, 'bookings/booking/select_services.html', {'booking': booking, 'services': services})

# 6. Thanh toán & Xác nhận
@login_required
def booking_payment(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, user=request.user)
    
    # Calculate Totals for Display
    seat_list = booking.seats.split(',')
    seat_price = 0
    for s_id in seat_list:
        row = s_id[0]
        num = int(s_id[1:])
        try:
            seat = Seat.objects.get(room=booking.showtime.room, row=row, number=num)
            price = calculate_ticket_price(booking.showtime, seat.seat_type)
        except Seat.DoesNotExist:
            price = booking.showtime.base_price
        seat_price += price
        
    svc_items = BookingService.objects.filter(booking=booking)
    svc_price = sum(item.service.price * item.quantity for item in svc_items)
    
    final_total = seat_price + svc_price

    if request.method == "POST":
        # Handle form info
        name = request.POST.get('name')
        phone = request.POST.get('phone')
        email = request.POST.get('email')
        pay_method = request.POST.get('payment_method')
        promo_code = request.POST.get('promo_code')
        
        discount = 0
        if promo_code:
            try:
                promo = Promotion.objects.get(code=promo_code, valid_from__lte=timezone.now(), valid_to__gte=timezone.now())
                discount = final_total * (promo.discount_percentage / 100)
                booking.promotion = promo
            except Promotion.DoesNotExist:
                pass
                
        final_total -= discount
        
        booking.customer_name = name
        booking.customer_phone = phone
        booking.customer_email = email
        booking.total_price = final_total
        
        # Save info first
        booking.save()

        if pay_method == 'momo':
            # AJAX will handle this, but for standard POST:
            return redirect('booking_payment', booking_id=booking.id)
        else:
            # Cash payment (At counter)
            booking.status = 'CONFIRMED'
            if not booking.booking_code:
                from ..utils import generate_booking_code
                booking.booking_code = generate_booking_code()
            booking.save()
            generate_qr(booking)
            send_ticket_email(booking)
            return redirect('booking_success', booking_id=booking.id)

    return render(request, 'bookings/booking/booking_payment.html', {
        'booking': booking,
        'seat_price': seat_price,
        'svc_items': svc_items,
        'final_total': final_total
    })

@login_required
def init_momo_payment(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, user=request.user)
    
    # Recalculate total including services (combo)
    seat_price = 0
    for s_id in booking.seats.split(','):
        row = s_id[0]
        num = int(s_id[1:])
        try:
            seat = Seat.objects.get(room=booking.showtime.room, row=row, number=num)
            price = calculate_ticket_price(booking.showtime, seat.seat_type)
        except Seat.DoesNotExist:
            price = booking.showtime.base_price
        seat_price += price
    
    svc_price = sum(item.service.price * item.quantity for item in BookingService.objects.filter(booking=booking))
    final_total = seat_price + svc_price
    
    if booking.total_price != final_total:
        booking.total_price = final_total
        booking.save()
    
    res = create_momo_payment(booking, request)
    return JsonResponse(res)

@csrf_exempt
def momo_ipn(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        if verify_momo_signature(data):
            result_code = data.get('resultCode')
            order_id = data.get('orderId')
            trans_id = data.get('transId')
            
            if result_code == 0:
                booking_id = order_id.split('_')[0]
                try:
                    booking = Booking.objects.get(pk=booking_id)
                    if booking.status == 'PENDING':
                        booking.status = 'CONFIRMED'
                        booking.momo_trans_id = trans_id
                        booking.save()
                        generate_qr(booking)
                        send_ticket_email(booking)
                except Booking.DoesNotExist:
                    pass
            return JsonResponse({"status": 200})
    return JsonResponse({"status": 400}, status=400)

def momo_return(request):
    result_code = int(request.GET.get('resultCode', -1))
    order_id = request.GET.get('orderId', '')
    booking_id = order_id.split('_')[0] if order_id else None
    
    if result_code == 0:
        return redirect('booking_success', booking_id=booking_id)
    else:
        messages.error(request, f"Thanh toán thất bại: {request.GET.get('message')}")
        return redirect('booking_payment', booking_id=booking_id)

def check_payment_status(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    return JsonResponse({
        "status": booking.status,
        "is_confirmed": booking.status == 'CONFIRMED'
    })


def momo_simulation(request):
    amount = request.GET.get('amount')
    booking_id = request.GET.get('bookingId')
    order_info = request.GET.get('orderInfo')
    qr_data = f"momo://payment?id={booking_id}&amt={amount}"
    
    return render(request, 'bookings/booking/momo_simulation.html', {
        'amount': amount,
        'booking_id': booking_id,
        'order_info': order_info,
        'qr_data': qr_data
    })

@login_required
def booking_success(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    
    # Luôn xác nhận booking và gửi email dù IPN đã chạy trước hay chưa
    just_confirmed = False
    if booking.status == 'PENDING':
        booking.status = 'CONFIRMED'
        just_confirmed = True
        
    # Generate booking code if not exists
    if not booking.booking_code:
        import random, string
        code = 'CP' + ''.join(random.choices(string.digits, k=6))
        while Booking.objects.filter(booking_code=code).exists():
            code = 'CP' + ''.join(random.choices(string.digits, k=6))
        booking.booking_code = code
        booking.save()
    elif just_confirmed:
        booking.save()

    # Tạo QR nếu chưa có
    if not booking.qr_code:
        generate_qr(booking)

    # Gửi email nếu chưa gửi (kiểm tra qua session flag để tránh gửi lại khi F5)
    session_key = f'email_sent_booking_{booking_id}'
    if not request.session.get(session_key):
        send_ticket_email(booking)
        request.session[session_key] = True
        
    return render(request, 'bookings/booking/booking_success.html', {'booking': booking})

@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-created_at').prefetch_related('bookingservice_set__service')
    # Generate missing QR codes if any
    for b in bookings:
        if not b.qr_code:
            generate_qr(b)
    return render(request, 'bookings/pages/my_bookings.html', {'bookings': bookings})

@login_required
def profile_view(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == "POST":
        phone = request.POST.get('phone')
        if phone:
            profile.phone_number = phone
            profile.save()
            from django.contrib import messages
            messages.success(request, "Cập nhật thông tin thành công!")
            return redirect('profile')

    bookings_count = Booking.objects.filter(user=request.user, status='CONFIRMED').count()
    
    # Logic for "Loyal Customer": >= 3 bookings or >= 50 points
    is_loyal = bookings_count >= 3 or profile.points >= 50
    
    # Fetch favorite movies
    favorites = Favorite.objects.filter(user=request.user).select_related('movie').order_by('-created_at')
    favorite_movies = [fav.movie for fav in favorites]
    
    context = {
        'profile': profile,
        'bookings_count': bookings_count,
        'is_loyal': is_loyal,
        'favorite_movies': favorite_movies,
    }
    return render(request, 'bookings/pages/profile.html', context)

def showtimes_view(request):
    today = timezone.now().date()
    cache_key = f"showtimes_{today}"
    showtimes = cache.get(cache_key)
    
    if not showtimes:
        showtimes = list(Showtime.objects.filter(start_time__date__gte=today, movie__release_date__lte=today).order_by('start_time').select_related('movie', 'room').prefetch_related('movie__genres'))
        cache.set(cache_key, showtimes, 60 * 15)
    
    movies_with_showtimes = {}
    for st in showtimes:
        if st.movie not in movies_with_showtimes:
            movies_with_showtimes[st.movie] = []
        movies_with_showtimes[st.movie].append(st)
        
    return render(request, 'bookings/pages/showtimes.html', {'movies_with_showtimes': movies_with_showtimes})

def theaters_view(request):
    rooms = Room.objects.all()
    return render(request, 'bookings/pages/theaters.html', {'rooms': rooms})

def contact_view(request):
    return render(request, 'bookings/pages/contact.html')

def quick_booking(request, movie_id):
    movie = get_object_or_404(Movie, pk=movie_id)
    showtime = Showtime.objects.filter(movie=movie, start_time__gte=timezone.now()).order_by('start_time').first()
    
    if showtime:
        return redirect('select_seat', showtime_id=showtime.id)
    else:
        return redirect('movie_detail', movie_id=movie.id)

def get_movie_showtimes(request, movie_id):
    movie = get_object_or_404(Movie, pk=movie_id)
    showtimes = Showtime.objects.filter(movie=movie, start_time__date__gte=timezone.now().date()).order_by('start_time')
    return render(request, 'bookings/partials/_quick_book_modal_content.html', {
        'movie': movie,
        'showtimes': showtimes
    })

def api_get_showtimes_by_date(request):
    """
    API trả về lịch chiếu theo ngày (dùng cho tab lịch chiếu)
    """
    date_str = request.GET.get('date')
    if not date_str:
        return JsonResponse({"error": "Thiếu ngày", "data": []}, status=400)
    
    try:
        target_date = timezone.datetime.strptime(date_str, '%Y-%m-%d').date()
        showtimes = Showtime.objects.filter(
            start_time__date=target_date
        ).select_related('movie', 'room').order_by('start_time')
        
        data = []
        for st in showtimes:
            data.append({
                'id': st.id,
                'movie_title': st.movie.title,
                'movie_id': st.movie.id,
                'movie_poster': st.movie.poster.url if st.movie.poster else None,
                'movie_duration': st.movie.duration,
                'genres': [g.name for g in st.movie.genres.all()],
                'start_time': timezone.localtime(st.start_time).strftime('%H:%M'),
                'room_name': st.room.name,
                'format_type': st.format_type,
                'available_seats': st.room.total_seats - Booking.objects.filter(showtime=st).exclude(status='CANCELLED').count(), # Simplified
                'total_seats': st.room.total_seats,
            })
        
        return JsonResponse({"status": "success", "data": data})
    except Exception as e:
        return JsonResponse({"error": str(e), "data": []}, status=500)


def verify_ticket(request, booking_code):
    """Trang xác minh vé công khai - hiển thị khi quét QR code"""
    try:
        booking = Booking.objects.select_related(
            'showtime__movie', 'showtime__room', 'user'
        ).get(booking_code=booking_code)
        is_valid = booking.status == 'CONFIRMED'
    except Booking.DoesNotExist:
        booking = None
        is_valid = False

    return render(request, 'bookings/booking/verify_ticket.html', {
        'booking': booking,
        'is_valid': is_valid,
        'booking_code': booking_code,
    })
