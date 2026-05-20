import json
from datetime import timedelta
from django.shortcuts import render
from django.db.models import Sum, Count
from django.utils import timezone
from ..models import Booking, Showtime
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
    return render(request, 'bookings/manager/refunds.html')

@manager_required
def manager_reports(request):
    """Báo cáo doanh thu"""
    return render(request, 'bookings/manager/reports.html')

@manager_required
def manager_staff(request):
    """Quản lý nhân viên"""
    return render(request, 'bookings/manager/staff.html')

@manager_required
def manager_notifications(request):
    """Gửi thông báo"""
    return render(request, 'bookings/manager/notifications.html')
