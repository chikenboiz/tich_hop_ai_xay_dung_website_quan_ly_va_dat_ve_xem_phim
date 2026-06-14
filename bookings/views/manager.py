import json
from datetime import timedelta
from django.shortcuts import render, redirect
from django.db.models import Sum, Count, Q
from django.utils import timezone
from django.contrib.auth.models import User
from django.contrib import messages
from ..models import Booking, Showtime, BookingService, UserProfile, StaffShift, Notification, Review, StaffAttendance
from ..decorators import manager_required

@manager_required
def manager_dashboard(request):
    """Tổng quan Manager"""
    today = timezone.localtime().date()
    
    # KPIs
    today_bookings = Booking.objects.filter(created_at__date=today, status='CONFIRMED')
    today_revenue = today_bookings.aggregate(total=Sum('total_price'))['total'] or 0
    tickets_sold = sum(len(b.seats.split(',')) for b in today_bookings if b.seats)
    active_showtimes = Showtime.objects.filter(start_time__date=today).count()
    pending_refunds = Booking.objects.filter(status='REFUND_PENDING').count()
    
    # Biểu đồ doanh thu 7 ngày qua
    chart_labels = []
    chart_data = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        chart_labels.append(day.strftime('%d/%m'))
        day_revenue = Booking.objects.filter(
            created_at__date=day, 
            status='CONFIRMED'
        ).aggregate(total=Sum('total_price'))['total'] or 0
        chart_data.append(int(day_revenue))
        
    # Top 5 phim doanh thu cao (7 ngày qua)
    seven_days_ago = today - timedelta(days=7)
    top_movies_qs = Booking.objects.filter(
        created_at__gte=seven_days_ago, 
        status='CONFIRMED'
    ).values('showtime__movie__title').annotate(
        revenue=Sum('total_price')
    ).order_by('-revenue')[:5]
    
    top_movies = []
    for m in top_movies_qs:
        top_movies.append({
            'title': m['showtime__movie__title'],
            'revenue': f"{int(m['revenue']):,}".replace(',', '.')
        })
    
    # Suất chiếu hôm nay
    today_showtimes = Showtime.objects.filter(start_time__date=today).order_by('start_time')
    today_showtime_list = []
    for st in today_showtimes:
        booked_seats = Booking.objects.filter(showtime=st, status='CONFIRMED')
        booked_count = sum(len(b.seats.split(',')) for b in booked_seats if b.seats)
        total_seats = st.room.total_seats
        occupancy = int((booked_count / total_seats * 100)) if total_seats > 0 else 0
        
        today_showtime_list.append({
            'time': timezone.localtime(st.start_time).strftime('%H:%M'),
            'room': st.room.name,
            'movie': st.movie.title,
            'format': st.format_type,
            'occupancy': occupancy
        })
        
    context = {
        'today_revenue': f"{int(today_revenue):,}".replace(',', '.'),
        'tickets_sold': tickets_sold,
        'active_showtimes': active_showtimes,
        'pending_refunds': pending_refunds,
        'chart_labels': json.dumps(chart_labels),
        'chart_data': json.dumps(chart_data),
        'top_movies': top_movies,
        'today_showtime_list': today_showtime_list,
    }
    return render(request, 'bookings/manager/dashboard.html', context)

