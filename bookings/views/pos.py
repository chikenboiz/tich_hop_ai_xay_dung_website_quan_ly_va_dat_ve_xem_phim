from django.shortcuts import render, redirect, get_object_or_404
from ..decorators import staff_required
from django.utils import timezone
from ..models import Movie, Showtime, Room, Seat, Service, Booking, BookingService, UserProfile
from django.contrib.auth.models import User
from django.http import JsonResponse
import json
from ..utils import calculate_ticket_price, sort_services

@staff_required
def pos_home(request):
    today = timezone.now().date()
    # Get all currently showing movies
    movies = Movie.objects.filter(release_date__lte=today).order_by('-release_date')
    
    # Get selected movie ID from query params, or default to first movie
    selected_movie_id = request.GET.get('movie_id')
    if not selected_movie_id and movies.exists():
        first_movie = movies.first()
        if first_movie:
            selected_movie_id = first_movie.id
    
    selected_movie = get_object_or_404(Movie, pk=selected_movie_id) if selected_movie_id else None
    
    # Get showtimes for the selected movie grouped by date
    showtimes = Showtime.objects.filter(movie=selected_movie, start_time__date__gte=today).order_by('start_time').select_related('room')
    
    # Group showtimes by date and then by format
    grouped_showtimes = {}
    for st in showtimes:
        date_str = st.start_time.strftime('%Y-%m-%d')
        if date_str not in grouped_showtimes:
            grouped_showtimes[date_str] = {
                'date_obj': st.start_time.date(),
                'formats': {}
            }
        
        fmt = st.format_type
        if 'IMAX' in st.room.name.upper():
            fmt = 'IMAX'
        elif fmt == 'IMAX':
            fmt = '2D'
            
        if fmt not in grouped_showtimes[date_str]['formats']:
            grouped_showtimes[date_str]['formats'][fmt] = []
        
        # Calculate available seats
        total_seats = st.room.total_seats
        booked = Booking.objects.filter(showtime=st).exclude(status='CANCELLED')
        booked_count = sum(len(b.seats.split(',')) for b in booked if b.seats)
        available = total_seats - booked_count
        
        grouped_showtimes[date_str]['formats'][fmt].append({
            'id': st.id,
            'time': timezone.localtime(st.start_time).strftime('%H:%M'),
            'room': st.room.name,
            'available': available,
            'total': total_seats,
            'is_full': available <= 0,
            'almost_full': available > 0 and available <= 10
        })

    # Sắp xếp lại thứ tự hiển thị: 2D -> 3D -> IMAX
    format_order = {'2D': 0, '3D': 1, 'IMAX': 2}
    for date_str in grouped_showtimes:
        formats_dict = grouped_showtimes[date_str]['formats']
        sorted_formats = dict(sorted(formats_dict.items(), key=lambda item: format_order.get(item[0], 99)))
        grouped_showtimes[date_str]['formats'] = sorted_formats

    return render(request, 'bookings/pos/pos_home.html', {
        'movies': movies,
        'selected_movie': selected_movie,
        'grouped_showtimes': grouped_showtimes,
    })

@staff_required
def pos_select_seat(request, showtime_id):
    from django.contrib import messages
    try:
        showtime = Showtime.objects.get(pk=showtime_id)
    except Showtime.DoesNotExist:
        messages.error(request, "Suất chiếu không tồn tại.")
        return redirect('pos_home')
        
    room = showtime.room
    
    # Auto-generate seats if empty
    if not Seat.objects.filter(room=room).exists():
        seats_to_create = []
        rows = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J']
        for r_idx, r in enumerate(rows):
            for n in range(1, 11):
                stype = 'REGULAR'
                if r in ['D', 'E', 'F', 'G']: stype = 'VIP'
                if r == 'J': stype = 'COUPLE'
                seats_to_create.append(Seat(room=room, row=r, number=n, seat_type=stype))
        Seat.objects.bulk_create(seats_to_create)

    booked_bookings = Booking.objects.filter(showtime=showtime).exclude(status='CANCELLED')
    booked_ids = set()
    for b in booked_bookings:
        if b.seats:
            for s in b.seats.split(','):
                booked_ids.add(s.strip())

    all_seats = Seat.objects.filter(room=room).order_by('row', 'number')
    
    seat_grid = []
    current_row_label = None
    current_row_seats = []
    
    for seat in all_seats:
        if seat.row != current_row_label:
            if current_row_label is not None:
                seat_grid.append({'label': current_row_label, 'seats': current_row_seats})
            current_row_label = seat.row
            current_row_seats = []
        
        full_id = f"{seat.row}{seat.number}"
        # Use dynamic pricing
        price = calculate_ticket_price(showtime, seat.seat_type)
        
        current_row_seats.append({
            'unique_id': full_id, 
            'number': seat.number,
            'type': seat.seat_type,
            'price': price,
            'is_booked': full_id in booked_ids,
            'is_broken': False # Future extension
        })
    
    if current_row_label:
        seat_grid.append({'label': current_row_label, 'seats': current_row_seats})

    return render(request, 'bookings/pos/pos_seat.html', {
        'showtime': showtime,
        'seat_grid': seat_grid,
    })

