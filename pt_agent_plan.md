# Kế hoạch triển khai PT Agent – Zalo

## Tổng quan hệ thống

Hệ thống agent quản lý PT và khách hàng qua Zalo cá nhân (unofficial API), tích hợp Gemini AI để tự động hoá chăm sóc, sinh giáo án, và báo cáo hằng ngày cho chủ trung tâm.

**Stack công nghệ:**
- Backend: Python
- Zalo: `zlapi` (unofficial API)
- AI: Google Gemini API (`gemini-1.5-pro` / `gemini-1.5-flash`)
- Database: PostgreSQL
- Báo cáo: `openpyxl` xuất Excel
- Scheduler: `APScheduler` hoặc `cron`

---

## Kiến trúc hệ thống

```
Zalo Groups (mỗi khách 1 nhóm)
        │
        ▼
  Event Router          ← Phân loại tin nhắn / media
   ┌────┴────┐
   │         │
Media    Data        Chat        Checklist
Handler  Collector   Handler     Bot
   │         │         │         │
   └─────────┴─────────┴─────────┘
                   │
            Gemini AI Core  ↔  Database / Storage
                   │
            Task Scheduler  (cron: sáng · tối · hằng tuần)
              ┌────┴────┐
              │         │
        Excel Report   Zalo Message Sender
              │         │
        Chủ trung tâm  Zalo Groups ↑
```

---

## Giai đoạn 1 — Nền tảng kết nối Zalo (tuần 1–2)

**Mục tiêu:** Bot có thể lắng nghe và gửi tin nhắn vào nhóm Zalo thành công.

### Việc cần làm:
- Cài đặt và cấu hình thư viện `zlapi` (unofficial Zalo API)
- Lắng nghe sự kiện nhóm: tin nhắn text, ảnh, video từ PT và khách
- Lưu `message_id`, `group_id`, `sender_id` vào DB
- Test gửi tin nhắn tự động vào nhóm thành công

### Cấu trúc DB ban đầu:
```sql
CREATE TABLE groups (
  id TEXT PRIMARY KEY,       -- Zalo group_id
  client_id TEXT,            -- liên kết khách hàng
  group_name TEXT,
  created_at DATETIME
);

CREATE TABLE messages (
  id TEXT PRIMARY KEY,
  group_id TEXT,
  sender_id TEXT,
  content TEXT,
  media_url TEXT,
  media_type TEXT,           -- image / video / text
  timestamp DATETIME
);
```

### Lưu ý kỹ thuật:
- Dùng tài khoản Zalo riêng cho bot, không dùng tài khoản cá nhân chính
- Unofficial API có rủi ro bị Zalo block nếu gửi quá nhiều — nên thêm delay giữa các request
- Log toàn bộ event ra file để debug

---

## Giai đoạn 2 — Hồ sơ khách + lưu trữ dữ liệu (tuần 2–3)

**Mục tiêu:** Mỗi khách có hồ sơ đầy đủ, dữ liệu được lưu đúng bảng khi PT/khách gửi lên nhóm.

### Schema DB đầy đủ:
```sql
CREATE TABLE clients (
  id TEXT PRIMARY KEY,
  name TEXT,
  zalo_id TEXT,
  group_id TEXT,
  goal TEXT,                 -- mục tiêu: giảm cân / tăng cơ / phục hồi...
  personality TEXT,          -- tính cách để cá nhân hoá tin nhắn
  psychological_state TEXT,  -- trạng thái tâm lý hiện tại
  joined_at DATE
);

CREATE TABLE measurements (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_id TEXT,
  recorded_at DATE,
  weight_kg REAL,
  chest_cm REAL,
  waist_cm REAL,
  hip_cm REAL,
  thigh_cm REAL,
  notes TEXT
);

CREATE TABLE workouts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_id TEXT,
  week_start DATE,
  plan_text TEXT,            -- giáo án tuần
  nutrition_text TEXT,       -- kế hoạch dinh dưỡng
  created_by TEXT            -- 'ai' hoặc 'pt'
);

CREATE TABLE meals (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_id TEXT,
  meal_time DATETIME,
  image_url TEXT,
  ai_feedback TEXT,
  sent_to_client INTEGER DEFAULT 0
);

CREATE TABLE media (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_id TEXT,
  session_date DATE,
  media_type TEXT,           -- 'before_after' / 'good_move' / 'improve_move' / 'bloodtest' / 'mobility_test'
  file_url TEXT,
  notes TEXT
);

CREATE TABLE checklist (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_id TEXT,
  check_date DATE,
  before_after INTEGER DEFAULT 0,
  workout_plan INTEGER DEFAULT 0,
  daily_care INTEGER DEFAULT 0,
  good_clip INTEGER DEFAULT 0,
  improve_clip INTEGER DEFAULT 0,
  meal_reaction INTEGER DEFAULT 0
);
```

