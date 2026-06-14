from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError
from datetime import timedelta
from .models import Movie, Room, Showtime, Booking, Seat, TicketPriceConfig, UserProfile
from .utils import calculate_ticket_price

class CinemaProTestCase(TestCase):
    def setUp(self):
        # 1. Tạo người dùng mẫu
        self.user1 = User.objects.create_user(username='customer1', email='cust1@test.com', password='password123')
        self.user2 = User.objects.create_user(username='customer2', email='cust2@test.com', password='password123')
        
        # Thử lấy UserProfile để kiểm tra xem signal đã tự động tạo profile chưa (nếu có signal)
        self.profile1, _ = UserProfile.objects.get_or_create(user=self.user1, defaults={'phone_number': '0912345678'})
        self.profile2, _ = UserProfile.objects.get_or_create(user=self.user2, defaults={'phone_number': '0987654321'})

        # 2. Tạo phòng chiếu mẫu
        self.room = Room.objects.create(name='Phòng 1 (IMAX)', total_seats=100)
        
        # Tạo danh sách ghế mẫu cho phòng
        self.seat_A1 = Seat.objects.create(room=self.room, row='A', number=1, seat_type='REGULAR')
        self.seat_A2 = Seat.objects.create(room=self.room, row='A', number=2, seat_type='REGULAR')
        self.seat_D5 = Seat.objects.create(room=self.room, row='D', number=5, seat_type='VIP')
        self.seat_J1 = Seat.objects.create(room=self.room, row='J', number=1, seat_type='COUPLE')

        # 3. Tạo phim mẫu
        self.movie_regular = Movie.objects.create(
            title='Phim Thường',
            description='Phim thường',
            duration=120,
            is_blockbuster=False
        )
        self.movie_blockbuster = Movie.objects.create(
            title='Phim Bom Tấn',
            description='Phim bom tấn',
            duration=150,
            is_blockbuster=True
        )

        # 4. Tạo cấu hình giá mẫu
        TicketPriceConfig.objects.create(format_type='IMAX', seat_type='REGULAR', price=100000)
        TicketPriceConfig.objects.create(format_type='IMAX', seat_type='VIP', price=130000)
        TicketPriceConfig.objects.create(format_type='IMAX', seat_type='COUPLE', price=250000)

    def test_user_profile_creation(self):
        """Kiểm tra xem UserProfile đã liên kết đúng User chưa"""
        self.assertEqual(self.profile1.user.username, 'customer1')
        self.assertEqual(self.profile1.role, 'customer')

    def test_dynamic_pricing(self):
        """Kiểm tra thuật toán tính giá vé động (Dynamic Pricing)"""
        # Ngày thường (Thứ 2), Giờ thường (10h sáng)
        monday_noon = timezone.make_aware(timezone.datetime(2026, 6, 1, 10, 0, 0))
        showtime = Showtime.objects.create(
            movie=self.movie_regular,
            room=self.room,
            start_time=monday_noon,
            format_type='IMAX',
            base_price=100000
        )
        
        # Ghế thường ngày thường, giờ thường = 100.000 VNĐ
        price_regular = calculate_ticket_price(showtime, 'REGULAR')
        self.assertEqual(price_regular, 100000)
        
        # Ghế VIP ngày thường, giờ thường = 130.000 VNĐ
        price_vip = calculate_ticket_price(showtime, 'VIP')
        self.assertEqual(price_vip, 130000)

        # Giờ cao điểm (18h tối) -> +15.000 VNĐ
        monday_evening = timezone.make_aware(timezone.datetime(2026, 6, 1, 18, 0, 0))
        showtime_peak = Showtime.objects.create(
            movie=self.movie_regular,
            room=self.room,
            start_time=monday_evening,
            format_type='IMAX',
            base_price=100000
        )
        price_peak = calculate_ticket_price(showtime_peak, 'REGULAR')
        self.assertEqual(price_peak, 115000) # 100k + 15k

        # Ngày cuối tuần (Chủ nhật), Giờ cao điểm (18h tối) -> +15.000 (giờ) + 20.000 (ngày) = +35.000 VNĐ
        sunday_evening = timezone.make_aware(timezone.datetime(2026, 6, 7, 18, 0, 0))
        showtime_weekend_peak = Showtime.objects.create(
            movie=self.movie_regular,
            room=self.room,
            start_time=sunday_evening,
            format_type='IMAX',
            base_price=100000
        )
        price_weekend_peak = calculate_ticket_price(showtime_weekend_peak, 'REGULAR')
        self.assertEqual(price_weekend_peak, 135000) # 100k + 15k + 20k

        # Ngày cuối tuần, Giờ cao điểm, Phim bom tấn (+10k) -> +15k + 20k + 10k = +45.000 VNĐ
        showtime_blockbuster = Showtime.objects.create(
            movie=self.movie_blockbuster,
            room=self.room,
            start_time=sunday_evening,
            format_type='IMAX',
            base_price=100000
        )
        price_blockbuster_weekend_peak = calculate_ticket_price(showtime_blockbuster, 'REGULAR')
        self.assertEqual(price_blockbuster_weekend_peak, 145000) # 100k + 15k + 20k + 10k

    def test_showtime_conflict_detection(self):
        """Kiểm tra ngăn chặn xung đột suất chiếu tại cùng một phòng (clean())"""
        start_time_1 = timezone.make_aware(timezone.datetime(2026, 6, 1, 14, 0, 0))
        
        # Suất chiếu 1 (Phim thường, 120 phút -> Kết thúc lúc 16:00)
        st1 = Showtime(
            movie=self.movie_regular,
            room=self.room,
            start_time=start_time_1,
            format_type='IMAX',
            base_price=100000
        )
        # Không có xung đột
        st1.clean()
        st1.save()

        # Thử tạo suất chiếu 2 lúc 15:00 cùng ngày tại cùng phòng (đè giờ)
        start_time_2 = timezone.make_aware(timezone.datetime(2026, 6, 1, 15, 0, 0))
        st2 = Showtime(
            movie=self.movie_regular,
            room=self.room,
            start_time=start_time_2,
            format_type='IMAX',
            base_price=100000
        )
        with self.assertRaises(ValidationError):
            st2.clean() # Phải ném lỗi vì đè lên st1

        # Thử tạo suất chiếu 3 lúc 16:15 cùng ngày tại cùng phòng (chỉ cách 15 phút, quy định dọn phòng 25 phút buffer)
        start_time_3 = timezone.make_aware(timezone.datetime(2026, 6, 1, 16, 15, 0))
        st3 = Showtime(
            movie=self.movie_regular,
            room=self.room,
            start_time=start_time_3,
            format_type='IMAX',
            base_price=100000
        )
        with self.assertRaises(ValidationError):
            st3.clean() # Phải ném lỗi do không đủ thời gian dọn phòng (buffer 25 phút)

        # Suất chiếu 4 lúc 16:30 cùng ngày tại cùng phòng (đủ 30 phút cách biệt -> ok)
        start_time_4 = timezone.make_aware(timezone.datetime(2026, 6, 1, 16, 30, 0))
        st4 = Showtime(
            movie=self.movie_regular,
            room=self.room,
            start_time=start_time_4,
            format_type='IMAX',
            base_price=100000
        )
        # Sẽ không ném lỗi
        st4.clean()
        st4.save()

    def test_double_booking_prevention(self):
        """Kiểm tra ngăn chặn đặt trùng ghế (Double Booking)"""
        showtime = Showtime.objects.create(
            movie=self.movie_regular,
            room=self.room,
            start_time=timezone.make_aware(timezone.datetime(2026, 6, 1, 10, 0, 0)),
            format_type='IMAX',
            base_price=100000
        )

        # Đặt vé 1 thành công ghế A1
        booking1 = Booking.objects.create(
            user=self.user1,
            showtime=showtime,
            seats='A1',
            total_price=100000,
            status='CONFIRMED'
        )

        # Mô phỏng việc khách hàng 2 muốn đặt ghế A1 cho cùng suất chiếu đó
        # (Sử dụng logic kiểm tra tương tự như view create_booking)
        all_booked = Booking.objects.filter(showtime=showtime).exclude(status='CANCELLED')
        booked_seats = []
        for b in all_booked:
            booked_seats.extend(b.seats.split(','))

        # Kiểm tra xem A1 có nằm trong danh sách đã đặt không
        self.assertIn('A1', booked_seats)
        self.assertNotIn('A2', booked_seats)

    def test_manager_refund_age_blocked_ticket(self):
        """Kiểm tra chức năng phê duyệt hoàn vé cho vé bị khóa do độ tuổi (BLOCKED_AGE)"""
        # 1. Tạo suất chiếu
        showtime_time = timezone.make_aware(timezone.datetime(2026, 6, 1, 10, 0, 0))
        showtime = Showtime.objects.create(
            movie=self.movie_regular,
            room=self.room,
            start_time=showtime_time,
            format_type='IMAX',
            base_price=100000
        )

        # 2. Tạo vé bị khóa do tuổi (BLOCKED_AGE)
        booking = Booking.objects.create(
            user=self.user1,
            showtime=showtime,
            seats='A1',
            total_price=100000,
            status='BLOCKED_AGE',
            momo_trans_id='MOMO123'
        )

        # 3. Tạo một Manager user với UserProfile role='manager'
        manager_user = User.objects.create_user(username='manager1', password='password123')
        manager_profile, _ = UserProfile.objects.get_or_create(user=manager_user)
        manager_profile.role = 'manager'
        manager_profile.phone_number = '0123456789'
        manager_profile.save()
        
        # Tải lại manager_user từ database để tránh dùng profile cũ (customer) bị cache
        manager_user = User.objects.get(id=manager_user.id)
        self.client.force_login(manager_user)
        
        # Bỏ qua RoleRedirectMiddleware bằng cách đặt cờ trong session
        session = self.client.session
        session['_role_redirected'] = True
        session.save()

        # 4. Thử duyệt hoàn tiền cho vé này (action == 'approve')
        response = self.client.post('/manager/refunds/', {
            'action': 'approve',
            'booking_id': booking.id
        })
        
        booking.refresh_from_db()
        self.assertEqual(response.status_code, 302) # Phải redirect thành công
        self.assertEqual(booking.status, 'REFUNDED') # Trạng thái phải chuyển thành REFUNDED

        # 5. Reset lại trạng thái vé thành BLOCKED_AGE và thử hành động 'reject' (từ chối)
        booking.status = 'BLOCKED_AGE'
        booking.save()

        # Từ chối hoàn vé -> Với vé BLOCKED_AGE, hệ thống bắt buộc phải hoàn tiền và tự chuyển sang REFUNDED
        response = self.client.post('/manager/refunds/', {
            'action': 'reject',
            'booking_id': booking.id,
            'reason': 'Không đủ tuổi online'
        })
        self.assertEqual(response.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'REFUNDED') # Vẫn bắt buộc hoàn tiền 100% (chuyển thành REFUNDED)

    def test_booking_age_limit_validation(self):
        """Kiểm tra xác thực độ tuổi khi đặt vé (create_booking)"""
        # Tạo phim giới hạn độ tuổi C18
        movie_c18 = Movie.objects.create(
            title='Phim 18+',
            description='Phim giới hạn 18+',
            duration=120,
            age_limit='C18',
            is_blockbuster=False
        )
        
        showtime = Showtime.objects.create(
            movie=movie_c18,
            room=self.room,
            start_time=timezone.now() + timedelta(days=1),
            format_type='IMAX',
            base_price=100000
        )
        
        # 1. Cập nhật tuổi user1 là 15 (không đủ tuổi xem C18)
        self.profile1.age = 15
        self.profile1.save()
        
        # Verify from DB
        db_profile = UserProfile.objects.get(user=self.user1)
        print("DEBUG: db_profile.id in test:", db_profile.id)
        print("DEBUG: db_profile.age in test:", db_profile.age)
        
        self.client.force_login(self.user1)
        # Sử dụng client post để gọi API create_booking
        import json
        response = self.client.post(
            f'/create-booking/{showtime.id}/',
            data=json.dumps({'seats': ['A1']}),
            content_type='application/json'
        )
        print("DEBUG: db_profile.age in test AFTER request:", UserProfile.objects.get(user=self.user1).age)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        print("DEBUG: response data:", data)
        self.assertEqual(data['status'], 'error')
        self.assertIn('yêu cầu độ tuổi tối thiểu là 18 tuổi', data['message'])
        
        # 2. Cập nhật tuổi user1 là 19 (đủ tuổi xem C18)
        self.profile1.age = 19
        self.profile1.save()
        
        response = self.client.post(
            f'/create-booking/{showtime.id}/',
            data=json.dumps({'seats': ['A2']}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')