@staff_required
def pos_customer_combo(request, showtime_id):
    from django.contrib import messages
    showtime = get_object_or_404(Showtime, pk=showtime_id)
    
    # Init session if not exists
    session_key = f'pos_cart_{showtime_id}'
    if session_key not in request.session:
        request.session[session_key] = {'seats': [], 'combos': {}, 'user_id': None}

    cart = request.session[session_key]

    if request.method == 'POST':
        # Received from pos_seat
        selected_seats_str = request.POST.get('selected_seats')
        if selected_seats_str:
            cart['seats'] = [s.strip() for s in selected_seats_str.split(',') if s.strip()]
            request.session.modified = True
            
    services = sort_services(Service.objects.all())
    
    # Calculate initial seat price
    seat_total = 0
    seats_info = []
    if cart.get('seats'):
        for seat_id in cart['seats']:
            row = seat_id[0]
            num = int(seat_id[1:])
            try:
                seat = Seat.objects.get(room=showtime.room, row=row, number=num)
                price = calculate_ticket_price(showtime, seat.seat_type)
                stype = seat.get_seat_type_display()
            except Seat.DoesNotExist:
                price = showtime.base_price
                stype = 'Thường'
            
            seat_total += price
            seats_info.append({'id': seat_id, 'type': stype, 'price': price})

    return render(request, 'bookings/pos/pos_combo.html', {
        'showtime': showtime,
        'services': services,
        'cart': cart,
        'seats_info': seats_info,
        'seat_total': seat_total
    })

@staff_required
def pos_payment(request, showtime_id):
    import json
    showtime = get_object_or_404(Showtime, pk=showtime_id)
    session_key = f'pos_cart_{showtime_id}'
    cart = request.session.get(session_key, {'seats': [], 'combos': {}, 'user_id': None})
    
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        combo_data_str = request.POST.get('combo_data')
        
        if user_id:
            cart['user_id'] = user_id
        if combo_data_str:
            try:
                cart['combos'] = json.loads(combo_data_str)
            except json.JSONDecodeError:
                pass
        request.session[session_key] = cart
        request.session.modified = True

    # Calculate totals
    seat_total = 0
    seats_info = []
    for seat_id in cart.get('seats', []):
        row = seat_id[0]
        num = int(seat_id[1:])
        try:
            seat = Seat.objects.get(room=showtime.room, row=row, number=num)
            price = calculate_ticket_price(showtime, seat.seat_type)
            stype = seat.get_seat_type_display()
        except Seat.DoesNotExist:
            price = showtime.base_price
            stype = 'Thường'
        seat_total += price
        seats_info.append({'id': seat_id, 'type': stype, 'price': price})

    combo_total = 0
    combos_info = []
    for cid, cdata in cart.get('combos', {}).items():
        qty = int(cdata.get('qty', 0))
        if qty > 0:
            item_total = qty * float(cdata.get('price', 0))
            combo_total += item_total
            combos_info.append({'name': cdata.get('name'), 'qty': qty, 'price': item_total})

    subtotal = seat_total + combo_total
    discount = 0
    user_info = None

    if cart.get('user_id'):
        try:
            up = UserProfile.objects.get(user__id=cart['user_id'])
            user_info = up
            if up.membership_tier == 'VIP':
                discount = 20000
        except UserProfile.DoesNotExist:
            pass

    total = subtotal - discount
    if total < 0: total = 0

    return render(request, 'bookings/pos/pos_payment.html', {
        'showtime': showtime,
        'seats_info': seats_info,
        'combos_info': combos_info,
        'seat_total': seat_total,
        'combo_total': combo_total,
        'subtotal': subtotal,
        'discount': discount,
        'total': total,
        'user_info': user_info,
    })

@staff_required
def pos_checkin(request):
    from django.utils import timezone
    # Lấy các suất chiếu trong khoảng -30p và +30p so với hiện tại để nhân viên chọn
    now = timezone.now()
    active_showtimes = Showtime.objects.filter(
        start_time__gte=now - timezone.timedelta(minutes=60),
        start_time__lte=now + timezone.timedelta(minutes=60)
    ).select_related('movie', 'room')
    
    return render(request, 'bookings/pos/pos_checkin.html', {
        'active_showtimes': active_showtimes,
    })