@manager_required
def manager_refunds(request):
    """Duyệt hoàn vé"""
    tab = request.GET.get('tab', 'pending')
    
    # Query bookings based on active tab
    if tab == 'refunded':
        bookings = Booking.objects.filter(status='REFUNDED')
    elif tab == 'rejected':
        bookings = Booking.objects.filter(status__in=['REFUND_REJECTED', 'BLOCKED_AGE_NO_REFUND'])
    else: # pending
        bookings = Booking.objects.filter(status__in=['REFUND_PENDING', 'BLOCKED_AGE'])
        
    bookings = bookings.select_related('showtime__movie', 'showtime__room', 'user').order_by('-created_at')
    
    selected_id = request.GET.get('id')
    selected_booking = None
    if selected_id:
        try:
            selected_booking = Booking.objects.select_related('showtime__movie', 'showtime__room', 'user').get(id=selected_id)
        except Booking.DoesNotExist:
            pass
            
    if not selected_booking and bookings.exists():
        selected_booking = bookings[0]
        
    # Get combos/services for selected booking
    selected_combos = []
    if selected_booking:
        selected_combos = BookingService.objects.filter(booking=selected_booking).select_related('service')

    if request.method == 'POST':
        action = request.POST.get('action')
        booking_id = request.POST.get('booking_id')
        
        try:
            booking = Booking.objects.get(id=booking_id)
            
            if action == 'approve':
                # Approve refund
                booking.status = 'REFUNDED'
                booking.save()
                
                # Deduct member points if user exists
                try:
                    if booking.user and hasattr(booking.user, 'profile'):
                        profile = booking.user.profile
                        # Assume 1 point per 10,000 VND. Deduct points.
                        deduct_points = int(booking.total_price / 10000)
                        profile.points = max(0, profile.points - deduct_points)
                        profile.save()
                except Exception:
                    pass
                    
                messages.success(request, f"Đã phê duyệt hoàn tiền thành công cho vé #{booking.id}.")
                
            elif action == 'reject':
                reason = request.POST.get('reason', '')
                
                # Vé bị chặn do độ tuổi (BLOCKED_AGE) bắt buộc phải được hoàn tiền 100%
                if booking.status == 'BLOCKED_AGE':
                    booking.status = 'REFUNDED'
                    booking.save()
                    messages.success(request, f"Vé vi phạm độ tuổi bắt buộc phải hoàn tiền. Đã duyệt hoàn tiền thành công cho vé #{booking.id}.")
                else:
                    # Normal refund request rejected -> goes back to CONFIRMED
                    booking.status = 'CONFIRMED'
                    booking.save()
                    messages.warning(request, f"Đã từ chối hoàn tiền cho vé #{booking.id}. Lý do: {reason}")
                
        except Booking.DoesNotExist:
            messages.error(request, "Đơn đặt vé không tồn tại.")
            
        return redirect(f'/manager/refunds/?tab={tab}')
        
    context = {
        'active_tab': tab,
        'bookings': bookings,
        'selected_booking': selected_booking,
        'selected_combos': selected_combos,
        'pending_count': Booking.objects.filter(status__in=['REFUND_PENDING', 'BLOCKED_AGE']).count(),
        'refunded_count': Booking.objects.filter(status='REFUNDED').count(),
        'rejected_count': Booking.objects.filter(status__in=['REFUND_REJECTED', 'BLOCKED_AGE_NO_REFUND']).count(),
    }
    return render(request, 'bookings/manager/refunds.html', context)

