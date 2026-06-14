import hashlib
import hmac
import json
import requests
import uuid
import qrcode
from io import BytesIO
from django.core.files import File
from django.conf import settings
from django.utils import timezone
import string
import random
import logging
import threading
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from email.mime.image import MIMEImage


def generate_booking_code():
    """Tạo mã booking ngẫu nhiên dạng CP-XXXXXXXX"""
    chars = string.ascii_uppercase + string.digits
    code = ''.join(random.choice(chars) for _ in range(8))
    return f"CP-{code}"

def generate_qr(booking):
    """Tạo ảnh QR code chứa link xác minh vé và lưu vào model"""
    if not booking.booking_code:
        booking.booking_code = generate_booking_code()
        booking.save()

    # Tạo URL xác minh vé công khai
    site_url = settings.SITE_URL.rstrip('/')
    verify_url = f"{site_url}/verify-ticket/{booking.booking_code}/"

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(verify_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    blob = BytesIO()
    img.save(blob, 'PNG')

    filename = f"{booking.booking_code}.png"
    booking.qr_code.save(filename, File(blob), save=False)
    booking.save()

def create_momo_payment(booking, request):
    """
    Tạo đơn thanh toán MoMo Sandbox.
    Trả về dict chứa payUrl và qrCodeUrl nếu thành công.
    """
    import urllib.parse
    amount = str(int(booking.total_price))
    order_id = f"{booking.id}_{str(uuid.uuid4())[:8]}"
    request_id = str(uuid.uuid4())
    order_info = f"Thanh toán vé phim ChickenCinema - Đơn hàng #{booking.id}"
    
    if getattr(settings, 'MOMO_USE_SIMULATION', False):
        pay_url = request.build_absolute_uri(
            f"/booking/momo/simulation/?bookingId={booking.id}&amount={amount}&orderInfo={urllib.parse.quote(order_info)}"
        )
        return {
            "status": "success",
            "payUrl": pay_url,
            "qrCodeUrl": "",
            "orderId": order_id
        }
    
    # URL callback
    # Nếu đang chạy local qua ngrok, django request.build_absolute_uri sẽ dùng host ngrok nếu config đúng
    redirect_url = request.build_absolute_uri('/booking/momo/return/')
    ipn_url = request.build_absolute_uri('/booking/momo/ipn/')
    
    # MoMo sandbox doesn't like localhost/127.0.0.1 in some cases, 
    # but since we use ngrok, request.build_absolute_uri should be fine.
    
    request_type = "captureWallet"
    extra_data = ""
    
    raw_signature = (
        f"accessKey={settings.MOMO_ACCESS_KEY}"
        f"&amount={amount}"
        f"&extraData={extra_data}"
        f"&ipnUrl={ipn_url}"
        f"&orderId={order_id}"
        f"&orderInfo={order_info}"
        f"&partnerCode={settings.MOMO_PARTNER_CODE}"
        f"&redirectUrl={redirect_url}"
        f"&requestId={request_id}"
        f"&requestType={request_type}"
    )
    
    signature = hmac.new(
        settings.MOMO_SECRET_KEY.encode('utf-8'),
        raw_signature.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    payload = {
        "partnerCode": settings.MOMO_PARTNER_CODE,
        "partnerName": "ChickenCinema",
        "storeId": "ChickenCinema",
        "requestId": request_id,
        "amount": amount,
        "orderId": order_id,
        "orderInfo": order_info,
        "redirectUrl": redirect_url,
        "ipnUrl": ipn_url,
        "lang": "vi",
        "extraData": extra_data,
        "requestType": request_type,
        "signature": signature,
    }
    
    try:
        response = requests.post(settings.MOMO_ENDPOINT, json=payload, timeout=10)
        res_data = response.json()
        
        if res_data.get('resultCode') == 0:
            return {
                "status": "success",
                "payUrl": res_data.get("payUrl"),
                "qrCodeUrl": res_data.get("qrCodeUrl"),
                "orderId": order_id
            }
        else:
            return {
                "status": "error",
                "message": res_data.get("message", "Lỗi không xác định từ MoMo")
            }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

def verify_momo_signature(data):
    """Xác thực chữ ký từ MoMo callback"""
    signature = data.get('signature')
    
    # Các trường để tạo signature callback (IPN/Return) có thể khác nhau
    # MoMo IPN signature components (alphabetical order):
    # accessKey, amount, extraData, message, orderId, orderInfo, orderType, partnerCode, payType, requestId, responseTime, resultCode, transId
    
    raw_signature = (
        f"accessKey={settings.MOMO_ACCESS_KEY}"
        f"&amount={data.get('amount')}"
        f"&extraData={data.get('extraData')}"
        f"&message={data.get('message')}"
        f"&orderId={data.get('orderId')}"
        f"&orderInfo={data.get('orderInfo')}"
        f"&orderType={data.get('orderType')}"
        f"&partnerCode={data.get('partnerCode')}"
        f"&payType={data.get('payType')}"
        f"&requestId={data.get('requestId')}"
        f"&responseTime={data.get('responseTime')}"
        f"&resultCode={data.get('resultCode')}"
        f"&transId={data.get('transId')}"
    )
    
    generated_sig = hmac.new(
        settings.MOMO_SECRET_KEY.encode('utf-8'),
        raw_signature.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    return generated_sig == signature

def calculate_ticket_price(showtime, seat_type):
    """
    Thuật toán tính giá vé động (Dynamic Pricing):
    1. Base Price: Theo loại phòng (2D/3D/IMAX) và loại ghế (REGULAR/VIP/COUPLE).
    2. Surcharge Logic:
       - Giờ cao điểm (17h-22h): +15.000 VNĐ.
       - Ngày cao điểm (T7, CN): +20.000 VNĐ.
       - Phim bom tấn (Blockbuster): +10.000 VNĐ.
    """
    from .models import TicketPriceConfig
    
    # 1. Lấy giá gốc từ bảng cấu hình
    try:
        config = TicketPriceConfig.objects.get(format_type=showtime.format_type, seat_type=seat_type)
        price = config.price
    except TicketPriceConfig.DoesNotExist:
        # Fallback nếu chưa chạy seeding dữ liệu
        defaults = {
            '2D': {'REGULAR': 50000, 'VIP': 65000, 'COUPLE': 120000},
            '3D': {'REGULAR': 70000, 'VIP': 90000, 'COUPLE': 160000},
            'IMAX': {'REGULAR': 100000, 'VIP': 130000, 'COUPLE': 250000},
        }
        price = defaults.get(showtime.format_type, {}).get(seat_type, 50000)

    # 2. Phụ phí Giờ cao điểm (17:00 - 21:59)
    if 17 <= showtime.start_time.hour < 22:
        price += 15000
        
    # 3. Phụ phí Ngày cuối tuần (Thứ 7 & Chủ Nhật)
    if showtime.start_time.weekday() in [5, 6]:
        price += 20000
        
    # 4. Phụ phí Phim bom tấn
    if getattr(showtime.movie, 'is_blockbuster', False):
        price += 10000
        
    return price

def sort_services(services):
    """
    Sắp xếp dịch vụ theo thứ tự: 
    1. Danh mục (SET -> BAP -> NUOC)
    2. Tên cơ sở (Pepsi, Coca...)
    3. Kích thước (Nhỏ -> Vừa -> Lớn)
    """
    category_order = {'SET': 0, 'BAP': 1, 'NUOC': 2}
    size_order = {'Nhỏ': 0, 'Vừa': 1, 'Lớn': 2}

    def get_sort_key(s):
        cat_score = category_order.get(s.category, 99)
        name = s.name.lower()
        
        size_score = 99
        found_size = ""
        for size_name, score in size_order.items():
            if size_name.lower() in name:
                size_score = score
                found_size = size_name.lower()
                break
        
        # Xóa kích thước khỏi tên để nhóm các loại cùng tên (ví dụ: cùng là Pepsi)
        base_name = name.replace(found_size, "").replace("-", "").strip() if found_size else name
        
        return (cat_score, base_name, size_score)

    return sorted(services, key=get_sort_key)


logger = logging.getLogger(__name__)

def generate_ticket_qr(booking):
    """Tạo ảnh QR code nếu chưa có và trả về đường dẫn file"""
    if not booking.qr_code:
        generate_qr(booking)
    return booking.qr_code.path

def _send_ticket_email_async(booking):
    try:
        # Reload booking từ DB để lấy thông tin mới nhất (tránh race condition với IPN)
        from .models import Booking as BookingModel
        booking = BookingModel.objects.select_related('user', 'showtime__movie', 'showtime__room').get(pk=booking.id)

        # Chỉ gửi email khi booking đã được xác nhận thanh toán thành công
        if booking.status != 'CONFIRMED':
            logger.info(f"Booking {booking.id} chưa được xác nhận (status={booking.status}). Không gửi email.")
            return

        # Đảm bảo có mã QR trước khi gửi email
        if not booking.qr_code:
            generate_qr(booking)

        # Ưu tiên customer_email, fallback sang user.email
        recipient_email = booking.customer_email or (booking.user.email if booking.user else None)
        if not recipient_email:
            logger.warning(f"Booking {booking.id} không có địa chỉ email nào (customer_email={booking.customer_email}, user.email={booking.user.email if booking.user else 'N/A'}). Bỏ qua việc gửi email xác nhận.")
            return

        subject = f"🎬 Xác nhận vé xem phim — {booking.showtime.movie.title}"
        context = {
            'booking': booking,
            'showtime': booking.showtime,
            'movie': booking.showtime.movie,
        }
        html_content = render_to_string('bookings/emails/ticket_confirmation.html', context)
        text_content = strip_tags(html_content)

        email = EmailMultiAlternatives(
            subject,
            text_content,
            settings.DEFAULT_FROM_EMAIL or 'noreply@chickencinema.com',
            [recipient_email]
        )
        email.attach_alternative(html_content, "text/html")

        # Đính kèm ảnh QR Code nội tuyến (inline)
        if booking.qr_code:
            try:
                with booking.qr_code.open('rb') as f:
                    img_data = f.read()
                    msg_img = MIMEImage(img_data)
                    msg_img.add_header('Content-ID', '<qrcode>')
                    msg_img.add_header('Content-Disposition', 'inline', filename="qrcode.png")
                    email.attach(msg_img)
            except Exception as e:
                logger.error(f"Lỗi khi đính kèm QR code vào email: {e}")

        email.send()
        logger.info(f"Đã gửi email xác nhận đặt vé thành công tới {recipient_email} cho Booking {booking.id}")

        # Đánh dấu đã gửi email vào DB để tránh gửi lại
        BookingModel.objects.filter(pk=booking.id).update(email_sent=True)
    except Exception as e:
        logger.error(f"Gửi email thất bại cho Booking {booking.id}: {e}", exc_info=True)

def send_ticket_email(booking):
    """Gửi email xác nhận đặt vé (chạy dưới dạng bất đồng bộ trong Thread).
    Kiểm tra flag email_sent trong DB để tránh gửi trùng lặp."""
    # Kiểm tra flag trong DB (đáng tin cậy hơn session)
    if getattr(booking, 'email_sent', False):
        logger.info(f"Email đã được gửi trước đó cho Booking {booking.id}. Bỏ qua.")
        return
    thread = threading.Thread(target=_send_ticket_email_async, args=(booking,))
    thread.daemon = True
    thread.start()


def cleanup_expired_bookings(showtime):
    """
    Tự động quét toàn bộ Booking trạng thái PENDING quá 10 phút của suất chiếu,
    cập nhật thành CANCELLED và gửi tín hiệu seats_released qua WebSocket.
    """
    from django.utils import timezone
    from .models import Booking
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync

    expired_time = timezone.now() - timezone.timedelta(minutes=10)
    expired_bookings = Booking.objects.filter(
        showtime=showtime,
        status='PENDING',
        created_at__lt=expired_time
    )
    
    if expired_bookings.exists():
        channel_layer = get_channel_layer()
        for b in expired_bookings:
            b.status = 'CANCELLED'
            b.save()
            
            # Giải phóng ghế qua WebSocket
            if b.seats:
                seat_ids = [s.strip() for s in b.seats.split(',') if s.strip()]
                try:
                    async_to_sync(channel_layer.group_send)(
                        f"showtime_{showtime.id}",
                        {
                            "type": "seats_released",
                            "session_id": "system",
                            "seat_ids": seat_ids
                        }
                    )
                except Exception:
                    pass


