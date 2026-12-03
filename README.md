# GEO Suite — Tối ưu nội dung cho AI Search

GEO Suite là sản phẩm giúp đội ngũ content/SEO tại VCCorp (và khách hàng dùng GEO Suite) tối ưu
nội dung để:

- được các AI search engine (Gemini, ChatGPT, Google AI Overview…) trích dẫn hoặc nhắc đến khi
  người dùng hỏi;
- hiểu người dùng thực sự hỏi gì xoay quanh một chủ đề, thay vì chỉ dựa vào từ khoá SEO truyền thống;
- đo lường hiệu quả GEO một cách định lượng, thay vì chỉ dựa vào "cảm giác nội dung tốt".

Repo này là **Module 1/4** của đồ án nhóm GEO Suite (VCCorp Intern 2026 — Group 2).

## Persona chính

| Persona | Vai trò |
|---|---|
| Content Strategist / SEO Specialist | Lên kế hoạch nội dung: viết về chủ đề gì, viết như thế nào |
| Content Writer / Editor | Viết bài, kiểm tra bài đã đạt chuẩn GEO chưa và cần sửa gì |
| Growth / Marketing Manager | Báo cáo hiệu quả GEO theo thời gian cho brand/khách hàng |
| GEO Suite Backend / Product (Dan & team) | Vận hành hệ thống, cần dữ liệu có cấu trúc, đáng tin cậy, dễ audit |

## 4 module của GEO Suite

| # | Module | Câu hỏi nghiệp vụ | Output chính |
|---|---|---|---|
| 1 | **Fanout Query Generation** | Người dùng/AI sẽ hỏi những gì xoay quanh chủ đề này? | 8–15 fanout query có intent |
| 2 | **GEO Content Evaluation** | Bài viết đã đủ tốt để AI trích dẫn chưa? | Overall score, điểm theo tiêu chí, issue, suggestion |
| 3 | **Visibility Score / Citation Score** | Brand có thực sự được AI nhắc đến/trích dẫn không? | Điểm tổng hợp Gemini + Google AI Overview, lịch sử đo |
| 4 | **GEO Brief Generation** | Nên viết gì và cấu trúc thế nào để bài dễ được trích dẫn? | Content brief có cấu trúc, nhất quán |

### Quy trình thực tế giữa 4 module

```
Content Strategist chọn chủ đề
        │
        ▼
[Module 1] Fanout Query Generation
→ Biết người dùng/AI thường hỏi gì về chủ đề này
        │
        ▼
[Module 4] GEO Brief Generation
→ Từ keyword + insight, sinh brief định hướng viết bài
        │
        ▼
Content Writer viết bài dựa trên brief
        │
        ▼
[Module 2] GEO Content Evaluation
→ Chấm điểm bài viết, phát hiện issue, đề xuất sửa
        │
        ▼
Publish bài viết
        │
        ▼
[Module 3] Visibility Score / Citation Score
→ Theo dõi brand có được AI nhắc đến/trích dẫn không
```

> Đây là luồng nghiệp vụ minh hoạ; 4 module không bắt buộc phải được implement liên kết trực tiếp.

---

# Module 1 — Fanout Query Generation

Từ **một prompt + topic**, module sinh ra **8–15 fanout query** — các truy vấn con mà người dùng
hoặc AI có thể hỏi khi tìm hiểu về chủ đề đó — sau đó chuẩn hoá, loại trùng, lọc theo độ liên quan,
gán intent và lưu vào DB. Kèm REST API (FastAPI) và giao diện React.

## 1. Vì sao module này tồn tại

Khi người dùng hỏi AI (Gemini, ChatGPT…) về một chủ đề, AI không chỉ dựa vào câu hỏi gốc mà
thường tự mở rộng thành nhiều truy vấn phụ liên quan — gọi là **fanout** — để tổng hợp câu trả lời.
Nếu Content Strategist muốn nội dung của mình được AI trích dẫn, họ cần biết những câu hỏi phụ nào
AI có thể tự sinh ra xoay quanh chủ đề, để viết nội dung bao phủ đủ các câu hỏi đó.

Giá trị cốt lõi: **không bỏ sót câu hỏi liên quan**. Vì vậy chất lượng fanout (độ liên quan, độ đa
dạng, không trùng lặp) quan trọng hơn số lượng.

## 2. User stories