@manager_required
def manager_reports(request):
    """Báo cáo doanh thu"""
    # Parse date filters
    today = timezone.localtime().date()
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    
    if start_date_str:
        try:
            start_date = timezone.datetime.strptime(start_date_str, '%Y-%m-%d').date()
        except ValueError:
            start_date = today.replace(day=1)
    else:
        start_date = today.replace(day=1) # Default to start of current month
        
    if end_date_str:
        try:
            end_date = timezone.datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            end_date = today
    else:
        end_date = today

    # Get active tab from request
    active_tab = request.GET.get('tab', 'movie')

    # Get confirmed bookings within the range
    bookings = Booking.objects.filter(
        status='CONFIRMED',
        created_at__date__range=(start_date, end_date)
    ).select_related('showtime__movie', 'showtime__room', 'user__profile')

    # Get booking services to count combos
    booking_ids = [b.id for b in bookings]
    combo_quantities = {}
    if booking_ids:
        b_services = BookingService.objects.filter(booking_id__in=booking_ids).values('booking_id').annotate(total_qty=Sum('quantity'))
        for bs in b_services:
            combo_quantities[bs['booking_id']] = bs['total_qty']

    # Total stats for charts
    total_ticket_revenue = 0.0
    total_combo_revenue = 0.0
    if booking_ids:
        combo_details = BookingService.objects.filter(booking_id__in=booking_ids).select_related('service')
        for cd in combo_details:
            total_combo_revenue += float(cd.service.price) * int(cd.quantity)

    total_overall_revenue = sum(b.total_price for b in bookings)
    total_ticket_revenue = total_overall_revenue - total_combo_revenue
    if total_ticket_revenue < 0:
        total_ticket_revenue = 0

    # 1. Theo Phim (Movie)
    movie_stats = {}
    for b in bookings:
        movie = b.showtime.movie
        if movie.id not in movie_stats:
            movie_stats[movie.id] = {
                'name': movie.title,
                'tickets': 0,
                'combos': 0,
                'revenue': 0.0
            }
        num_tickets = len(b.seats.split(',')) if b.seats else 0
        movie_stats[movie.id]['tickets'] += num_tickets
        movie_stats[movie.id]['combos'] += combo_quantities.get(b.id, 0)
        movie_stats[movie.id]['revenue'] += b.total_price

    movie_list = list(movie_stats.values())
    movie_list.sort(key=lambda x: x['revenue'], reverse=True)

    # 2. Theo Suất Chiếu (Showtime)
    st_stats = {}
    for b in bookings:
        st = b.showtime
        if st.id not in st_stats:
            local_time = timezone.localtime(st.start_time)
            time_str = local_time.strftime('%H:%M %d/%m/%Y')
            st_stats[st.id] = {
                'name': f"{st.movie.title} ({time_str})",
                'room': st.room.name,
                'movie': st.movie.title,
                'tickets': 0,
                'revenue': 0.0
            }
        num_tickets = len(b.seats.split(',')) if b.seats else 0
        st_stats[st.id]['tickets'] += num_tickets
        st_stats[st.id]['revenue'] += b.total_price

    st_list = list(st_stats.values())
    st_list.sort(key=lambda x: x['revenue'], reverse=True)

    # 3. Theo Nhân Viên (Staff)
    staff_stats = {}
    for b in bookings:
        u = b.user
        role = 'customer'
        try:
            if hasattr(u, 'profile'):
                role = u.profile.role
        except UserProfile.DoesNotExist:
            pass

        if role in ['staff', 'manager', 'admin']:
            staff_name = f"{u.first_name} {u.last_name}".strip() or u.username
            staff_key = u.id
            if staff_key not in staff_stats:
                staff_stats[staff_key] = {
                    'name': staff_name,
                    'contact': u.email or u.username,
                    'transactions': 0,
                    'revenue': 0.0
                }
            staff_stats[staff_key]['transactions'] += 1
            staff_stats[staff_key]['revenue'] += b.total_price

    staff_list = list(staff_stats.values())
    staff_list.sort(key=lambda x: x['revenue'], reverse=True)

    # 4. Phương Thức Thanh Toán (Payment Methods)
    payment_stats = {
        'momo': {'name': 'Ví điện tử MoMo', 'transactions': 0, 'revenue': 0.0},
        'vnpay': {'name': 'Cổng thanh toán VNPAY', 'transactions': 0, 'revenue': 0.0},
        'cash': {'name': 'Tiền mặt / POS Quầy', 'transactions': 0, 'revenue': 0.0}
    }
    for b in bookings:
        if b.momo_trans_id:
            if b.momo_trans_id.startswith('VNPAY-'):
                method = 'vnpay'
            elif b.momo_trans_id.startswith('POS-'):
                method = 'cash'
            else:
                method = 'momo'
        else:
            method = 'cash'
        payment_stats[method]['transactions'] += 1
        payment_stats[method]['revenue'] += b.total_price

    payment_list = list(payment_stats.values())
    payment_list.sort(key=lambda x: x['revenue'], reverse=True)

    # Format numbers for templates
    for m in movie_list:
        m['formatted_revenue'] = f"{int(m['revenue']):,}".replace(',', '.')
    for s in st_list:
        s['formatted_revenue'] = f"{int(s['revenue']):,}".replace(',', '.')
    for sf in staff_list:
        sf['formatted_revenue'] = f"{int(sf['revenue']):,}".replace(',', '.')
    for p in payment_list:
        p['formatted_revenue'] = f"{int(p['revenue']):,}".replace(',', '.')

    # Choose dynamic data depending on active tab for the main table
    if active_tab == 'showtime':
        table_headers = ['Suất Chiếu', 'Phòng', 'Phim', 'Số vé bán', 'Doanh thu']
        table_rows = [{
            'col1': item['name'],
            'col2': item['room'],
            'col3': item['movie'],
            'col4': f"{item['tickets']} vé",
            'revenue': item['formatted_revenue']
        } for item in st_list]
    elif active_tab == 'staff':
        table_headers = ['Nhân Viên', 'Email/Tài khoản', 'Số giao dịch', 'Tổng doanh thu']
        table_rows = [{
            'col1': item['name'],
            'col2': item['contact'],
            'col3': f"{item['transactions']} GD",
            'col4': '',
            'revenue': item['formatted_revenue']
        } for item in staff_list]
    elif active_tab == 'payment':
        table_headers = ['Phương Thức Thanh Toán', 'Số giao dịch', 'Tổng doanh thu']
        table_rows = [{
            'col1': item['name'],
            'col2': f"{item['transactions']} GD",
            'col3': '',
            'col4': '',
            'revenue': item['formatted_revenue']
        } for item in payment_list]
    else: # Default: movie
        table_headers = ['Tên Phim', 'Số vé bán', 'Combo', 'Tổng doanh thu']
        table_rows = [{
            'col1': item['name'],
            'col2': f"{item['tickets']} vé",
            'col3': f"{item['combos']} combo",
            'col4': '',
            'revenue': item['formatted_revenue']
        } for item in movie_list]

    # Data for charts (Bar Chart showing Top 5 items for active tab)
    bar_labels = []
    bar_data = []
    if active_tab == 'showtime':
        items = st_list[:5]
        bar_labels = [i['movie'][:15] + '...' if len(i['movie']) > 15 else i['movie'] for i in items]
        bar_data = [int(i['revenue']) for i in items]
    elif active_tab == 'staff':
        items = staff_list[:5]
        bar_labels = [i['name'] for i in items]
        bar_data = [int(i['revenue']) for i in items]
    elif active_tab == 'payment':
        items = payment_list
        bar_labels = [i['name'] for i in items]
        bar_data = [int(i['revenue']) for i in items]
    else:
        items = movie_list[:5]
        bar_labels = [i['name'][:15] + '...' if len(i['name']) > 15 else i['name'] for i in items]
        bar_data = [int(i['revenue']) for i in items]

    # Data for Pie Chart (Ticket Revenue vs Combo Revenue)
    pie_labels = ['Vé xem phim', 'Bắp nước / Combo']
    pie_data = [int(total_ticket_revenue), int(total_combo_revenue)]

    context = {
        'start_date': start_date.strftime('%Y-%m-%d'),
        'end_date': end_date.strftime('%Y-%m-%d'),
        'active_tab': active_tab,
        'table_headers': table_headers,
        'table_rows': table_rows,
        'bar_labels': json.dumps(bar_labels),
        'bar_data': json.dumps(bar_data),
        'pie_labels': json.dumps(pie_labels),
        'pie_data': json.dumps(pie_data),
        'today': today,
    }
    return render(request, 'bookings/manager/reports.html', context)

