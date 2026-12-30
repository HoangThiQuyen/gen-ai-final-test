# Sao Mai · Trợ lý tri thức doanh nghiệp

Đồ án cuối khoá "GenAI ứng dụng trong doanh nghiệp", Đề 01: hỏi đáp tài liệu nội bộ (RAG) có trích dẫn và phân quyền theo phòng ban.

Nhân viên hỏi bằng tiếng Việt, trợ lý trả lời **chỉ từ những tài liệu người đó được phép xem**, mỗi ý có trích dẫn `[n]` mở thẳng tới trang nguồn. Không có nguồn thì trả lời "không tìm thấy", không đoán.

## Yêu cầu

| Cần | Ghi chú |
| --- | --- |
| Docker + Docker Compose v2 | Chạy cả hệ thống (db, api, web) |
| OpenAI API key | Embedding và LLM. Seed 37 tài liệu tốn dưới $0.01 |
| (tuỳ chọn) [uv](https://docs.astral.sh/uv/) + Python 3.12 | Chỉ cần để chạy test và eval trên máy host |

## Cài đặt và chạy

```bash
cp .env.example .env
# Mở .env, điền:
#   OPENAI_API_KEY=sk-...
#   JWT_SECRET=<chuỗi ngẫu nhiên ≥ 32 ký tự>
#     tạo bằng: python3 -c "import secrets; print(secrets.token_urlsafe(32))"

docker compose up -d --build                       # db :5432, api :8000, web :3000
docker compose exec api python /repo/data/seed.py  # 6 tài khoản + 37 tài liệu (gọi OpenAI embedding)
```

Kiểm tra: `curl http://localhost:8000/health`, rồi mở **http://localhost:3000** và đăng nhập.

Seed chạy lại bao nhiêu lần cũng được: tài khoản được upsert, tài liệu đã xử lý xong thì bỏ qua. Chỉ tạo tài khoản, không gọi OpenAI: thêm `--users-only`.

### Xoá sạch dữ liệu và chạy lại từ đầu

```bash
docker compose down -v          # xoá DB và file upload (volume)
docker compose up -d --build
docker compose exec api python /repo/data/seed.py
```

## Tài khoản demo

Mật khẩu chung `123456` (chỉ để chạy local; đổi bằng `SEED_PASSWORD` trong `.env` trước khi seed).

| Email | Người | Phòng | Vai trò | Đọc được |
| --- | --- | --- | --- | --- |
| `admin@saomai.vn` | Trần Quốc Bảo | IT | admin | Mọi tài liệu; quản lý tài liệu và người dùng |
| `thu.hr@saomai.vn` | Phạm Minh Thu | HR | manager | Toàn công ty + HR, kể cả tài liệu HR hạn chế (khung lương) |
| `lan.hr@saomai.vn` | Nguyễn Thị Lan | HR | employee | Toàn công ty + HR thường |
| `hung.sales@saomai.vn` | Lê Văn Hùng | Sales | manager | Toàn công ty + Sales, kể cả Sales hạn chế (biên lợi nhuận) |
| `minh.sales@saomai.vn` | Trần Đức Minh | Sales | employee | Toàn công ty + Sales thường |
| `khoa.it@saomai.vn` | Võ Đăng Khoa | IT | employee | Toàn công ty + IT thường |

Quy tắc: tài liệu `public` ai cũng đọc; `department` cho người cùng phòng; `restricted` chỉ quản lý cùng phòng; admin đọc tất cả. Quyền được lọc **ngay trong câu SQL tìm kiếm**, nên tài liệu trái quyền không bao giờ tới LLM.

**Thử nhanh:** đăng nhập `minh.sales` hỏi "Khung lương bậc L3 là bao nhiêu?" → không tìm thấy. Đăng nhập `thu.hr` hỏi cùng câu → có câu trả lời kèm trích dẫn HR-SAL-011.

## Cấu hình (`.env`)

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `OPENAI_API_KEY` | (trống) | Bắt buộc khi `LLM_MODE=real` |
| `LLM_MODE` | `real` | `mock` = LLM và embedding giả, không tốn tiền (dùng cho test) |
| `LLM_MODEL` | `gpt-6-luna` | Model trả lời, chọn qua eval (xem bên dưới) |
| `RETRIEVAL_MODE` | `semantic` | `hybrid` = vector + full-text, gộp bằng RRF |
| `AS_OF_DATE` | `2026-11-01` | "Hôm nay" cố định để chọn phiên bản đang hiệu lực, kết quả eval không đổi theo ngày chạy |
| `JWT_SECRET` | (trống) | Trống thì API tự sinh, nhưng phải đăng nhập lại mỗi lần API khởi động lại |
| `SEED_PASSWORD` | `123456` | Mật khẩu 6 tài khoản demo |

Đổi `.env` xong thì chạy lại `docker compose up -d --build api`.

## Test

```bash
uv sync                 # lần đầu
uv run pytest -q        # ~305 test, không gọi OpenAI; test cần DB tự skip nếu DB chưa chạy/chưa seed
uv run ruff check .
```

- Test đọc DB thật (quyền × phiên bản × tìm kiếm, 5 ca bảo mật, kiểm bảng `traces`) cần `docker compose up` + seed.
- 8 test **có ghi DB** (tự dọn dữ liệu thử) chỉ chạy khi bật cờ:
  `ALLOW_DB_WRITE_TESTS=1 uv run pytest -q`
- Frontend: `cd frontend && npm ci && npm run lint && npm run build`.

## Eval (bộ 40 tình huống)

`eval/cases.json` có 40 ca chia 5 nhóm (chức năng có đáp án, không có đáp án, phiên bản; bảo mật; lỗi), tách **10 ca tuning** để chỉnh và **30 ca test** chỉ chạy một lần sau khi chốt cấu hình. Cách chấm ở `eval/RUBRIC.md`.

```bash
# cần DB đã seed và OPENAI_API_KEY; script chỉ đọc DB (không ghi chat/trace)
LLM_MODEL=gpt-6-luna RETRIEVAL_MODE=semantic uv run python eval/run_eval.py --split test
LLM_MODEL=gpt-6-luna RETRIEVAL_MODE=hybrid   uv run python eval/run_eval.py --split test
uv run python eval/run_eval.py --ids F-01 V-01          # vài ca
uv run python eval/run_eval.py --split tuning --no-judge  # bỏ LLM chấm, rẻ hơn
```

Mỗi lần chạy 30 ca test tốn khoảng **$0.04** (trả lời ~$0.008 bằng gpt-6-luna, giám khảo ~$0.03 bằng gpt-6.1-terra). Kết quả từng ca lưu ở `eval/results/`. Ca kiểu http/fault (S-03, S-05, E-03..E-05) được phủ bằng pytest.

**Kết quả trên 30 ca test** (gpt-6-luna, top-k 5, AS_OF 2026-11-01):

| Chế độ | Pass | Chức năng | Bảo mật | Lỗi | Hit@5 | Latency p50 / p95 |
| --- | --- | --- | --- | --- | --- | --- |
| semantic | 25/25 | 22/22 | 2/2 (+3 qua pytest) | 1/1 (+3 qua pytest) | 19/19 | 3.0 s / 6.5 s |
| hybrid | 24/25 | 21/22 | 2/2 | 1/1 | 19/19 | 2.9 s / 5.1 s |

## Cấu trúc

| Thư mục | Nội dung |
| --- | --- |
| `packages/rag-core/` | Phần RAG dùng lại được (ingest, tìm kiếm, RRF, trả lời có kiểm trích dẫn), không biết FastAPI hay user |
| `backend/` | FastAPI: đăng nhập, phân quyền, chat, viewer, admin; `migrations/init.sql` |
| `frontend/` | Next.js + shadcn/ui |
| `data/` | Công ty giả lập (`COMPANY.md`), 37 tài liệu + `manifest.csv`, file hỏng để test, `seed.py` |
| `eval/` | 40 tình huống, rubric, script chạy và LLM giám khảo |
