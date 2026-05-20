document.addEventListener('DOMContentLoaded', () => {
    // Read config from page data element
    const configEl = document.getElementById('seat-map-config');
    if (!configEl) return;
    
    const showtimeId = configEl.getAttribute('data-showtime-id');
    const createBookingUrl = configEl.getAttribute('data-create-booking-url');
    const csrfToken = configEl.getAttribute('data-csrf-token');
    const isUserAuthenticated = configEl.getAttribute('data-user-authenticated') === 'true';

    let selectedSeats = [];
    let totalPrice = 0;

    // Attach toggleSeat to global scope if it's called via inline onclick, 
    // or better, use event delegation
    window.toggleSeat = function(id) {
        const el = document.getElementById(id);
        if (!el || el.classList.contains('booked')) return;

        const price = parseFloat(el.getAttribute('data-price'));

        if (selectedSeats.includes(id)) {
            selectedSeats = selectedSeats.filter(s => s !== id);
            el.classList.remove('selected');
            totalPrice -= price;
        } else {
            if (selectedSeats.length >= 8) {
                showAlertModal("Giới hạn chọn ghế", "Bạn chỉ được chọn tối đa 8 ghế cho mỗi lần đặt.");
                return;
            }
            selectedSeats.push(id);
            el.classList.add('selected');
            totalPrice += price;
        }
        document.getElementById('total-price').innerText = totalPrice.toLocaleString('vi-VN') + 'Đ';
    };

    window.showAlertModal = function(title = "Opps! Vui lòng chọn ghế", message = "Bạn cần chọn ít nhất một vị trí ghế ngồi để có thể tiến hành bước tiếp theo.") {
        const modal = document.getElementById('alert-modal');
        modal.querySelector('h3').innerText = title;
        modal.querySelector('p').innerText = message;
        modal.classList.add('active');
    };

    window.closeAlertModal = function() {
        document.getElementById('alert-modal').classList.remove('active');
    };

    window.submitBooking = function() {
        if (!isUserAuthenticated) {
            if (typeof openAuthModal === 'function') {
                openAuthModal('login');
            } else {
                alert("Vui lòng đăng nhập để tiến tới thanh toán!");
                window.location.href = "/login/?next=" + window.location.pathname;
            }
            return;
        }

        if (selectedSeats.length === 0) return showAlertModal();

        fetch(createBookingUrl, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrfToken
            },
            body: JSON.stringify({ seats: selectedSeats })
        })
        .then(res => res.json())
        .then(data => {
            if (data.status === "success") {
                window.location.href = data.next_url;
            } else {
                alert("Lỗi: " + data.message);
            }
        })
        .catch(err => alert("Lỗi kết nối: " + err));
    };
});
