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

    // Generate unique session ID for connection instance (remains same during page reload/session)
    let sessionId = sessionStorage.getItem('seat_map_session_id');
    if (!sessionId) {
        sessionId = Math.random().toString(36).substring(2, 15) + Math.random().toString(36).substring(2, 15);
        sessionStorage.setItem('seat_map_session_id', sessionId);
    }

    // Connect to WebSocket Server
    let ws;
    let reconnectTimeout = null;

    function connectWebSocket() {
        const wsScheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
        const wsUrl = `${wsScheme}://${window.location.host}/ws/seats/${showtimeId}/?session_id=${sessionId}`;
        
        console.log(`Connecting to WebSocket: ${wsUrl}`);
        ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            console.log("WebSocket connected successfully!");
            if (reconnectTimeout) {
                clearTimeout(reconnectTimeout);
                reconnectTimeout = null;
            }
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                console.log("WS Received:", data);
                
                if (data.type === 'init_state') {
                    // Reset all currently held seats
                    document.querySelectorAll('.seat.held').forEach(el => el.classList.remove('held'));
                    // Mark seats held by others
                    data.held_seats.forEach(seatId => {
                        const el = document.getElementById(seatId);
                        if (el && !el.classList.contains('booked')) {
                            el.classList.add('held');
                        }
                    });
                } else if (data.type === 'seat_held') {
                    const el = document.getElementById(data.seat_id);
                    if (el && !el.classList.contains('booked')) {
                        el.classList.add('held');
                        // Race condition: if current user had selected it, force deselect it
                        if (selectedSeats.includes(data.seat_id)) {
                            selectedSeats = selectedSeats.filter(s => s !== data.seat_id);
                            el.classList.remove('selected');
                            const price = parseFloat(el.getAttribute('data-price'));
                            totalPrice -= price;
                            document.getElementById('total-price').innerText = totalPrice.toLocaleString('vi-VN') + 'Đ';
                            showAlertModal("Ghế bị giữ", `Ghế ${data.seat_id} vừa được một người khác chọn mất.`);
                        }
                    }
                } else if (data.type === 'seat_released') {
                    const el = document.getElementById(data.seat_id);
                    if (el) {
                        el.classList.remove('held');
                    }
                } else if (data.type === 'seats_released') {
                    data.seat_ids.forEach(seatId => {
                        const el = document.getElementById(seatId);
                        if (el) {
                            el.classList.remove('held');
                        }
                    });
                } else if (data.type === 'seats_booked') {
                    data.seat_ids.forEach(seatId => {
                        const el = document.getElementById(seatId);
                        if (el) {
                            el.classList.remove('held');
                            el.classList.remove('selected');
                            el.classList.add('booked');
                            
                            // If user selected this seat, deselect it and update price
                            if (selectedSeats.includes(seatId)) {
                                selectedSeats = selectedSeats.filter(s => s !== seatId);
                                const price = parseFloat(el.getAttribute('data-price'));
                                totalPrice -= price;
                                document.getElementById('total-price').innerText = totalPrice.toLocaleString('vi-VN') + 'Đ';
                                showAlertModal("Ghế đã thanh toán", `Ghế ${seatId} vừa được mua thành công bởi người khác.`);
                            }
                        }
                    });
                } else if (data.type === 'error') {
                    showAlertModal("Thông báo", data.message);
                }
            } catch (err) {
                console.error("Error parsing WS message:", err);
            }
        };

        ws.onclose = (e) => {
            console.log("WebSocket disconnected. Reconnecting in 3s...", e.reason);
            // Avoid scheduling multiple reconnects
            if (!reconnectTimeout) {
                reconnectTimeout = setTimeout(() => {
                    reconnectTimeout = null;
                    connectWebSocket();
                }, 3000);
            }
        };

        ws.onerror = (err) => {
            console.error("WebSocket encountered an error:", err);
            ws.close();
        };
    }

    connectWebSocket();

    // Toggle seat status
    window.toggleSeat = function(id) {
        // Verify socket is open
        if (!ws || ws.readyState !== WebSocket.OPEN) {
            showAlertModal("Lỗi kết nối", "Đang mất kết nối với hệ thống thời gian thực. Vui lòng đợi trong giây lát để hệ thống kết nối lại.");
            return;
        }

        const el = document.getElementById(id);
        if (!el || el.classList.contains('booked') || el.classList.contains('held')) return;

        const price = parseFloat(el.getAttribute('data-price'));

        if (selectedSeats.includes(id)) {
            // Send deselect event
            ws.send(JSON.stringify({ action: 'deselect', seat_id: id }));
            
            selectedSeats = selectedSeats.filter(s => s !== id);
            el.classList.remove('selected');
            totalPrice -= price;
        } else {
            if (selectedSeats.length >= 8) {
                showAlertModal("Giới hạn chọn ghế", "Bạn chỉ được chọn tối đa 8 ghế cho mỗi lần đặt.");
                return;
            }
            // Send select event
            ws.send(JSON.stringify({ action: 'select', seat_id: id }));
            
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