### Logic nhận dạng nội dung:
- PT gửi text có từ khoá "giáo án", "tuần này" → lưu vào `workouts`
- PT gửi ảnh kèm "before", "after", "số đo" → lưu vào `measurements` / `media`
- Khách gửi ảnh trong khung giờ bữa ăn (6–8h, 11–13h, 17–19h) → lưu vào `meals`
- Video từ PT → phân loại `good_move` / `improve_move` dựa vào caption

---

## Giai đoạn 3 — Tích hợp Gemini AI (tuần 3–4)

**Mục tiêu:** AI tự động sinh nội dung cá nhân hoá cho từng khách.

### 3 luồng AI chính:

**Luồng 1 — Sinh giáo án tuần:**
```
Input:  mục tiêu khách + dữ liệu tập tuần gần nhất + số đo mới nhất
Model:  gemini-1.5-pro
Output: giáo án 7 ngày + kế hoạch dinh dưỡng
Trigger: Cron job mỗi Chủ nhật tối
```

**Luồng 2 — Phân tích ảnh bữa ăn:**
```
Input:  ảnh bữa ăn (multimodal) + lịch sử ăn uống tuần
Model:  gemini-1.5-pro (vision)
Output: nhận xét dinh dưỡng + lời động viên cá nhân hoá
Trigger: Khi khách gửi ảnh vào nhóm
```

**Luồng 3 — Gợi ý tin nhắn chăm sóc:**
```
Input:  tính cách khách + trạng thái tâm lý + lịch hẹn + streak tập
Model:  gemini-1.5-flash
Output: 2–3 kịch bản tin nhắn để PT chọn (hoặc gửi tự động)
Trigger: Cron job mỗi sáng 7h + sau khi khách up ảnh bữa ăn
```

### Prompt mẫu sinh giáo án:
```
Bạn là chuyên gia PT. Khách hàng: {tên}, mục tiêu: {mục tiêu}.
Dữ liệu tuần vừa rồi: {tóm tắt buổi tập, số đo}.
Hãy lên giáo án 7 ngày và kế hoạch dinh dưỡng phù hợp.
Định dạng rõ ràng, dễ đọc trên Zalo.
```

---

## Giai đoạn 4 — Checklist & nhắc nhở PT (tuần 4–5)

**Mục tiêu:** Không bỏ sót đầu việc nào cho bất kỳ khách nào.

### 5 đầu việc theo dõi mỗi ngày:

| # | Đầu việc | Cách bot phát hiện |
|---|----------|--------------------|
| 1 | Ảnh before/after (định kỳ) | Media type = before_after trong tháng |
| 2 | Giáo án tuần | Bảng `workouts` có record tuần hiện tại |
| 3 | Nhắn tin chăm sóc | Log tin nhắn gửi đi trong ngày |
| 4 | Clip động tác tốt | Media type = good_move trong buổi tập |
| 5 | Clip động tác cần cải thiện | Media type = improve_move trong buổi tập |
| 6 | (Bonus) Phản hồi ảnh bữa ăn | `meals.sent_to_client = 1` |

### Logic cảnh báo:
- Thiếu đầu việc trong ngày → ghi flag vào `checklist`
- Quên 3 ngày liên tiếp → **bôi vàng** trong báo cáo Excel
- Quên 7 ngày liên tiếp → **bôi đỏ** trong báo cáo Excel
- Bot nhắn trợ lý (qua Zalo riêng) nếu thiếu clip sau buổi tập 2 tiếng

---

## Giai đoạn 5 — Báo cáo Excel + điểm hài lòng (tuần 5–6)

**Mục tiêu:** Chủ trung tâm nhận báo cáo hằng ngày, thấy ngay khách nào cần chú ý.

### Cấu trúc file Excel:

| Khách | Before/After | Giáo án | Chăm sóc | Clip tốt | Clip cải thiện | Bữa ăn | Điểm HL |
|-------|-------------|---------|----------|----------|----------------|--------|---------|
| Nguyễn A | ✅ | ✅ | ✅ | ⚠️ vàng | ⚠️ vàng | ✅ | 82 |
| Trần B | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 95 |
| Lê C | 🔴 đỏ | ✅ | ✅ | ✅ | ✅ | ⚠️ vàng | 61 |

### Công thức điểm hài lòng (v1 — tinh chỉnh dần):
```
Điểm HL = (
  tần_suất_phản_hồi_ảnh_bữa_ăn × 30%  +  # 0–100
  streak_tập_đúng_lịch          × 30%  +  # 0–100
  đầy_đủ_checklist_tuần         × 25%  +  # 0–100
  tốc_độ_phản_hồi_tin_nhắn      × 15%   # 0–100
)
```

### Màu sắc báo cáo:
- ✅ Trắng: đã làm đủ
- ⚠️ Vàng (`#FFC000`): quên 3 ngày
- 🔴 Đỏ (`#FF0000`): quên 7 ngày
- Điểm HL < 60 → tô đỏ ô điểm

---

## Giai đoạn 6 — Admin Panel (tuần 6–7)

**Mục tiêu:** Chủ trung tâm / quản lý có giao diện web để xem toàn bộ thông tin khách, báo cáo, xuất Excel, và theo dõi kết quả cron job gửi tin nhắn.

