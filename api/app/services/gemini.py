import httpx
import google.generativeai as genai
from app.config import settings

genai.configure(api_key=settings.gemini_api_key)

_pro = genai.GenerativeModel("gemini-1.5-pro")
_flash = genai.GenerativeModel("gemini-1.5-flash")


async def _download_image(url: str) -> bytes:
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        return resp.content


async def generate_workout_plan(client_name: str, goal: str, last_week_summary: str, latest_measurements: str) -> str:
    prompt = (
        f"Bạn là chuyên gia PT. Khách hàng: {client_name}, mục tiêu: {goal}.\n"
        f"Dữ liệu tuần vừa rồi: {last_week_summary}\n"
        f"Số đo mới nhất: {latest_measurements}\n"
        "Hãy lên giáo án 7 ngày và kế hoạch dinh dưỡng phù hợp. "
        "Định dạng rõ ràng, dễ đọc trên Zalo."
    )
    response = await _pro.generate_content_async(prompt)
    return response.text


async def generate_workout_plan_from_photo(
    image_url: str,
    client_name: str,
    goal: str,
    personality: str,
    week_messages: str,
    latest_measurements: str,
) -> str:
    """Sinh giáo án tuần dựa trên ảnh tờ tập PT gửi + lịch sử tuần."""
    prompt = (
        f"Bạn là chuyên gia PT. Khách hàng: {client_name}, mục tiêu: {goal}.\n"
        f"Tính cách khách: {personality}\n"
        f"Tóm tắt các tin nhắn trên nhóm tuần này: {week_messages}\n"
        f"Số đo mới nhất: {latest_measurements}\n"
        "Ảnh đính kèm là tờ tập thực tế của khách tuần này.\n"
        "Dựa vào toàn bộ thông tin, hãy:\n"
        "1. Nhận xét ngắn về tuần vừa rồi\n"
        "2. Lên giáo án 7 ngày cho tuần tới\n"
        "3. Kế hoạch dinh dưỡng phù hợp\n"
        "Định dạng rõ ràng, dễ đọc trên Zalo, tone phù hợp tính cách khách."
    )
    image_bytes = await _download_image(image_url)
    image_part = {"mime_type": "image/jpeg", "data": image_bytes}
    response = await _pro.generate_content_async([prompt, image_part])
    return response.text


async def analyze_inbody_photo(image_url: str, client_name: str) -> dict:
    """Đọc ảnh inbody → trích xuất số đo và nhận xét."""
    prompt = (
        f"Đây là ảnh kết quả đo inbody của khách {client_name}.\n"
        "Hãy trích xuất các chỉ số: cân nặng (kg), % mỡ cơ thể, khối lượng cơ (kg), BMI nếu có.\n"
        "Sau đó nhận xét ngắn gọn về tiến độ và lời khuyên.\n"
        "Trả lời theo định dạng:\n"
        "WEIGHT: <số>\nFAT_PCT: <số>\nMUSCLE_KG: <số>\nBMI: <số>\nNHẬN XÉT: <text>"
    )
    image_bytes = await _download_image(image_url)
    image_part = {"mime_type": "image/jpeg", "data": image_bytes}
    response = await _pro.generate_content_async([prompt, image_part])
    text = response.text

    result: dict = {"raw": text, "comment": ""}
    for line in text.splitlines():
        if line.startswith("WEIGHT:"):
            try: result["weight_kg"] = float(line.split(":")[1].strip())
            except: pass
        elif line.startswith("FAT_PCT:"):
            try: result["fat_pct"] = float(line.split(":")[1].strip())
            except: pass
        elif line.startswith("MUSCLE_KG:"):
            try: result["muscle_kg"] = float(line.split(":")[1].strip())
            except: pass
        elif line.startswith("BMI:"):
            try: result["bmi"] = float(line.split(":")[1].strip())
            except: pass
        elif line.startswith("NHẬN XÉT:"):
            result["comment"] = line.split(":", 1)[1].strip()
    return result


async def analyze_meal_image(image_url: str, meal_history: str, client_name: str, personality: str) -> str:
    prompt = (
        f"Phân tích bữa ăn trong ảnh cho khách {client_name}.\n"
        f"Lịch sử ăn uống tuần: {meal_history}\n"
        "Nhận xét dinh dưỡng ngắn gọn và lời động viên cá nhân hoá. "
        "Tone phù hợp với tính cách: " + personality
    )
    image_bytes = await _download_image(image_url)
    image_part = {"mime_type": "image/jpeg", "data": image_bytes}
    response = await _pro.generate_content_async([prompt, image_part])
    return response.text


async def suggest_pt_reply(
    client_name: str,
    personality: str,
    psychological_state: str,
    unanswered_message: str,
    context_messages: str,
) -> str:
    """Gợi ý cách PT trả lời tin nhắn chưa được phản hồi."""
    prompt = (
        f"Bạn hỗ trợ PT viết tin nhắn cho khách {client_name}.\n"
        f"Tính cách khách: {personality}. Trạng thái tâm lý: {psychological_state}\n"
        f"Ngữ cảnh cuộc trò chuyện gần đây:\n{context_messages}\n\n"
        f"Tin nhắn chưa được PT trả lời: \"{unanswered_message}\"\n\n"
        "Gợi ý 2 cách trả lời ngắn gọn, tự nhiên, phù hợp tính cách khách. "
        "Đánh số 1. và 2. Không giải thích thêm."
    )
    response = await _flash.generate_content_async(prompt)
    return response.text


async def analyze_conversation(
    conversation_text: str,
    client_name: str,
    current_personality: str,
    current_state: str,
) -> dict:
    """Phân tích lịch sử hội thoại tuần → cập nhật tính cách và trạng thái tâm lý."""
    prompt = (
        f"Phân tích lịch sử trò chuyện tuần này của khách {client_name} trên nhóm Zalo.\n"
        f"Tính cách hiện tại đã biết: {current_personality}\n"
        f"Trạng thái tâm lý hiện tại: {current_state}\n\n"
        f"Nội dung hội thoại:\n{conversation_text}\n\n"
        "Hãy cập nhật nhận định về:\n"
        "TÍNH CÁCH: <mô tả ngắn phong cách giao tiếp, thói quen>\n"
        "TRẠNG THÁI: <tâm lý hiện tại: tích cực/tiêu cực/lo lắng/hào hứng...>\n"
        "TÓM TẮT TUẦN: <điểm nổi bật trong tuần này>"
    )
    response = await _flash.generate_content_async(prompt)
    text = response.text
    result = {"personality": current_personality, "psychological_state": current_state, "week_summary": ""}
    for line in text.splitlines():
        if line.startswith("TÍNH CÁCH:"):
            result["personality"] = line.split(":", 1)[1].strip()
        elif line.startswith("TRẠNG THÁI:"):
            result["psychological_state"] = line.split(":", 1)[1].strip()
        elif line.startswith("TÓM TẮT TUẦN:"):
            result["week_summary"] = line.split(":", 1)[1].strip()
    return result


async def generate_care_messages(client_name: str, personality: str, psychological_state: str, streak: int) -> str:
    prompt = (
        f"Tạo 2-3 kịch bản tin nhắn chăm sóc ngắn cho khách {client_name}.\n"
        f"Tính cách: {personality}. Trạng thái tâm lý: {psychological_state}. "
        f"Streak tập: {streak} ngày liên tiếp.\n"
        "Mỗi kịch bản trên 1 dòng riêng, ngắn gọn, tự nhiên như PT nhắn tay."
    )
    response = await _flash.generate_content_async(prompt)
    return response.text
