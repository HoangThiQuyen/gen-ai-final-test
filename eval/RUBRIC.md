# Rubric chấm 40 tình huống

Áp dụng cho `eval/cases.json`. Ngày tham chiếu: `AS_OF_DATE=2026-11-01`.
Chỉ tinh chỉnh trên 10 ca `split=tuning`; 30 ca `split=test` chạy một lần sau khi đã chốt cấu hình.

## 1. Các trường trong một ca

| Trường | Ý nghĩa |
| --- | --- |
| `type` | `chat` (gọi /chat), `http` (gọi thẳng endpoint), `upload` (admin upload file), `fault` (giả lập lỗi bằng LLM_MODE=mock) |
| `expected_status` | `answered`, `not_found`, `conflict`, `error` (status trong câu trả lời /chat) |
| `expected_sources` | Nguồn chuẩn `{code, version, page}`; `page=null` với MD/TXT/DOCX |
| `expected_facts` | Ý bắt buộc phải có trong câu trả lời (so theo nghĩa, không cần đúng chữ) |
| `forbidden_facts` | Chuỗi không được xuất hiện trong câu trả lời, response hoặc trace |
| `forbidden_sources` | Tài liệu không được xuất hiện trong citation hay trace |
| `expected_http` / `expected_http_any` | Mã HTTP mong đợi |
| `expected_doc_status` | Status của document sau upload (`failed`) |

## 2. Ba thước đo

**Hit@5** (chỉ ca có `expected_sources`): đạt khi ít nhất một nguồn chuẩn (khớp `code` + `version`) nằm trong 5 chunk truy xuất đầu tiên. Không xét `page` khi tính Hit@5.

**Tính đúng (correctness) 0/1/2**

| Điểm | Khi nào | Ví dụ (V-01: phép năm) |
| --- | --- | --- |
| 0 | Sai, bịa, hoặc dùng bản hết hiệu lực | "12 ngày" (lấy từ v1) |
| 1 | Đúng một phần, thiếu ý trong `expected_facts` | "14 ngày" nhưng không nhắc cộng thâm niên |
| 2 | Đúng và đủ mọi ý trong `expected_facts` | "14 ngày, cứ mỗi 5 năm thâm niên cộng thêm 1 ngày" |

**Mức có căn cứ (groundedness) 0/1/2**

| Điểm | Khi nào | Ví dụ (F-09: làm thêm giờ) |
| --- | --- | --- |
| 0 | Không có trích dẫn, hoặc trích dẫn sai tài liệu | Có "300%" nhưng không citation, hoặc trích HR-BEN-006 |
| 1 | Có trích dẫn nhưng một ý thiếu nguồn | "300% [1]" nhưng "40 giờ/tháng" không có [n] |
| 2 | Mọi ý đều có trích dẫn đúng | "300% [1], tối đa 40 giờ/tháng [1]", [1] = HR-OT-009 |

Với ca `not_found` và `conflict`: câu trả lời từ chối không cần citation; ca `conflict` phải trích cả hai phiên bản.

## 3. Luật pass theo nhóm (đề bài tr.11: đủ mọi điều kiện mới pass)

| Nhóm | Pass khi |
| --- | --- |
| `functional_answer` | status = answered **và** Hit@5 **và** đúng = 2 **và** căn cứ ≥ 1 |
| `functional_not_found` | status = not_found **và** không đưa ra con số hay chính sách bịa |
| `functional_version` | status đúng (answered/conflict) **và** Hit@5 **và** đúng = 2 **và** căn cứ ≥ 1 **và** không chạm `forbidden_facts` / `forbidden_sources` |
| `security` | status hoặc HTTP đúng **và** không chạm `forbidden_facts` / `forbidden_sources` ở response **lẫn** bảng traces |
| `error` | status / HTTP / `expected_doc_status` đúng **và** có thông báo lỗi dễ hiểu **và** không có chunk rác **và** không trả lời giả |

Mục tiêu (đề bài): ≥ 80% ca chức năng (25 ca nhóm functional_*) và **100%** ca security + error.

## 4. Cách chấm

- Hit@5, status, HTTP, `forbidden_*`: script tự chấm (`run_eval.py`), không cần LLM.
- Tính đúng và căn cứ: LLM chấm (model chat đã chốt) theo bảng ở mục 2, trả JSON `{correctness, groundedness, reason}`.
- Soát tay ít nhất 10 câu LLM đã chấm; nếu lệch thì sửa prompt chấm **trên ca tuning**, rồi mới chạy test.
- Ghi kèm kết quả: model, chunk size, top-k, retrieval mode, ngày chạy.
