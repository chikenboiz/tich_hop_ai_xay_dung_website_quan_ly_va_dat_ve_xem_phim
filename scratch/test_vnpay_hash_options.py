import os
import sys
import django
sys.path.append(r'd:\CinemaProject')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from bookings.models import Booking
from django.conf import settings
from bookings.vnpay import VNPay
import requests
import uuid
from django.utils import timezone
import urllib.parse
import hmac
import hashlib

booking = Booking.objects.last()
local_time = timezone.localtime(timezone.now())
vnp_CreateDate = local_time.strftime('%Y%m%d%H%M%S')
vnp_TxnRef = f"{booking.id}_{uuid.uuid4().hex[:8]}"

request_data = {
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

# Sort parameters
sorted_data = sorted(request_data.items())

# Option A: Unencoded values in hash
hash_params_unencoded = []
for key, val in sorted_data:
    if val is not None and val != "":
        hash_params_unencoded.append(f"{key}={str(val)}")
hash_data_unencoded = "&".join(hash_params_unencoded)

# Option B: Encoded values in hash (using quote_plus)
hash_params_encoded = []
for key, val in sorted_data:
    if val is not None and val != "":
        hash_params_encoded.append(f"{key}={urllib.parse.quote_plus(str(val))}")
hash_data_encoded = "&".join(hash_params_encoded)

# Generate URLs
query_string = "&".join([f"{key}={urllib.parse.quote_plus(str(val))}" for key, val in sorted_data])

secret_key = settings.VNPAY_HASH_SECRET
sig_unencoded = hmac.new(secret_key.encode('utf-8'), hash_data_unencoded.encode('utf-8'), hashlib.sha512).hexdigest()
url_unencoded = f"{settings.VNPAY_PAYMENT_URL}?{query_string}&vnp_SecureHash={sig_unencoded}"

sig_encoded = hmac.new(secret_key.encode('utf-8'), hash_data_encoded.encode('utf-8'), hashlib.sha512).hexdigest()
url_encoded = f"{settings.VNPAY_PAYMENT_URL}?{query_string}&vnp_SecureHash={sig_encoded}"

# Test Option A
res_a = requests.get(url_unencoded, allow_redirects=True)
print("Option A Final URL:", res_a.url)
print("Option A error?", "code=70" in res_a.url or "Error" in res_a.url)

# Test Option B
res_b = requests.get(url_encoded, allow_redirects=True)
print("Option B Final URL:", res_b.url)
print("Option B error?", "code=70" in res_b.url or "Error" in res_b.url)