@staff_required
def api_verify_ticket(request):
    booking_id = request.GET.get('booking_id', '').strip()
    showtime_id = request.GET.get('showtime_id')
    
    if not booking_id or not showtime_id:
        return JsonResponse({'status': 'error', 'message': 'Thiếu thông tin'})
    
    try:
        booking = Booking.objects.select_related('user', 'showtime__movie').get(id=booking_id)
    except Booking.DoesNotExist:
        return JsonResponse({'status': 'not_found', 'message': 'Không tìm thấy Booking ID'})

    # Kiểm tra suất chiếu
    if str(booking.showtime.id) != str(showtime_id):
        return JsonResponse({
            'status': 'invalid_showtime',
            'movie': booking.showtime.movie.title,
            'time': booking.showtime.start_time.strftime('%H:%M'),
            'room': booking.showtime.room.name
        })

    # Kiểm tra trạng thái
    if booking.status == 'CANCELLED':
        return JsonResponse({'status': 'cancelled', 'message': 'Vé này đã bị hủy'})
    
    if booking.is_checked_in:
        return JsonResponse({
            'status': 'used',
            'time': booking.checked_in_at.strftime('%H:%M:%S') if booking.checked_in_at else 'N/A'
        })

    return JsonResponse({
        'status': 'valid',
        'customer': booking.user.username if booking.user else 'Khách vãng lai',
        'seats': booking.seats,
        'booking_id': booking.id
    })

@staff_required
def api_confirm_checkin(request):
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        booking_id = data.get('booking_id')
        try:
            booking = Booking.objects.get(id=booking_id)
            if not booking.is_checked_in:
                booking.is_checked_in = True
                booking.checked_in_at = timezone.now()
                booking.save()
                return JsonResponse({'status': 'success'})
            return JsonResponse({'status': 'error', 'message': 'Vé đã được check-in trước đó'})
        except Booking.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Không tìm thấy vé'})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@staff_required
def pos_management(request):
    from django.utils import timezone
    from django.db.models import Sum
    
    # 1. Lấy lịch sử giao dịch trong ngày
    today = timezone.now().date()
    bookings_qs = Booking.objects.filter(
        created_at__date=today
    ).select_related('user', 'showtime__movie').order_by('-created_at')
    
    # 2. Logic tính toán doanh thu theo ca (Sáng/Trưa/Tối)
    now = timezone.now()
    current_hour = now.hour
    shift_name = "Tối"
    if 7 <= current_hour < 12: shift_name = "Sáng"
    elif 12 <= current_hour < 18: shift_name = "Trưa"
    
    # Thống kê doanh thu ca hiện tại (giả định ca tối bắt đầu từ 18h)
    shift_start_hour = 18 if shift_name == "Tối" else 12 if shift_name == "Trưa" else 7
    shift_start = now.replace(hour=shift_start_hour, minute=0, second=0, microsecond=0)
    
    shift_bookings = Booking.objects.filter(created_at__gte=shift_start, status='CONFIRMED')
    total_tickets = shift_bookings.count()
    total_revenue = shift_bookings.aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    # Phân loại theo phương thức thanh toán (giả định các bản ghi CONFIRMED thanh toán số)
    digital_revenue = total_revenue
    cash_revenue = 0 # POS hiện tại chưa phân loại Cash/Digital trong DB nên để 0 hoặc giả lập

    return render(request, 'bookings/pos/pos_management.html', {
        'bookings': bookings_qs,
        'shift_name': shift_name,
        'total_tickets': total_tickets,
        'total_revenue': total_revenue,
        'cash_revenue': cash_revenue,
        'digital_revenue': digital_revenue,
        'today': today,
    })
def api_find_user(request):
    from django.db.models import Q
    query = request.GET.get('phone', '').strip()
    if not query:
        return JsonResponse({'status': 'error', 'message': 'Missing query'})
    
    up = UserProfile.objects.filter(
        Q(phone_number=query) | 
        Q(user__username=query) | 
        Q(user__email=query)
    ).select_related('user').first()
    
    if up:
        return JsonResponse({
            'status': 'success',
            'user': {
                'id': up.user.id,
                'name': f"{up.user.first_name} {up.user.last_name}".strip() or up.user.username,
                'phone': up.phone_number,
                'points': up.points,
                'tier': up.membership_tier
            }
        })
    return JsonResponse({'status': 'not_found'})

