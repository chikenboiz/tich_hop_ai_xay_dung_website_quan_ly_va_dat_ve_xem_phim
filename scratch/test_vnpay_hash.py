import os
import sys
import django
sys.path.append(r'd:\CinemaProject')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from bookings.models import Booking
from django.conf import settings
from django.test import RequestFactory
from bookings.vnpay import VNPay
import uuid
from django.utils import timezone

booking = Booking.objects.last()
vnp = VNPay()
vnp_TxnRef = f"{booking.id}_{uuid.uuid4().hex[:8]}"
local_time = timezone.localtime(timezone.now())
vnp_CreateDate = local_time.strftime('%Y%m%d%H%M%S')

vnp.request_data = {
    'vnp_Version': '2.1.0',
    'vnp_Command': 'pay',
    'vnp_TmnCode': settings.VNPAY_TMN_CODE,
    'vnp_Amount': int(booking.total_price * 100),
    'vnp_CreateDate': vnp_CreateDate,
    'vnp_CurrCode': 'VND',
    'vnp_IpAddr': '127.0.0.1',
    'vnp_Locale': 'vn',
    'vnp_OrderInfo': f"Thanh toan ve xem phim ChickenCinema - Don hang #{booking.id}",
    'vnp_OrderType': 'billpayment',
    'vnp_ReturnUrl': 'https://perky-obituary-flashbulb.ngrok-free.dev/booking/vnpay/return/',
    'vnp_TxnRef': vnp_TxnRef,
}

pay_url = vnp.get_payment_url(settings.VNPAY_PAYMENT_URL, settings.VNPAY_HASH_SECRET)
print("Generated URL:", pay_url)