| ID | Persona | User story |
|---|---|---|
| **US-1.1** | Content Strategist | Nhập một topic và prompt mục tiêu để hệ thống sinh danh sách fanout query mà người dùng/AI có thể quan tâm, giúp biết nội dung cần bao phủ những khía cạnh nào. |
| **US-1.2** | Content Strategist | Cung cấp thêm "optimize prompt" (định hướng ngành hàng, đối tượng khách hàng…) để kết quả sát nhu cầu thực tế hơn. |
| **US-1.3** | Content Writer | Xem lại một lần sinh fanout trước đó theo `id` để tham chiếu khi viết bài, không cần generate lại. |
| **US-1.4** | GEO Suite backend | Nhận fanout query có cấu trúc rõ ràng (không phải văn bản tự do) để hiển thị lên UI dạng danh sách/checklist. |

---

## 3. Phạm vi & đóng góp

### Phần có nhân viết

| Nhóm | File |
|---|---|
| Backend Module 1 | `backend/app/modules/fanout/` — `agent.py`, `prompts.py`, `postprocess.py`, `service.py`, `repository.py`, `schemas.py`, `models.py`, `router.py` |
| Migration | `backend/alembic/versions/0002_create_fanout_generations_table.py` |
| Test | `backend/tests/unit/test_fanout_*.py`, `backend/tests/integration/test_fanout_api.py` |
| Shared | `backend/app/shared/llm/embedding.py`, `backend/app/shared/utils/text_cleaner.py`, `tests/unit/test_embedding.py`, `tests/unit/test_llm_client.py` |
| Cấu hình | block `FANOUT_*`, `DEDUP_*`, `RELEVANCE_*`, `EMBEDDING_MODEL` trong `app/core/config.py` |
| Frontend Module 1 | `frontend/src/features/fanout/`, `frontend/src/pages/FanoutPage.tsx` |

### Hạ tầng dùng chung 

Lấy từ repo đồ án nhóm, dùng lại để module chạy được:

| File | Tác giả |
|---|---|
| `app/core/database.py`, `app/core/exceptions.py`, `app/core/logging.py`, `app/main.py` |
| `app/shared/llm/client.py` (Gemini client + retry) | 
| `frontend/src/App.tsx`, `main.tsx`, `shared/`, `components/layout/` |

Phần hạ tầng này giữ nguyên bản gốc, chỉ cắt bớt router/route của các module khác.
Không có code nghiệp vụ của Module 2/3/4 trong repo này.

---

## 4. Luồng xử lý

```
POST /api/v1/fanout/generate
        │
        ├─ validate request (prompt 1..1000, topic 1..200)
        ├─ build prompt (versioned) ──► Gemini 2.5 Flash (structured output / JSON schema)
        ├─ post-process
        │     ├─ normalize text
        │     ├─ dedup  : cosine similarity ≥ 0.96 (Gemini embedding)
        │     ├─ filter : relevance ≥ 0.85
        │     └─ tag    : intent (definition / how_to / comparison / price_cost / ...)
        ├─ nếu thiếu min_queries → retry 1 lần kèm feedback
        └─ lưu DB ──► response {status: success | partial | failed}
```

Xử lý lỗi: mọi lỗi trả về cùng một format

```json
{ "error": { "code": "LLM_RATE_LIMITED", "message": "...", "details": {} } }
```

Lỗi LLM được phân loại: rate limit/quota → `503`, output không hợp lệ → `502`,
timeout → `504`; lỗi tạm thời được retry có backoff.

---

## 5. Tech stack

| Layer | Công nghệ |
|---|---|
| Backend | Python 3.11, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2 |
| LLM | Google Gemini `gemini-2.5-flash` (structured output) + `gemini-embedding-001` |
| DB | PostgreSQL 16 (test dùng SQLite in-memory) |
| Frontend | React 18, TypeScript, Vite, TanStack Query, Tailwind CSS 4 |
| Test | pytest (84 test) |

---

## 6. Chạy backend

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env          # rồi điền GEMINI_API_KEY
```

Khởi động PostgreSQL (nếu chưa có sẵn):

```bash
docker compose up -d postgres
```

Tạo bảng và chạy API:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

- Swagger UI: http://localhost:8000/docs
- Health check: http://localhost:8000/health

> Test không cần PostgreSQL và không gọi LLM thật:
> `pytest -q` → 84 passed.

---

## 7. Chạy frontend

```bash
cd frontend
npm install
cp .env.example .env          # VITE_API_BASE_URL=http://localhost:8000
npm run dev
```

Mở http://localhost:5173 — ứng dụng tự chuyển vào `/fanout`.

---

## 8. API

| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/api/v1/fanout/ping` | Health check của module |
| POST | `/api/v1/fanout/generate` | Sinh fanout query mới |
| GET | `/api/v1/fanout/{id}` | Lấy lại kết quả đã lưu (kể cả `failed`) |

