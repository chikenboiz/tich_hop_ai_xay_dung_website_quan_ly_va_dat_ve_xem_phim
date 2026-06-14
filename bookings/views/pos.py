from django.shortcuts import render, redirect, get_object_or_404
from ..decorators import staff_required
from django.utils import timezone
from ..models import Movie, Showtime, Room, Seat, Service, Booking, BookingService, UserProfile, StaffShift, StaffAttendance
from django.contrib.auth.models import User
from django.http import JsonResponse
import json
from ..utils import calculate_ticket_price, sort_services

@staff_required
def pos_home(request):
    today = timezone.localtime().date()
    # Get all movies that have upcoming showtimes
    movies = Movie.objects.filter(showtime__start_time__date__gte=today).distinct().order_by('-release_date')
    
    # Get selected movie ID from query params
    selected_movie_id = request.GET.get('movie_id')
    selected_movie = None
    if selected_movie_id:
        try:
            selected_movie = Movie.objects.get(pk=selected_movie_id)
        except Movie.DoesNotExist:
            pass
            
    # Get showtimes starting from today
    showtimes_query = Showtime.objects.filter(start_time__date__gte=today).select_related('movie', 'room').order_by('start_time')
    if selected_movie:
        showtimes_query = showtimes_query.filter(movie=selected_movie)
        
    # Group showtimes by date, then by movie, then by format
    grouped_showtimes = {}
    from datetime import timedelta
    for i in range(7):
        d = today + timedelta(days=i)
        date_str = d.strftime('%Y-%m-%d')
        grouped_showtimes[date_str] = {
            'date_obj': d,
            'movies': {}  # Key: Movie object, Value: {format_type: [slots]}
        }
        
    for st in showtimes_query:
        local_st_time = timezone.localtime(st.start_time)
        date_str = local_st_time.strftime('%Y-%m-%d')
        if date_str not in grouped_showtimes:
            grouped_showtimes[date_str] = {
                'date_obj': local_st_time.date(),
                'movies': {}
            }
            
        m = st.movie
        if m not in grouped_showtimes[date_str]['movies']:
            grouped_showtimes[date_str]['movies'][m] = {}
            
        fmt = st.format_type
        if 'IMAX' in st.room.name.upper():
            fmt = 'IMAX'
        elif fmt == 'IMAX':
            fmt = '2D'
            
        if fmt not in grouped_showtimes[date_str]['movies'][m]:
            grouped_showtimes[date_str]['movies'][m][fmt] = []
        
        # Calculate available seats
        total_seats = st.room.total_seats
        booked = Booking.objects.filter(showtime=st).exclude(status='CANCELLED')
        booked_count = sum(len(b.seats.split(',')) for b in booked if b.seats)
        available = total_seats - booked_count
        
        grouped_showtimes[date_str]['movies'][m][fmt].append({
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
        movies_dict = grouped_showtimes[date_str]['movies']
        for m in movies_dict:
            formats_dict = movies_dict[m]
            sorted_formats = dict(sorted(formats_dict.items(), key=lambda item: format_order.get(item[0], 99)))
            movies_dict[m] = sorted_formats

    # Kiểm tra trạng thái điểm danh hôm nay của nhân viên
    local_now = timezone.localtime(timezone.now())
    today_date = local_now.date()
    is_checked_in = StaffAttendance.objects.filter(user=request.user, date=today_date, check_out_time__isnull=True).exists()

    return render(request, 'bookings/pos/pos_home.html', {
        'movies': movies,
        'selected_movie': selected_movie,
        'grouped_showtimes': grouped_showtimes,
        'is_checked_in': is_checked_in,
        'today': today,
    })

@staff_required
def pos_select_seat(request, showtime_id):
    from django.contrib import messages
    from ..utils import cleanup_expired_bookings
    try:
        showtime = Showtime.objects.get(pk=showtime_id)
    except Showtime.DoesNotExist:
        messages.error(request, "Suất chiếu không tồn tại.")
        return redirect('pos_home')
        
    # Tự động dọn dẹp các vé PENDING hết hạn
    cleanup_expired_bookings(showtime)

    # Hủy booking PENDING cũ trong phiên POS này nếu quay lại trang chọn ghế
    session_key = f'pos_cart_{showtime_id}'
    cart = request.session.get(session_key)
    if cart and cart.get('booking_id'):
        try:
            booking = Booking.objects.get(pk=cart['booking_id'], status='PENDING')
            booking.status = 'CANCELLED'
            booking.save()
            
            # Gửi tín hiệu WebSocket thông báo giải phóng ghế
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            try:
                channel_layer = get_channel_layer()
                async_to_sync(channel_layer.group_send)(
                    f"showtime_{showtime_id}",
                    {
                        "type": "seats_released",
                        "session_id": "system",
                        "seat_ids": cart.get('seats', [])
                    }
                )
            except Exception:
                pass
        except Booking.DoesNotExist:
            pass
        cart['booking_id'] = None
        cart['seats'] = []
        request.session.modified = True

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
    from ..utils import cleanup_expired_bookings
    showtime = get_object_or_404(Showtime, pk=showtime_id)
    
    # Tự động dọn dẹp các vé PENDING hết hạn
    cleanup_expired_bookings(showtime)

    # Init session if not exists
    session_key = f'pos_cart_{showtime_id}'
    if session_key not in request.session:
        request.session[session_key] = {'seats': [], 'combos': {}, 'user_id': None, 'booking_id': None}

    cart = request.session[session_key]

    if request.method == 'POST':
        # Received from pos_seat
        selected_seats_str = request.POST.get('selected_seats')
        if selected_seats_str:
            seats_list = [s.strip() for s in selected_seats_str.split(',') if s.strip()]
            
            # Hủy booking PENDING cũ trong session nếu có
            if cart.get('booking_id'):
                try:
                    old_booking = Booking.objects.get(pk=cart['booking_id'], status='PENDING')
                    old_booking.status = 'CANCELLED'
                    old_booking.save()
                except Booking.DoesNotExist:
                    pass

            # Kiểm tra chống đặt trùng ghế
            all_booked = Booking.objects.filter(showtime=showtime).exclude(status='CANCELLED')
            current_booked = []
            for b in all_booked:
                current_booked.extend(b.seats.split(','))
            
            for s in seats_list:
                if s in current_booked:
                    messages.error(request, f"Ghế {s} đã bị đặt hoặc đang giữ bởi người khác.")
                    return redirect('pos_select_seat', showtime_id=showtime.id)

            # Tính toán tiền vé
            seat_price = 0
            for s_id in seats_list:
                row = s_id[0]
                num = int(s_id[1:])
                try:
                    seat = Seat.objects.get(room=showtime.room, row=row, number=num)
                    price = calculate_ticket_price(showtime, seat.seat_type)
                except Seat.DoesNotExist:
                    price = showtime.base_price
                seat_price += price

            # Tạo Booking tạm thời (PENDING) ở CSDL để khóa ghế
            booking = Booking.objects.create(
                user=request.user,  # Tạm thời gán cho nhân viên POS
                showtime=showtime,
                seats=",".join(seats_list),
                total_price=seat_price,
                status='PENDING'
            )

            cart['booking_id'] = booking.id
            cart['seats'] = seats_list
            request.session.modified = True

            # Phát tín hiệu WebSocket cho các client khác biết ghế đã được đặt
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            try:
                channel_layer = get_channel_layer()
                async_to_sync(channel_layer.group_send)(
                    f"showtime_{showtime_id}",
                    {
                        "type": "seats_booked",
                        "seat_ids": seats_list
                    }
                )
            except Exception:
                pass
            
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
    from ..utils import generate_qr, send_ticket_email
    showtime = get_object_or_404(Showtime, pk=showtime_id)
    session_key = f'pos_cart_{showtime_id}'
    cart = request.session.get(session_key, {'seats': [], 'combos': {}, 'user_id': None, 'booking_id': None})
    
    if request.method == 'POST':
        # Check if it is a JSON AJAX request for payment confirmation
        if request.content_type == 'application/json':
            try:
                data = json.loads(request.body)
            except json.JSONDecodeError:
                data = {}
        else:
            data = request.POST

        action = data.get('action')
        user_id = data.get('user_id')
        combo_data_str = data.get('combo_data')
        payment_method = data.get('payment_method', 'Tiền mặt')

        # Update cart data in session
        if user_id:
            cart['user_id'] = user_id
        if combo_data_str:
            try:
                cart['combos'] = json.loads(combo_data_str) if isinstance(combo_data_str, str) else combo_data_str
            except Exception:
                pass
        request.session[session_key] = cart
        request.session.modified = True

        # Process final payment confirmation
        if action == 'confirm':
            booking_id = cart.get('booking_id')
            if not booking_id:
                return JsonResponse({'status': 'error', 'message': 'Không tìm thấy thông tin ghế đã giữ.'})
            
            try:
                booking = Booking.objects.get(pk=booking_id)
            except Booking.DoesNotExist:
                return JsonResponse({'status': 'error', 'message': 'Hóa đơn giữ ghế không tồn tại hoặc đã hết hạn.'})

            # Gán khách hàng thành viên nếu có
            customer_user = None
            if cart.get('user_id'):
                try:
                    customer_user = User.objects.get(pk=cart['user_id'])
                    booking.user = customer_user
                    booking.customer_name = f"{customer_user.first_name} {customer_user.last_name}".strip() or customer_user.username
                    booking.customer_email = customer_user.email
                    if hasattr(customer_user, 'profile'):
                        booking.customer_phone = customer_user.profile.phone_number
                except User.DoesNotExist:
                    pass

            # Lưu dịch vụ bắp nước đã chọn
            BookingService.objects.filter(booking=booking).delete()
            for cid, cdata in cart.get('combos', {}).items():
                qty = int(cdata.get('qty', 0))
                if qty > 0:
                    try:
                        service = Service.objects.get(pk=cid)
                        BookingService.objects.create(booking=booking, service=service, quantity=qty)
                    except Service.DoesNotExist:
                        pass

            # Tính lại tổng tiền sau chiết khấu
            seat_total = 0
            for seat_id in cart.get('seats', []):
                row = seat_id[0]
                num = int(seat_id[1:])
                try:
                    seat = Seat.objects.get(room=showtime.room, row=row, number=num)
                    price = calculate_ticket_price(showtime, seat.seat_type)
                except Seat.DoesNotExist:
                    price = showtime.base_price
                seat_total += price

            combo_total = 0
            for bs in BookingService.objects.filter(booking=booking):
                combo_total += bs.service.price * bs.quantity

            subtotal = seat_total + combo_total
            discount = 0
            if customer_user and hasattr(customer_user, 'profile'):
                if customer_user.profile.membership_tier == 'VIP':
                    discount = 20000

            total = subtotal - discount
            if total < 0: total = 0
            
            booking.total_price = total
            booking.status = 'CONFIRMED'
            booking.momo_trans_id = f"POS-{payment_method}"
            
            # Sinh mã đặt vé và QR code
            from ..utils import generate_booking_code
            if not booking.booking_code:
                booking.booking_code = generate_booking_code()
            booking.save()
            generate_qr(booking)
            
            # Tích điểm cho thành viên
            if customer_user and hasattr(customer_user, 'profile'):
                try:
                    up = customer_user.profile
                    confirmed_bookings = Booking.objects.filter(user=customer_user, status='CONFIRMED')
                    total_spent = sum(b.total_price for b in confirmed_bookings)
                    up.points = 500 + int(total_spent / 1000)
                    if up.points >= 3000:
                        up.membership_tier = 'PLATINUM'
                    elif up.points >= 1500:
                        up.membership_tier = 'VIP'
                    else:
                        up.membership_tier = 'STANDARD'
                    up.save()
                except Exception:
                    pass

            # Gửi email xác nhận
            send_ticket_email(booking)

            # Xóa giỏ hàng POS
            request.session[session_key] = {'seats': [], 'combos': {}, 'user_id': None, 'booking_id': None}
            request.session.modified = True

            return JsonResponse({
                'status': 'success',
                'booking_id': booking.id,
                'booking_code': booking.booking_code,
                'qr_url': booking.qr_code.url if booking.qr_code else ''
            })

    # Calculate totals for GET request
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

    booking_id = cart.get('booking_id')
    booking = None
    momo_pay_url = ""
    momo_qr_url = ""
    if booking_id:
        try:
            booking = Booking.objects.get(pk=booking_id)
            booking.total_price = total
            booking.save()
            
            # Generate MoMo payment links dynamically
            from ..utils import create_momo_payment
            momo_res = create_momo_payment(booking, request)
            if momo_res.get('status') == 'success':
                momo_pay_url = momo_res.get('payUrl', '')
                momo_qr_url = momo_res.get('qrCodeUrl', '')
        except Booking.DoesNotExist:
            pass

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
        'booking': booking,
        'momo_pay_url': momo_pay_url,
        'momo_qr_url': momo_qr_url,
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
    
    # Parse booking code or ID from URL if scanned from QR code
    clean_id = booking_id
    if 'verify-ticket/' in clean_id:
        parts = clean_id.split('verify-ticket/')
        if len(parts) > 1:
            clean_id = parts[1].split('/')[0].strip()
            
    booking = None
    # Try finding by booking_code first
    if clean_id.startswith('CP-'):
        booking = Booking.objects.select_related('user__profile', 'showtime__movie', 'showtime__room').filter(booking_code=clean_id).first()
    
    # If not found, try as integer ID
    if not booking and clean_id.isdigit():
        booking = Booking.objects.select_related('user__profile', 'showtime__movie', 'showtime__room').filter(id=int(clean_id)).first()
        
    # If still not found, try checking by booking_code direct matching
    if not booking:
        booking = Booking.objects.select_related('user__profile', 'showtime__movie', 'showtime__room').filter(booking_code=clean_id).first()

    if not booking:
        return JsonResponse({'status': 'not_found', 'message': 'Không tìm thấy Booking ID hoặc Mã vé tương ứng'})

    # Prepare combo information
    combos = []
    for bs in booking.bookingservice_set.all().select_related('service'):
        combos.append({
            'name': bs.service.name,
            'qty': bs.quantity,
            'image_url': bs.service.image.url if bs.service.image else None,
            'category': bs.service.category
        })

    # Common details to help staff guide or identify users
    customer_name = booking.customer_name or (f"{booking.user.first_name} {booking.user.last_name}".strip() or booking.user.username if booking.user else 'Khách vãng lai')
    customer_phone = booking.customer_phone or (booking.user.profile.phone_number if booking.user and hasattr(booking.user, 'profile') else '')
    customer_email = booking.customer_email or (booking.user.email if booking.user else '')
    membership_tier = booking.user.profile.membership_tier if booking.user and hasattr(booking.user, 'profile') else 'STANDARD'
    
    movie_title = booking.showtime.movie.title
    movie_poster = booking.showtime.movie.poster.url if booking.showtime.movie.poster else ''
    movie_age_limit = booking.showtime.movie.age_limit
    showtime_time = timezone.localtime(booking.showtime.start_time).strftime('%H:%M %d/%m/%Y')
    showtime_room = booking.showtime.room.name
    showtime_format = booking.showtime.format_type

    # Check showtime matching
    if str(booking.showtime.id) != str(showtime_id):
        return JsonResponse({
            'status': 'invalid_showtime',
            'movie': movie_title,
            'time': showtime_time,
            'room': showtime_room,
            'movie_poster': movie_poster,
            'customer': customer_name,
            'seats': booking.seats,
            'booking_code': booking.booking_code or f"#{booking.id}",
        })

    # Check status
    if booking.status == 'CANCELLED':
        return JsonResponse({
            'status': 'cancelled',
            'message': 'Vé này đã bị hủy',
            'movie': movie_title,
            'time': showtime_time,
            'room': showtime_room,
            'movie_poster': movie_poster,
            'customer': customer_name,
            'seats': booking.seats,
            'booking_code': booking.booking_code or f"#{booking.id}",
        })
    
    if booking.is_checked_in:
        return JsonResponse({
            'status': 'used',
            'time': timezone.localtime(booking.checked_in_at).strftime('%H:%M:%S %d/%m/%Y') if booking.checked_in_at else 'N/A',
            'movie': movie_title,
            'time_show': showtime_time,
            'room': showtime_room,
            'movie_poster': movie_poster,
            'customer': customer_name,
            'seats': booking.seats,
            'booking_code': booking.booking_code or f"#{booking.id}",
        })

    # Check if late or ended
    now = timezone.now()
    showtime_start = booking.showtime.start_time
    movie_duration = booking.showtime.movie.duration or 120
    showtime_end = showtime_start + timezone.timedelta(minutes=movie_duration)
    
    time_status = "upcoming"
    time_message = ""
    
    if now > showtime_end:
        time_status = "ended"
        time_message = f"Suất chiếu đã kết thúc vào lúc {timezone.localtime(showtime_end).strftime('%H:%M %d/%m/%Y')}."
    elif now > showtime_start:
        time_status = "started"
        minutes_late = int((now - showtime_start).total_seconds() / 60)
        time_message = f"Khách đến trễ {minutes_late} phút (suất chiếu bắt đầu lúc {timezone.localtime(showtime_start).strftime('%H:%M')})."

    return JsonResponse({
        'status': 'valid',
        'customer': customer_name,
        'customer_phone': customer_phone,
        'customer_email': customer_email,
        'membership_tier': membership_tier,
        'seats': booking.seats,
        'booking_id': booking.id,
        'booking_code': booking.booking_code or f"#{booking.id}",
        'total_price': booking.total_price,
        'movie_title': movie_title,
        'movie_poster': movie_poster,
        'movie_age_limit': movie_age_limit,
        'showtime_time': showtime_time,
        'showtime_room': showtime_room,
        'showtime_format': showtime_format,
        'combos': combos,
        'time_status': time_status,
        'time_message': time_message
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
def api_showtime_stats(request):
    showtime_id = request.GET.get('showtime_id')
    if not showtime_id:
        return JsonResponse({'status': 'error', 'message': 'Thiếu ID suất chiếu'})
    
    try:
        showtime = Showtime.objects.get(pk=showtime_id)
    except Showtime.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Suất chiếu không tồn tại'})
        
    bookings = Booking.objects.filter(showtime=showtime, status='CONFIRMED')
    
    total_tickets = 0
    checked_in_count = 0
    unchecked_list = []
    
    for b in bookings:
        seat_count = len(b.seats.split(',')) if b.seats else 0
        total_tickets += seat_count
        
        if b.is_checked_in:
            checked_in_count += seat_count
        else:
            customer_name = b.customer_name or (f"{b.user.first_name} {b.user.last_name}".strip() or b.user.username if b.user else 'Khách vãng lai')
            unchecked_list.append({
                'booking_code': b.booking_code or f"#{b.id}",
                'customer': customer_name,
                'seats': b.seats,
                'phone': b.customer_phone or (b.user.profile.phone_number if b.user and hasattr(b.user, 'profile') else 'Chưa có')
            })
            
    unchecked_count = total_tickets - checked_in_count
    
    # Check if showtime has started
    now = timezone.now()
    has_started = now > showtime.start_time
    
    return JsonResponse({
        'status': 'success',
        'movie_title': showtime.movie.title,
        'room_name': showtime.room.name,
        'start_time': timezone.localtime(showtime.start_time).strftime('%H:%M %d/%m/%Y'),
        'total_tickets': total_tickets,
        'checked_in': checked_in_count,
        'unchecked': unchecked_count,
        'unchecked_list': unchecked_list,
        'has_started': has_started
    })

@staff_required
def pos_management(request):
    from django.utils import timezone
    from django.db.models import Sum
    from django.contrib import messages
    from datetime import date as date_type
    
    # Lấy ngày hiện tại theo múi giờ local
    local_now = timezone.localtime(timezone.now())
    today = local_now.date()
    
    # Cho phép lọc theo ngày cụ thể qua query param ?date=YYYY-MM-DD
    selected_date_str = request.GET.get('date', '')
    selected_date = today
    if selected_date_str:
        try:
            from datetime import datetime
            parsed = datetime.strptime(selected_date_str, '%Y-%m-%d').date()
            # Chỉ cho phép xem tối đa 30 ngày trước
            if (today - parsed).days <= 30:
                selected_date = parsed
        except ValueError:
            pass
    
    # Tính số ngày lùi so với hôm nay (dùng cho hiển thị active button)
    days_back = (today - selected_date).days
    
    # 1. Lấy lịch sử giao dịch theo ngày được chọn
    bookings_qs = Booking.objects.filter(
        created_at__date=selected_date
    ).select_related('user__profile', 'showtime__movie', 'showtime__room').order_by('-created_at')
    
    # 2. Logic tính toán doanh thu theo ca (Sáng/Trưa/Tối)
    current_hour = local_now.hour
    shift_name = "Tối"
    if 7 <= current_hour < 12: shift_name = "Sáng"
    elif 12 <= current_hour < 18: shift_name = "Trưa"
    
    # Thống kê doanh thu ca hiện tại
    shift_start_hour = 18 if shift_name == "Tối" else 12 if shift_name == "Trưa" else 7
    shift_start = local_now.replace(hour=shift_start_hour, minute=0, second=0, microsecond=0)
    
    shift_bookings = Booking.objects.filter(created_at__gte=shift_start, status='CONFIRMED')
    total_tickets = shift_bookings.count()
    total_revenue = shift_bookings.aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    digital_revenue = total_revenue
    cash_revenue = 0

    # 3. Logic Điểm danh (Check-in/Check-out)
    assigned_shifts = StaffShift.objects.filter(user=request.user, date=today)
    
    # Lấy bản ghi điểm danh hiện tại (đang làm việc - check-in nhưng chưa check-out)
    current_attendance = StaffAttendance.objects.filter(
        user=request.user, 
        date=today, 
        check_out_time__isnull=True
    ).first()
    
    # Lấy lịch sử điểm danh của nhân viên này
    attendance_history = StaffAttendance.objects.filter(user=request.user).order_by('-date', '-check_in_time')[:30]

    # Xử lý POST actions
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'check_in':
            shift_id = request.POST.get('shift_id')
            shift_obj = None
            if shift_id:
                if shift_id.startswith('ad_hoc_'):
                    shift_type = shift_id.replace('ad_hoc_', '')
                    shift_obj, created = StaffShift.objects.get_or_create(
                        user=request.user,
                        date=today,
                        shift_type=shift_type,
                        defaults={'is_overtime': True}
                    )
                else:
                    try:
                        shift_obj = StaffShift.objects.get(id=shift_id, user=request.user)
                    except StaffShift.DoesNotExist:
                        pass
            
            # Check duplicate check-in for the same shift
            if StaffAttendance.objects.filter(user=request.user, date=today, shift=shift_obj).exists():
                messages.warning(request, "Bạn đã điểm danh vào ca trực này rồi.")
                return redirect('/pos/management/?tab=attendance')

            # Determine status (late or not)
            status = 'ON_TIME'
            if shift_obj:
                limit_time = None
                if shift_obj.shift_type == 'MORNING':
                    limit_time = local_now.replace(hour=7, minute=15, second=0, microsecond=0)
                elif shift_obj.shift_type == 'AFTERNOON':
                    limit_time = local_now.replace(hour=12, minute=15, second=0, microsecond=0)
                elif shift_obj.shift_type == 'EVENING':
                    limit_time = local_now.replace(hour=18, minute=15, second=0, microsecond=0)
                
                if limit_time and local_now > limit_time:
                    status = 'LATE'
            
            note = request.POST.get('note', '')
            StaffAttendance.objects.create(
                user=request.user,
                shift=shift_obj,
                date=today,
                check_in_time=timezone.now(),
                status=status,
                note=note
            )
            messages.success(request, "Điểm danh vào ca (Check-in) thành công!")
            return redirect('/pos/management/?tab=attendance')

        elif action == 'check_out':
            attendance_id = request.POST.get('attendance_id')
            try:
                att = StaffAttendance.objects.get(id=attendance_id, user=request.user)
                att.check_out_time = timezone.now()
                
                # Check if leaving early
                if att.shift:
                    end_time = None
                    if att.shift.shift_type == 'MORNING':
                        end_time = local_now.replace(hour=12, minute=0, second=0, microsecond=0)
                    elif att.shift.shift_type == 'AFTERNOON':
                        end_time = local_now.replace(hour=18, minute=0, second=0, microsecond=0)
                    elif att.shift.shift_type == 'EVENING':
                        end_time = local_now.replace(hour=23, minute=59, second=59, microsecond=0)
                    
                    if end_time and local_now < end_time:
                        att.status = 'EARLY_LEAVE'
                    else:
                        if att.status != 'LATE':
                            att.status = 'COMPLETED'
                else:
                    att.status = 'COMPLETED'
                
                att.save()
                messages.success(request, "Điểm danh ra ca (Check-out) thành công!")
            except StaffAttendance.DoesNotExist:
                messages.error(request, "Không tìm thấy bản ghi điểm danh để check-out.")
            
            return redirect('/pos/management/?tab=attendance')

        elif action == 'update_profile':
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            email = request.POST.get('email', '').strip()
            phone_number = request.POST.get('phone_number', '').strip()
            avatar = request.FILES.get('avatar')
            
            user = request.user
            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.save()
            
            if hasattr(user, 'profile'):
                profile = user.profile
                profile.phone_number = phone_number
                if avatar:
                    profile.avatar = avatar
                profile.save()
                
            messages.success(request, "Cập nhật hồ sơ cá nhân thành công!")
            return redirect('/pos/management/?tab=profile')

    refund_bookings = Booking.objects.filter(
        status__in=['REFUND_PENDING', 'REFUNDED', 'REFUND_REJECTED', 'BLOCKED_AGE']
    ).select_related('showtime__movie', 'user').order_by('-created_at')[:10]

    return render(request, 'bookings/pos/pos_management.html', {
        'bookings': bookings_qs,
        'shift_name': shift_name,
        'total_tickets': total_tickets,
        'total_revenue': total_revenue,
        'cash_revenue': cash_revenue,
        'digital_revenue': digital_revenue,
        'today': today,
        'selected_date': selected_date,
        'days_back': days_back,
        'assigned_shifts': assigned_shifts,
        'current_attendance': current_attendance,
        'attendance_history': attendance_history,
        'refund_bookings': refund_bookings,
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

@staff_required
def api_request_refund(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Dữ liệu JSON không hợp lệ.'})
            
        booking_id_str = data.get('booking_id', '').strip()
        reason = data.get('reason', '').strip()
        
        if not booking_id_str:
            return JsonResponse({'status': 'error', 'message': 'Thiếu Booking ID.'})
            
        # Loại bỏ ký tự '#' nếu có
        clean_id = booking_id_str.replace('#', '').strip()
        
        booking = None
        if clean_id.isdigit():
            booking = Booking.objects.filter(id=int(clean_id)).first()
            
        if not booking:
            booking = Booking.objects.filter(booking_code=clean_id).first()
            
        if not booking:
            return JsonResponse({'status': 'error', 'message': 'Không tìm thấy vé tương ứng với ID/Mã này.'})
            
        if booking.status != 'CONFIRMED':
            if booking.status in ['REFUND_PENDING', 'BLOCKED_AGE']:
                return JsonResponse({'status': 'error', 'message': 'Vé này đã được gửi yêu cầu hoàn tiền và đang chờ duyệt.'})
            elif booking.status == 'REFUNDED':
                return JsonResponse({'status': 'error', 'message': 'Vé này đã được hoàn tiền thành công.'})
            elif booking.status == 'REFUND_REJECTED':
                return JsonResponse({'status': 'error', 'message': 'Yêu cầu hoàn vé này đã bị quản lý từ chối trước đó.'})
            elif booking.status == 'CANCELLED':
                return JsonResponse({'status': 'error', 'message': 'Vé này đã bị hủy.'})
            else:
                return JsonResponse({'status': 'error', 'message': f'Trạng thái vé không hợp lệ để hoàn trả ({booking.get_status_display()})'})
                
        # Cập nhật trạng thái và lý do hoàn vé
        booking.status = 'REFUND_PENDING'
        booking.refund_reason = reason
        booking.save()
        
        return JsonResponse({
            'status': 'success',
            'message': f'Đã gửi yêu cầu hoàn vé cho mã #{booking.booking_code or booking.id} thành công!'
        })
    return JsonResponse({'status': 'error', 'message': 'Yêu cầu không hợp lệ.'})

