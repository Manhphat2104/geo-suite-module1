# GEO Suite — Module 1: Fanout Query Generation

Từ **một prompt + topic**, module sinh ra **8–15 fanout query** — các truy vấn con mà người dùng
có thể hỏi AI khi tìm hiểu về chủ đề đó — sau đó chuẩn hoá, loại trùng, lọc theo độ liên quan,
gán intent và lưu vào DB. Kèm REST API (FastAPI) và giao diện React.

Đây là **Module 1/4** của đồ án nhóm GEO Suite (VCCorp Intern 2026 — Group 2).

---

## 1. Phạm vi & đóng góp

### Phần tôi viết

| Nhóm | File |
|---|---|
| Backend Module 1 | `backend/app/modules/fanout/` — `agent.py`, `prompts.py`, `postprocess.py`, `service.py`, `repository.py`, `schemas.py`, `models.py`, `router.py` |
| Migration | `backend/alembic/versions/0002_create_fanout_generations_table.py` |
| Test | `backend/tests/unit/test_fanout_*.py`, `backend/tests/integration/test_fanout_api.py` |
| Shared (tôi viết) | `backend/app/shared/llm/embedding.py`, `backend/app/shared/utils/text_cleaner.py`, `tests/unit/test_embedding.py`, `tests/unit/test_llm_client.py` |
| Cấu hình | block `FANOUT_*`, `DEDUP_*`, `RELEVANCE_*`, `EMBEDDING_MODEL` trong `app/core/config.py` |
| Frontend Module 1 | `frontend/src/features/fanout/`, `frontend/src/pages/FanoutPage.tsx` |

### Hạ tầng dùng chung (không phải tác giả của tôi)

Lấy từ repo đồ án nhóm, dùng lại để module chạy được:

| File | Tác giả |
|---|---|
| `app/core/database.py`, `app/core/exceptions.py`, `app/core/logging.py`, `app/main.py` | Andy Truong |
| `app/shared/llm/client.py` (Gemini client + retry) | Andy Truong |
| `frontend/src/App.tsx`, `main.tsx`, `shared/`, `components/layout/` | Andy Truong |

Phần hạ tầng này giữ nguyên bản gốc, chỉ cắt bớt router/route của các module khác.
Không có code nghiệp vụ của Module 2/3/4 trong repo này.

---

## 2. Luồng xử lý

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

## 3. Tech stack

| Layer | Công nghệ |
|---|---|
| Backend | Python 3.11, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2 |
| LLM | Google Gemini `gemini-2.5-flash` (structured output) + `gemini-embedding-001` |
| DB | PostgreSQL 16 (test dùng SQLite in-memory) |
| Frontend | React 18, TypeScript, Vite, TanStack Query, Tailwind CSS 4 |
| Test | pytest (84 test) |

---

## 4. Chạy backend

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

## 5. Chạy frontend

```bash
cd frontend
npm install
cp .env.example .env          # VITE_API_BASE_URL=http://localhost:8000
npm run dev
```

Mở http://localhost:5173 — ứng dụng tự chuyển vào `/fanout`.

---

## 6. API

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

## 7. Cấu hình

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

## 8. Test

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

## 9. Giới hạn đã biết

- Repo chỉ chứa **Module 1**; dashboard, evaluation, visibility, brief không có trong repo này.
- Gemini free tier giới hạn **20 request/ngày** cho `gemini-2.5-flash` → có thể gặp `503` khi hết quota.
- `GET /{id}` chưa có endpoint lịch sử (danh sách) — phần này nằm ngoài phạm vi Module 1.

---

## 10. Ghi chú

Đồ án nhóm 4 module (7 thành viên). Repo này chỉ chứa phần tôi phụ trách (Module 1)
và hạ tầng dùng chung cần thiết để chạy, kèm credit tác giả ở mục 1.

---

### English summary

Module 1 of a 4-module team project. It turns a single prompt/topic into 8–15 "fanout"
queries (follow-up questions users might ask an AI), then normalizes, deduplicates via
embedding cosine similarity (≥ 0.96), filters by relevance (≥ 0.85), tags intent, and
persists the result. Stack: FastAPI + SQLAlchemy + Alembic, Gemini structured output,
React + TypeScript + TanStack Query. 84 tests run against SQLite in-memory with a stubbed
agent, so no database or API quota is required.