### Stack:
- **Backend:** FastAPI (Python) + SQLAlchemy + asyncpg — dùng chung PostgreSQL với bot, expose REST API
- **Frontend:** React + shadcn/ui + TanStack Table

### Cấu trúc project:
```
fitness_agent/
├── bot/                      # Zalo bot + scheduler
│   ├── handlers/
│   ├── scheduler/
│   └── main.py
├── api/                      # FastAPI backend
│   ├── routers/
│   │   ├── clients.py        # CRUD hồ sơ khách
│   │   ├── checklist.py      # Trạng thái checklist theo ngày
│   │   ├── reports.py        # Điểm hài lòng, tổng hợp
│   │   ├── cron_logs.py      # Lịch sử cron job
│   │   └── export.py         # Xuất file Excel
│   ├── models.py             # Pydantic schemas
│   ├── database.py           # PostgreSQL connection
│   └── main.py
├── frontend/                 # React app
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx   # Tổng quan: điểm HL, cảnh báo đỏ/vàng
│   │   │   ├── Clients.tsx     # Danh sách + hồ sơ chi tiết khách
│   │   │   ├── Checklist.tsx   # Bảng checklist theo ngày
│   │   │   ├── Reports.tsx     # Báo cáo + nút xuất Excel
│   │   │   └── CronLogs.tsx    # Lịch sử + kết quả cron job
│   │   └── components/
│   └── package.json
├── db/
│   └── schema.sql
└── shared/
    └── config.py
```

### Bảng DB bổ sung — `cron_logs`:
```sql
CREATE TABLE cron_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  job_type TEXT,        -- 'morning_care' | 'meal_response' | 'workout_plan' | 'daily_report' | 'pt_reminder'
  client_id TEXT,       -- NULL nếu là job chạy cho toàn bộ (vd: daily_report)
  group_id TEXT,
  message_sent TEXT,    -- nội dung tin nhắn đã gửi
  status TEXT,          -- 'success' | 'failed' | 'skipped'
  error_msg TEXT,       -- lý do nếu thất bại
  executed_at DATETIME
);
```

### Các màn hình Admin:

**1. Dashboard (trang chủ)**
- Tổng số khách đang active
- Số khách có ô đỏ / vàng hôm nay
- Điểm hài lòng trung bình
- Cron job gần nhất: trạng thái success/failed

**2. Danh sách khách**
- Bảng: tên · mục tiêu · điểm HL · trạng thái checklist hôm nay
- Click vào khách → xem hồ sơ đầy đủ (số đo, giáo án, lịch sử bữa ăn)

**3. Checklist**
- Bảng theo ngày, lọc theo tuần
- Màu ô theo quy tắc: trắng / vàng / đỏ
- Nút xuất Excel báo cáo ngày/tuần

**4. Cron Logs**
- Bảng lịch sử tất cả job đã chạy
- Filter theo: `job_type`, `status`, `client`, ngày
- Xem nội dung tin nhắn đã gửi
- Highlight hàng `failed` màu đỏ

### API endpoints chính:
```
GET  /api/clients                  # Danh sách khách
GET  /api/clients/{id}             # Hồ sơ chi tiết
GET  /api/checklist?date=YYYY-MM-DD
GET  /api/reports/summary?week=... # Tổng hợp điểm HL
GET  /api/cron-logs?job_type=&status=&from=&to=
GET  /api/export/excel?date=...    # Download file .xlsx
```

---

## Rủi ro & cách xử lý

| Rủi ro | Giải pháp |
|--------|-----------|
| Zalo block tài khoản bot | Dùng tài khoản riêng, thêm delay 2–5s giữa request, không gửi quá 50 tin/ngày |
| Gemini API quota | Cache kết quả, dùng Flash cho tác vụ nhẹ, Pro cho phân tích ảnh |
| PT không gửi đủ media | Checklist bot nhắc sau 2h nếu thiếu clip trong ngày có lịch tập |
| Dữ liệu khách nhạy cảm | PostgreSQL với strong password, chỉ bind localhost, backup định kỳ |

---

## Thứ tự ưu tiên khởi động

1. **Tuần 1:** Test `zlapi` nhận/gửi được tin nhắn nhóm → DONE = nền tảng xong
2. **Tuần 2:** Tạo DB + lưu ảnh bữa ăn đầu tiên của 1 khách thử nghiệm
3. **Tuần 3:** Tích hợp Gemini phân tích ảnh bữa ăn → gửi phản hồi tự động
4. **Tuần 4:** Sinh giáo án tuần tự động + cron job sáng
5. **Tuần 5:** Checklist bot + nhắc PT
6. **Tuần 6:** Xuất Excel + gửi báo cáo hằng ngày
7. **Tuần 6–7:** FastAPI backend + React admin panel + cron log tracking

> **Gợi ý:** Chạy thử với 1–2 khách thật trước khi mở rộng toàn bộ. Mỗi giai đoạn confirm chạy ổn rồi mới sang giai đoạn tiếp theo.