@manager_required
def manager_staff(request):
    """Quản lý nhân viên và ca trực"""
    tab = request.GET.get('tab', 'calendar')
    
    # Calculate dates of current week (Monday to Sunday)
    today = timezone.localtime().date()
    monday = today - timedelta(days=today.weekday())
    week_dates = [monday + timedelta(days=i) for i in range(7)]
    
    # Week details for header
    week_headers = []
    days_names = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN']
    for i, d in enumerate(week_dates):
        week_headers.append({
            'day_name': days_names[i],
            'date_str': d.strftime('%d/%m'),
            'full_date': d.strftime('%Y-%m-%d'),
            'is_today': d == today
        })
        
    # Get all staff
    staff_users = User.objects.filter(profile__role='staff').select_related('profile').order_by('username')
    
    # Handle POST actions
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'add_staff':
            username = request.POST.get('username')
            email = request.POST.get('email')
            password = request.POST.get('password')
            first_name = request.POST.get('first_name', '')
            last_name = request.POST.get('last_name', '')
            cinema_location = request.POST.get('cinema_location', '')
            
            if User.objects.filter(username=username).exists():
                messages.error(request, f"Tài khoản '{username}' đã tồn tại.")
            else:
                user = User.objects.create_user(
                    username=username, 
                    email=email, 
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )
                UserProfile.objects.create(
                    user=user,
                    role='staff',
                    cinema_location=cinema_location
                )
                messages.success(request, f"Đã thêm nhân viên {first_name} {last_name} ({username}) thành công.")
                
        elif action == 'assign_shift':
            user_id = request.POST.get('user_id')
            date_str = request.POST.get('date')
            shift_type = request.POST.get('shift_type')
            is_overtime = request.POST.get('is_overtime') == 'on'
            is_night_shift = request.POST.get('is_night_shift') == 'on'
            
            try:
                user = User.objects.get(id=user_id)
                date = timezone.datetime.strptime(date_str, '%Y-%m-%d').date()
                
                # Check duplicate
                if StaffShift.objects.filter(user=user, date=date, shift_type=shift_type).exists():
                    messages.warning(request, f"Nhân viên {user.username} đã được phân ca {shift_type} vào ngày {date_str} trước đó.")
                else:
                    StaffShift.objects.create(
                        user=user,
                        date=date,
                        shift_type=shift_type,
                        is_overtime=is_overtime,
                        is_night_shift=is_night_shift
                    )
                    messages.success(request, f"Đã phân ca thành công cho {user.username}.")
            except Exception as e:
                messages.error(request, f"Lỗi phân ca: {str(e)}")
                
        elif action == 'delete_shift':
            shift_id = request.POST.get('shift_id')
            StaffShift.objects.filter(id=shift_id).delete()
            messages.success(request, "Đã xóa ca trực thành công.")
            
        elif action == 'edit_attendance':
            attendance_id = request.POST.get('attendance_id')
            status = request.POST.get('status')
            note = request.POST.get('note', '')
            try:
                att = StaffAttendance.objects.get(id=attendance_id)
                att.status = status
                att.note = note
                att.save()
                messages.success(request, f"Đã cập nhật điểm danh cho nhân viên {att.user.username}.")
            except StaffAttendance.DoesNotExist:
                messages.error(request, "Không tìm thấy bản ghi điểm danh.")

        elif action == 'add_attendance':
            user_id = request.POST.get('user_id')
            date_str = request.POST.get('date')
            shift_id = request.POST.get('shift_id')
            status = request.POST.get('status', 'ON_TIME')
            note = request.POST.get('note', '')
            try:
                user = User.objects.get(id=user_id)
                date = timezone.datetime.strptime(date_str, '%Y-%m-%d').date()
                shift_obj = None
                if shift_id:
                    if shift_id.startswith('ad_hoc_'):
                        shift_type = shift_id.replace('ad_hoc_', '')
                        shift_obj, created = StaffShift.objects.get_or_create(
                            user=user,
                            date=date,
                            shift_type=shift_type,
                            defaults={'is_overtime': True}
                        )
                    else:
                        shift_obj = StaffShift.objects.get(id=shift_id)
                
                if StaffAttendance.objects.filter(user=user, date=date, shift=shift_obj).exists():
                    messages.warning(request, f"Nhân viên {user.username} đã có bản ghi điểm danh ca này.")
                else:
                    StaffAttendance.objects.create(
                        user=user,
                        date=date,
                        shift=shift_obj,
                        status=status,
                        note=note,
                        check_in_time=timezone.now() if status != 'ABSENT' else None
                    )
                    messages.success(request, f"Đã thêm điểm danh thủ công cho {user.username}.")
            except Exception as e:
                messages.error(request, f"Lỗi tạo điểm danh: {str(e)}")
            
        return redirect(f'/manager/staff/?tab={tab}')

    # Get weekly shifts grouped by date and shift_type for rendering
    shifts = StaffShift.objects.filter(date__range=(week_dates[0], week_dates[-1])).select_related('user__profile')
    
    # Initialize schedule dict
    schedule = {}
    for d in week_dates:
        date_str = d.strftime('%Y-%m-%d')
        schedule[date_str] = {
            'MORNING': [],
            'AFTERNOON': [],
            'EVENING': []
        }
        
    for s in shifts:
        date_str = s.date.strftime('%Y-%m-%d')
        if date_str in schedule:
            schedule[date_str][s.shift_type].append(s)

    # Lấy thông tin lịch sử điểm danh nếu chọn tab attendance
    attendances = []
    staff_filter = request.GET.get('staff_id')
    status_filter = request.GET.get('status')
    date_filter = request.GET.get('date')
    
    if tab == 'attendance':
        attendances = StaffAttendance.objects.all().select_related('user__profile', 'shift')
        if staff_filter:
            attendances = attendances.filter(user_id=staff_filter)
        if status_filter:
            attendances = attendances.filter(status=status_filter)
        if date_filter:
            attendances = attendances.filter(date=date_filter)
            
        attendances = attendances.order_by('-date', '-check_in_time')

    context = {
        'active_tab': tab,
        'week_headers': week_headers,
        'week_start': week_dates[0].strftime('%d/%m'),
        'week_end': week_dates[-1].strftime('%d/%m'),
        'staff_users': staff_users,
        'schedule': schedule,
        'attendances': attendances,
        'staff_filter': staff_filter,
        'status_filter': status_filter,
        'date_filter': date_filter,
        'today': today,
    }
    return render(request, 'bookings/manager/staff.html', context)

