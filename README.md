# Campus Notice & FAQ Assistant

Trợ lý trả lời câu hỏi hành chính cho sinh viên, xây bằng các kỹ thuật **truy hồi thông tin cổ điển**. Đây là Project 12 của môn **Trí tuệ nhân tạo (AIN)**, theo khung nội dung *CS50's Introduction to Artificial Intelligence with Python*.

[![project-12-tests](https://github.com/VinhDat267/ain_project/actions/workflows/project-12-tests.yml/badge.svg)](https://github.com/VinhDat267/ain_project/actions/workflows/project-12-tests.yml)

Repo GitHub: <https://github.com/VinhDat267/ain_project>

## Hệ thống làm gì

Người dùng gõ một câu hỏi tiếng Anh, ví dụ *"When is tuition due for the semester?"*. Hệ thống:

1. **Phân loại intent:** câu hỏi thuộc chủ đề nào trong 7 chủ đề (đăng ký học phần, thi, học phí, lịch học, dịch vụ sinh viên, tốt nghiệp, hỗ trợ kỹ thuật), kèm độ tin cậy.
2. **Truy hồi tài liệu:** tìm các FAQ và thông báo liên quan nhất bằng **TF-IDF và cosine similarity**, kèm điểm tương đồng và nguồn.
3. **Từ chối trả lời** khi câu hỏi nằm ngoài kho tài liệu, thay vì bịa ra câu trả lời.

Hệ thống không dùng LLM. Phần truy hồi tự viết bằng Python/numpy (TF-IDF n-gram ký tự `char_wb` 3–5, sublinear TF, cosine). Phần phân loại intent dùng scikit-learn (Logistic Regression trên TF-IDF từ). Hệ thống chỉ trả lời khi qua cả hai cổng: **cosine ≥ 0,15** và **độ tin cậy intent ≥ 0,34**.

```text
câu hỏi ─► tokenize ─► vector TF-IDF ─► cosine với 112 tài liệu ─► xếp hạng ─┐
   └─────► TF-IDF từ ─► Logistic Regression ─► (intent, độ tin cậy) ─────────┴─► qua 2 cổng? ─► top-k hoặc từ chối
```

## Kết quả chính

| Chỉ số | Benchmark 120 câu của đề | Tập dev 146 câu (98 câu sinh từ FAQ, 48 câu nhóm tự viết) |
|---|---|---|
| Paraphrase MRR@10 | 0,827 | 0,320 |
| Typo Hit@1 | 1,000 | 1,000 |
| Độ chính xác intent (câu trong kho) | 97,1% (102/105) | 92,1% (116/126) |
| Câu ngoài kho bị từ chối | 15/15 | 12/20 |
| Quyết định đúng (end-to-end) | 108/120 | 111/146 |
| Balanced E2E | 0,914 | 0,659 |

Hai ngưỡng được chọn khi nhóm đã xem benchmark, nên số trên benchmark là lạc quan. Tập dev chưa được dùng để chỉnh cấu hình, nên cho ước lượng sát thực tế hơn: câu paraphrase vẫn là điểm yếu, và 8/20 câu ngoài kho vẫn được trả lời. Ở cả hai tập, câu `normal` là nguyên văn câu hỏi FAQ, cũng có trong dữ liệu huấn luyện intent. Phân tích đầy đủ ở mục 4–5 của báo cáo cuối kỳ.

## Cài đặt

Cần **Python 3.11**.

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Trên Windows (PowerShell), tạo venv bằng `py -3.11 -m venv .venv` và thay `.venv/bin/python` bằng `.\.venv\Scripts\python.exe` ở mọi lệnh.

## Chạy ứng dụng

```bash
.venv/bin/python -m streamlit run starter/app.py
```

Mở <http://localhost:8501>. Ứng dụng chạy hoàn toàn offline và có:

- ô nhập câu hỏi, nhãn intent kèm phần trăm độ tin cậy;
- thẻ kết quả top-k ghi nguồn (`faq.json` hoặc `notices.json`) và điểm cosine;
- thanh trượt ngưỡng cosine, banner từ chối *"Information not found — please contact the administrative office."*;
- chế độ **Research & Inspector Mode**: thanh trượt cổng intent và top-k, bảng `explain()` cho từng đặc trưng, so sánh 3 cách truy hồi;
- tab **Dashboard** với số liệu đánh giá.

## Tái lập số liệu của báo cáo

Các lệnh dưới đây khớp với Phụ lục A của báo cáo. Mỗi script ghi kết quả vào `experiments/results/`.

```bash
.venv/bin/python -m pytest -q                         # 141 passed, 2 deselected
.venv/bin/python scripts/evaluate.py                  # Bảng 3 và 5 (benchmark 120 câu)
.venv/bin/python scripts/evaluate.py --split dev      # Bảng 3 và 5 (tập dev 146 câu)
.venv/bin/python experiments/run_ablation.py --split test --final   # baseline của Bảng 3
.venv/bin/python experiments/run_ablation.py --split dev --group E0 # tương tự E1, E2, E3, E4, E5, E7
.venv/bin/python experiments/intent_cv.py             # Bảng 4
.venv/bin/python experiments/noise_curve.py           # đường cong lỗi chính tả, mục 4.3
.venv/bin/python experiments/scenarios.py             # Bảng 6 (14 kịch bản)
.venv/bin/python experiments/business_metrics.py      # top-3 trả đúng 101/105
.venv/bin/python scripts/make_architecture.py         # Hình 3 (kiến trúc)
```

- Hình 1 và 2 là ảnh chụp ứng dụng Streamlit, đã cắt và đánh số để chú thích:
  - Hình 1(a): câu *"How do I reset my Student Portal password?"*.
  - Hình 1(b): câu *"Can I rent a kayak from the campus recreation center?"*.
  - Hình 2(a): câu S5 *"Two of my finals overlap on the same day - who do I tell?"*, bật Research & Inspector Mode.
  - Hình 2(b): tab Dashboard.

  Ảnh nằm ở `report/figures/` trên GitHub. Khi ứng dụng đang chạy, `report/make_screenshots.py` chụp lại và đánh số cả bốn ảnh. Script này cần Playwright, không có trong `requirements.txt`.
- Hai test bị deselect trong `pytest.ini` là test của đề kiểm tra rằng `classify_intent` và `retrieve` vẫn còn là stub. Chúng sai khi lõi đã được cài đặt, nên được bỏ qua.
- Batch `--split test --final` đã chạy một lần và ghi `experiments/results/test/LOCK`. Muốn chạy lại phải thêm `--rerun-reason "<lý do>"`. Kết quả của lần chạy đó đã có sẵn trong `experiments/results/test/`.

## Ứng dụng web (tùy chọn)

Ngoài ứng dụng Streamlit, repo có một bản web độc lập: backend FastAPI ở `webapp/backend/`, giao diện React/TypeScript ở `webapp/frontend/`. Bản này dùng chung lõi `starter/student_core.py`. Chạy local cần thêm **Node.js và npm** để build giao diện. Nếu không có Node.js, dùng Docker.

```powershell
.\scripts\run_webapp.ps1        # build giao diện nếu chưa có, chạy tại http://127.0.0.1:8000
.\scripts\run_webapp.ps1 -Dev   # FastAPI reload + Vite HMR tại http://127.0.0.1:5173
docker compose up --build       # đóng gói bằng Docker, port 8000
```

## Báo cáo và slide

Trong gói nộp, báo cáo và slide nằm ở hai thư mục riêng, bên ngoài `code/`:
- `report/61FIT3AIN-TUT02_G07_P12_report.docx`: báo cáo cuối kỳ;
- `slides/61FIT3AIN-TUT02_G07_P12_midterm_slides.pdf`: slide giữa kỳ tiếng Anh.

Vì vậy `code/` không chứa lại hai thư mục `presentation/` và `report/` của repo. Hai thư mục này chỉ có trên GitHub:
- [presentation/](https://github.com/VinhDat267/ain_project/tree/main/presentation): slide giữa kỳ bản PDF và HTML (tiếng Anh, tiếng Việt), lời dẫn thuyết trình 10 phút, kịch bản live demo và danh sách câu hỏi demo.
- [report/](https://github.com/VinhDat267/ain_project/tree/main/report): bộ dựng báo cáo. `build_final_report.py` lấy nội dung từ `report_content.py` và template của môn; sau đó `finalize_report.ps1` để Word cập nhật mục lục. Thư mục này còn chứa các hình của báo cáo và bài IEEE cũ. Bài IEEE viết sau giữa kỳ, chỉ có số trên benchmark, đã được thay thế, nên không dùng để trích số.

## Bản giữa kỳ

Lõi hiện tại giữ nguyên cấu hình đã trình bày ở giữa kỳ. Cấu hình này lấy từ tài liệu nghiên cứu nội bộ của nhóm (không có trong repo). Chi tiết cấu hình và API ở [notes/midterm_integration.md](notes/midterm_integration.md).

`experiments/slide_comparisons.py` tính lại hai bảng so sánh ở slide 6 (8 phương pháp truy hồi) và slide 7 (5 mô hình intent). Slide 7 khớp cả 5 dòng. Slide 6 khớp Hit@1 paraphrase ở mọi dòng, full MRR lệch tối đa 0,005 (dòng LSA). Kết quả ở `experiments/results/midterm-sample/`.

## Cấu trúc repo

| Đường dẫn | Nội dung |
|---|---|
| `starter/` | Code lõi: `retrieval.py` (TF-IDF, cosine, `explain()`), `bm25.py`, `intent.py` (phân loại intent), `preprocess.py`, `student_core.py` (API công khai), `app.py` (giao diện Streamlit) |
| `experiments/` | Script đánh giá và thí nghiệm (E0–E7, E3b, E5b), tập câu hỏi dev 146 câu, kết quả và biểu đồ |
| `scripts/` | `evaluate.py` (đánh giá cấu hình sản phẩm), `make_architecture.py` (Hình 3), sinh dữ liệu của đề, vẽ ma trận nhầm lẫn, `run_webapp.ps1`, `package_submission.ps1` |
| `tests/` | 141 test tự động (unit và tích hợp) và 2 test stub của đề được deselect |
| `data/` | Kho tài liệu (84 FAQ, 28 thông báo) và 120 câu hỏi benchmark của đề, giữ nguyên bản gốc |
| `webapp/` | Ứng dụng web độc lập (FastAPI + React), đóng gói qua `Dockerfile` và `docker-compose.yml` |
| `report/` | Báo cáo cuối kỳ (`.docx`) và bộ dựng báo cáo. Chỉ có trên GitHub, không có trong `code/` của gói nộp |
| `presentation/` | Slide giữa kỳ, lời dẫn và kịch bản demo. Chỉ có trên GitHub, không có trong `code/` của gói nộp |
| `notes/` | Tính tay TF-IDF và Naive Bayes, phân tích lỗi, thống kê kho dữ liệu, quy trình chọn cấu hình, ngân hàng câu hỏi vấn đáp |

## Tài liệu của nhóm

- [ASSIGNMENT.md](ASSIGNMENT.md): đề bài gốc của môn học.
- [PLAN.md](PLAN.md): kế hoạch giữa kỳ, phân vai, danh sách việc và dàn ý thuyết trình.
- [INTERFACE.md](INTERFACE.md): hợp đồng kỹ thuật giữa các thành viên (chữ ký hàm, định dạng dữ liệu, cách đánh giá).
- [notes/learning_path.md](notes/learning_path.md): lộ trình học cho từng thành viên, kèm link tài liệu.

## Nhóm

| Thành viên | Vai trò |
|---|---|
| Nguyễn Đạt Vinh (nhóm trưởng) | Đánh giá, thí nghiệm, điều phối |
| Lương Việt Anh | Truy hồi (TF-IDF, cosine) |
| Nguyễn Ánh Dương | Phân loại intent, ứng dụng demo |

Tỷ lệ đóng góp của từng người ở Phụ lục B của báo cáo cuối kỳ.

## Nguồn

Đề bài, dữ liệu, code khung và bộ sanity test lấy từ bộ đề của môn học: [vinhnt21/ain-projects](https://github.com/vinhnt21/ain-projects).