**Request**

```bash
curl -X POST http://localhost:8000/api/v1/fanout/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Tôi muốn tìm hiểu về kem chống nắng cho da dầu",
    "topic": "kem chống nắng",
    "optimize_prompt": "Tập trung vào thương hiệu phổ biến tại Việt Nam"
  }'
```

**Response** (rút gọn)

```json
{
  "id": "4843051e-300e-411e-bc00-2277a151a70c",
  "topic": "kem chống nắng",
  "fanout_queries": [
    { "query": "kem chống nắng cho da dầu loại nào tốt", "intent": "pros_cons_review" },
    { "query": "so sánh kem chống nắng vật lý và hoá học", "intent": "comparison" }
  ],
  "generated_at": "2026-11-16T06:03:44Z",
  "model_used": "gemini-2.5-flash",
  "prompt_version": "1.0.0",
  "status": "success"
}
```

`status`:

| Giá trị | Ý nghĩa |
|---|---|
| `success` | Số query ≥ `FANOUT_MIN_QUERIES` |
| `partial` | Sinh được query nhưng ít hơn min (vẫn lưu để dùng) |
| `failed` | LLM lỗi, không sinh được query (vẫn lưu để tra vết) |

---

## 9. Cấu hình

Toàn bộ biến môi trường nằm trong `backend/.env.example`:

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `GEMINI_API_KEY` | — | Bắt buộc |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Model sinh query |
| `EMBEDDING_MODEL` | `gemini-embedding-001` | Model dùng cho dedup |
| `FANOUT_MIN_QUERIES` / `FANOUT_MAX_QUERIES` | `8` / `15` | Ràng buộc số query |
| `FANOUT_LLM_TEMPERATURE` | `0.7` | Độ đa dạng của query |
| `DEDUP_SIMILARITY_THRESHOLD` | `0.96` | Ngưỡng gộp query trùng |
| `RELEVANCE_THRESHOLD` | `0.85` | Ngưỡng lọc query lạc đề |
| `DATABASE_URL` | `postgresql+psycopg2://...` | Kết nối DB |

---

## 10. Test

```bash
cd backend
pytest -q
```

| File | Nội dung |
|---|---|
| `tests/unit/test_fanout_agent.py` | Prompt building, retry khi thiếu query, xử lý output LLM |
| `tests/unit/test_fanout_postprocess.py` | Normalize, dedup, relevance filter, gán intent |
| `tests/unit/test_fanout_prompts.py` | Version + nội dung prompt |
| `tests/unit/test_fanout_service.py` | Orchestration, trạng thái success/partial/failed, lỗi LLM |
| `tests/integration/test_fanout_api.py` | API contract, validate 422, 404, error envelope |
| `tests/unit/test_embedding.py`, `test_llm_client.py` | Embedder + LLM client (shared) |

Integration test dùng **SQLite in-memory** + stub agent → chạy được trên máy không có
PostgreSQL và không tốn quota Gemini.

---

## 11. Giới hạn đã biết

- Repo chỉ chứa **Module 1**; dashboard, evaluation, visibility, brief không có trong repo này.
- Gemini free tier giới hạn **20 request/ngày** cho `gemini-2.5-flash` → có thể gặp `503` khi hết quota.
- `GET /{id}` chưa có endpoint lịch sử (danh sách) — phần này nằm ngoài phạm vi Module 1.

---

## 12. Ghi chú

Đồ án nhóm 4 module. Repo này chỉ chứa phần tôi phụ trách (Module 1)
và hạ tầng dùng chung cần thiết để chạy.

---

### English summary

GEO Suite is a 4-module product that helps content/SEO teams optimize content for AI search
(Gemini, ChatGPT, Google AI Overview): find out what users actually ask, and measure GEO
performance quantitatively. The four modules are Fanout Query Generation, GEO Content
Evaluation, Visibility Score / Citation Score, and GEO Brief Generation.

This repo contains Module 1 only. It turns a single prompt/topic into 8–15 "fanout" queries
(follow-up questions users might ask an AI), then normalizes, deduplicates via embedding
cosine similarity (≥ 0.96), filters by relevance (≥ 0.85), tags intent, and persists the
result. Stack: FastAPI + SQLAlchemy + Alembic, Gemini structured output, React + TypeScript
+ TanStack Query. 84 tests run against SQLite in-memory with a stubbed agent, so no database
or API quota is required.