@manager_required
def manager_notifications(request):
    """Gửi thông báo nội bộ"""
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        level = request.POST.get('level', 'normal')
        target = request.POST.get('target', 'ALL')
        
        if title and content:
            Notification.objects.create(
                title=title,
                content=content,
                level=level,
                target=target,
                sender=request.user
            )
            messages.success(request, "Đã gửi thông báo nội bộ thành công.")
        else:
            messages.error(request, "Vui lòng nhập đầy đủ tiêu đề và nội dung.")
        return redirect('/manager/notifications/')
        
    # Get sent notifications history
    notifications = Notification.objects.all().select_related('sender').order_by('-created_at')
    
    context = {
        'notifications': notifications,
    }
    return render(request, 'bookings/manager/notifications.html', context)

@manager_required
def manager_reviews(request):
    """Quản lý bình luận"""
    query = request.GET.get('q', '')
    rating_filter = request.GET.get('rating', '')
    
    reviews = Review.objects.select_related('movie', 'user').order_by('-created_at')
    
    if query:
        reviews = reviews.filter(
            Q(movie__title__icontains=query) |
            Q(user__username__icontains=query) |
            Q(comment__icontains=query)
        )
        
    if rating_filter:
        try:
            reviews = reviews.filter(rating=int(rating_filter))
        except ValueError:
            pass

    if request.method == 'POST':
        action = request.POST.get('action')
        review_id = request.POST.get('review_id')
        
        if action == 'delete' and review_id:
            try:
                review = Review.objects.get(id=review_id)
                movie_title = review.movie.title
                reviewer = review.user.username
                review.delete()
                messages.success(request, f"Đã xóa bình luận của user '{reviewer}' về phim '{movie_title}' thành công.")
            except Review.DoesNotExist:
                messages.error(request, "Bình luận không tồn tại.")
                
            return redirect('manager:reviews')

    context = {
        'reviews': reviews,
        'query': query,
        'rating_filter': rating_filter,
    }
    return render(request, 'bookings/manager/reviews.html', context)
