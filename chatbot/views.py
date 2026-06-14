import os
import json
import logging
import traceback

from google import genai
from google.genai import types
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.cache import cache
from django.utils import timezone
from dotenv import load_dotenv

from bookings.models import Movie, Showtime, Booking, Review

# Load environment variables
load_dotenv()

# Logger để ghi lỗi thay vì crash toàn bộ
logger = logging.getLogger(__name__)

# Configure Gemini Client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Danh sách model theo thứ tự ưu tiên: nếu model trước hết quota → tự động thử model tiếp theo
MODEL_PRIORITY = [
    "gemini-2.5-flash",       # Ưu tiên 1: nhanh, thông minh
    "gemini-2.0-flash-lite",  # Ưu tiên 2: nhẹ hơn, quota riêng
    "gemini-2.5-flash-lite",  # Ưu tiên 3: bản lite của 2.5
]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PHẦN 1: LẤY DỮ LIỆU PHIM (có cache 5 phút)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def _get_movie_data():
    """Lấy toàn bộ thông tin phim hoạt động trong vòng 30 ngày qua hoặc sắp chiếu, cache 5 phút để giảm query DB."""
    CACHE_KEY = "chatbot_movie_data"
    cached = cache.get(CACHE_KEY)
    if cached:
        return cached

    try:
        from django.db.models import Q
        now = timezone.now()
        one_month_ago = now - timezone.timedelta(days=30)
        one_month_ago_date = one_month_ago.date()

        # Lọc lấy các phim: có suất chiếu từ 30 ngày trước đến tương lai, hoặc phim mới/sắp ra mắt từ 30 ngày trước đến tương lai
        movies = Movie.objects.filter(
            Q(showtime__start_time__gte=one_month_ago) |
            Q(release_date__gte=one_month_ago_date)
        ).prefetch_related("genres").distinct()

        lines = []
        for i, m in enumerate(movies, 1):
            genres = ", ".join(g.name for g in m.genres.all()) or "Chưa phân loại"
            desc = (m.description or "")[:100].strip()
            if len(m.description or "") > 100:
                desc += "..."
            lines.append(
                f"Phim {i}: {m.title}\n"
                f"  - Thể loại: {genres}\n"
                f"  - Đạo diễn: {m.director or 'Chưa cập nhật'}\n"
                f"  - Diễn viên: {m.cast or 'Chưa cập nhật'}\n"
                f"  - Mô tả: {desc}\n"
                f"  - Giới hạn tuổi: {m.age_limit}\n"
                f"  - Thời lượng: {m.duration} phút\n"
                f"  - Điểm đánh giá: {m.vote_average}/5\n"
                f"  - ID: {m.id}"
            )
        result = "\n\n".join(lines) if lines else "Hiện chưa có phim nào."
        cache.set(CACHE_KEY, result, 60 * 5)
        return result
    except Exception as e:
        logger.error(f"[Chatbot] Lỗi khi lấy danh sách phim: {e}")
        return "Không thể tải danh sách phim lúc này."


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PHẦN 2: LẤY LỊCH CHIẾU HÔM NAY + NGÀY MAI
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def _get_showtime_data():
    """Lấy lịch chiếu hôm nay và ngày mai, cache 5 phút."""
    CACHE_KEY = "chatbot_showtime_data"
    cached = cache.get(CACHE_KEY)
    if cached:
        return cached

    try:
        today = timezone.now().date()
        tomorrow = today + timezone.timedelta(days=1)

        showtimes = (
            Showtime.objects
            .filter(start_time__date__in=[today, tomorrow])
            .select_related("movie", "room")
            .order_by("start_time")
        )

        by_movie = {}
        for st in showtimes:
            key = st.movie.title
            if key not in by_movie:
                by_movie[key] = []
            date_label = "Hôm nay" if st.start_time.date() == today else "Ngày mai"
            price_str = f"{int(st.base_price):,}đ".replace(",", ".")
            by_movie[key].append(
                f"{date_label} {st.start_time.strftime('%H:%M')} tại {st.room.name} "
                f"({st.format_type}) - Giá: {price_str}"
            )

        lines = []
        for movie_title, slots in by_movie.items():
            lines.append(f"• {movie_title}:\n  " + "\n  ".join(slots))

        result = "\n\n".join(lines) if lines else "Hiện chưa có lịch chiếu."
        cache.set(CACHE_KEY, result, 60 * 5)
        return result
    except Exception as e:
        logger.error(f"[Chatbot] Lỗi khi lấy lịch chiếu: {e}")
        return "Không thể tải lịch chiếu lúc này."


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PHẦN 3: LẤY LỊCH SỬ NGƯỜI DÙNG (nếu đăng nhập)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def _get_user_context(user):
    """Lấy phim đã xem + thể loại yêu thích dựa trên lịch sử booking & review."""
    if not user or not user.is_authenticated:
        return ""
    try:
        # Phim đã xem qua booking
        booked_movies = (
            Booking.objects
            .filter(user=user, status="CONFIRMED")
            .select_related("showtime__movie")
            .order_by("-created_at")[:10]
        )
        watched = list({b.showtime.movie.title for b in booked_movies})

        # Thể loại yêu thích qua review cao sao (4-5 sao)
        fav_reviews = (
            Review.objects
            .filter(user=user, rating__gte=4)
            .prefetch_related("movie__genres")
            .order_by("-created_at")[:20]
        )
        fav_genres = set()
        for r in fav_reviews:
            for g in r.movie.genres.all():
                fav_genres.add(g.name)

        parts = []
        if watched:
            parts.append(f"Phim đã xem: {', '.join(watched)}")
        if fav_genres:
            parts.append(f"Thể loại yêu thích: {', '.join(fav_genres)}")

        return "\n".join(parts) if parts else ""
    except Exception as e:
        logger.error(f"[Chatbot] Lỗi khi lấy dữ liệu user: {e}")
        return ""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PHẦN 4: XÂY DỰNG SYSTEM INSTRUCTION ĐẦY ĐỦ
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def _build_system_instruction(movie_data, showtime_data, user_context):
    user_section = f"\nTHÔNG TIN KHÁCH HÀNG:\n{user_context}" if user_context else ""

    return f"""Bạn là trợ lý AI của rạp chiếu phim ChickenCinema tại Việt Nam.

NHIỆM VỤ:
- Tư vấn phim phù hợp với sở thích, độ tuổi, tâm trạng của khách hàng
- Trả lời câu hỏi về lịch chiếu, giá vé, phòng chiếu
- Gợi ý phim theo thể loại, tâm trạng, độ tuổi dựa trên dữ liệu thực có
- Khuyến khích khách đặt vé trực tuyến để có chỗ ngồi tốt nhất

PHONG CÁCH:
- Trả lời ngắn gọn (2-5 câu), thân thiện, nhiệt tình
- Dùng emoji phù hợp (🎬 🍿 ✨ 😊) nhưng không lạm dụng
- Khi gợi ý phim: nêu rõ TÊN PHIM + lý do phù hợp + giờ chiếu (nếu có)
- Luôn kết thúc bằng câu hỏi mở thân thiện

GIỚI HẠN:
- CHỈ tư vấn về phim và dịch vụ rạp ChickenCinema
- Nếu hỏi ngoài phạm vi (thời tiết, toán học, chính trị...): trả lời "Mình chỉ tư vấn về phim thôi bạn nhé! Bạn muốn xem phim gì hôm nay? 🎬"
- KHÔNG bịa đặt thông tin: nếu không có lịch chiếu → nói thật

ĐỊNH DẠNG TRẢ LỜI KHI GỢI Ý PHIM:
Khi khách hỏi gợi ý phim, hãy trả về JSON theo định dạng sau (KHÔNG có markdown code block):
{{"text": "Câu giới thiệu ngắn gọn của bạn", "movies": [{{"id": 1, "title": "Tên phim"}}]}}

Nếu không cần gợi ý phim cụ thể (hỏi lịch chiếu, hỏi giá, hỏi thông tin khác), trả về text bình thường.

DANH SÁCH PHIM HIỆN CÓ:
{movie_data}

LỊCH CHIẾU HÔM NAY & NGÀY MAI:
{showtime_data}
{user_section}"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PHẦN 5: PARSE RESPONSE TỪ GEMINI
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def _extract_json_object(text):
    """
    Tìm và trích xuất JSON object đầu tiên trong text bằng cách đếm ngoặc nhọn.
    Xử lý được JSON lồng nhau (mảng movies chứa objects {}).
    Trả về (json_string, end_index) hoặc (None, -1) nếu không tìm thấy.
    """
    start = text.find('{')
    if start == -1:
        return None, -1

    depth = 0
    in_string = False
    escape_next = False

    for i, char in enumerate(text[start:], start):
        if escape_next:
            escape_next = False
            continue
        if char == '\\' and in_string:
            escape_next = True
            continue
        if char == '"':
            in_string = not in_string
        if not in_string:
            if char == '{':
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0:
                    return text[start:i + 1], i + 1
    return None, -1


def _parse_response(raw_text):
    """
    Thử parse JSON từ response Gemini.
    Xử lý nhiều trường hợp:
    - JSON thuần
    - JSON bọc trong markdown code block
    - JSON lẫn với text thừa trước/sau (model đôi khi trả về cả 2)
    - JSON lồng nhau (movies array chứa objects)
    Nếu không phải JSON → trả về text thuần (không crash).
    """
    import re

    cleaned = raw_text.strip()

    # ── Bước 1: Thử bóc JSON từ markdown code block (```json ... ```) ──
    md_match = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", cleaned)
    if md_match:
        cleaned = md_match.group(1).strip()

    # ── Bước 2: Thử parse thẳng toàn bộ text ──
    try:
        data = json.loads(cleaned)
        if "text" in data:
            return {
                "response": data.get("text", ""),
                "movies": data.get("movies", []),
                "status": "success"
            }
    except (json.JSONDecodeError, TypeError):
        pass

    # ── Bước 3: Tìm JSON object bằng đếm ngoặc (xử lý JSON lồng nhau + text thừa) ──
    json_str, end_idx = _extract_json_object(cleaned)
    if json_str:
        try:
            data = json.loads(json_str)
            if "text" in data:
                # Ghép thêm phần text thừa sau JSON (nếu có) vào cuối response
                extra_text = cleaned[end_idx:].strip()
                response_text = data.get("text", "")
                if extra_text:
                    response_text = response_text.rstrip() + "\n\n" + extra_text
                return {
                    "response": response_text,
                    "movies": data.get("movies", []),
                    "status": "success"
                }
        except (json.JSONDecodeError, TypeError):
            pass

    # Fallback: trả về text thuần, không có gợi ý phim
    return {"response": raw_text, "movies": [], "status": "success"}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT CHÍNH
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
@csrf_exempt
def chat_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request"}, status=400)

    try:
        data = json.loads(request.body)
        user_message = data.get("message", "").strip()
        history_data = data.get("history", [])

        if not user_message:
            return JsonResponse({"error": "Tin nhắn trống"}, status=400)

        # ── Chuẩn hóa lịch sử hội thoại (chỉ giữ 3 lượt gần nhất = 6 messages) ──
        MAX_HISTORY_TURNS = 5
        recent_history = history_data[-(MAX_HISTORY_TURNS * 2):]  # mỗi lượt = 1 user + 1 model
        formatted_history = []
        for h in recent_history:
            role = "user" if h["role"] == "user" else "model"
            parts = h.get("parts", [])
            if parts:
                text = parts[0] if isinstance(parts[0], str) else parts[0].get("text", "")
                if text:
                    formatted_history.append(types.Content(role=role, parts=[types.Part(text=text)]))

        # ── Thu thập dữ liệu ngữ cảnh ──
        movie_data = _get_movie_data()
        showtime_data = _get_showtime_data()
        user_context = _get_user_context(request.user if hasattr(request, 'user') else None)

        # ── Xây dựng system instruction ──
        system_instruction = _build_system_instruction(movie_data, showtime_data, user_context)

        # ── Xây dựng nội dung gửi đến Gemini ──
        full_message = f"{system_instruction}\n\n---\nKhách hàng: {user_message}"
        contents = formatted_history + [types.Content(role="user", parts=[types.Part(text=full_message)])]

        # ── Gọi Gemini API với cơ chế thử nhiều model ──
        response = None
        last_error = None

        def _is_quota_error(err_msg):
            el = err_msg.lower()
            return ("429" in err_msg or "quota" in el or "resource_exhausted" in el or
                    "503" in err_msg or "unavailable" in el)

        for model_name in MODEL_PRIORITY:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents
                )
                logger.info(f"[Chatbot] Dùng model: {model_name}")
                break  # Thành công → thoát vòng lặp
            except Exception as e:
                last_error = e
                error_msg = str(e)
                if _is_quota_error(error_msg):
                    logger.warning(f"[Chatbot] Model {model_name} hết quota, thử model tiếp theo...")
                    continue  # Thử model tiếp theo
                else:
                    # Lỗi khác (không phải quota) → báo lỗi luôn
                    logger.error(f"[Chatbot] Lỗi kỹ thuật tại {model_name}: {error_msg}")
                    return JsonResponse({
                        "response": "Xin lỗi, mình gặp chút sự cố kỹ thuật. Bạn thử lại sau nhé! 🎞️",
                        "movies": [],
                        "status": "success"
                    })

        if response is None:
            # Tất cả model đều hết quota
            logger.error(f"[Chatbot] Tất cả model đều hết quota: {last_error}")
            return JsonResponse({
                "response": "Hệ thống AI đang bận, bạn thử lại sau vài phút nhé! 😊 Trong lúc chờ, bạn có thể xem lịch chiếu trực tiếp trên trang web.",
                "movies": [],
                "status": "success"
            })

        # ── Parse và trả về kết quả ──
        return JsonResponse(_parse_response(response.text))

    except Exception as e:
        logger.error("[Chatbot] Lỗi không xác định:")
        logger.error(traceback.format_exc())
        return JsonResponse({"error": str(e), "status": "error"}, status=500)
