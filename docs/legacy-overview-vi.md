# VietFinTab: mã xử lý bảng và các thực nghiệm

Thư mục này chứa mã được gom từ nhiều lần thử nghiệm. Bản tổ chức hiện tại tách **mã baseline có thể chạy bằng CLI**, **dữ liệu/kết quả**, và **mã thử nghiệm gốc** để đọc và đối chiếu với paper thuận tiện hơn. Các thuật toán mapping và chuyển đổi được giữ nguyên; việc sắp xếp lại không đồng nghĩa đã tái lập các điểm số trong paper.

## 1. Đọc từ đâu?

**Nhánh chính theo paper là `sample-4-5-26 copy`**, đã được xác nhận bởi tác giả, với ký hiệu ô gộp `span/ref`. CLI và các module trong `vietfintab/` lấy từ nhánh này; các lần chỉnh sửa tiếp theo dùng nhánh sample làm căn cứ. Nhánh `contents` giữ riêng để tham khảo, không trộn thuật toán hoặc schema vào luồng chính. Xem [so sánh hai nhánh](docs/two-markdown-branches.md).

1. Đọc [đối chiếu với paper](docs/paper-code-map.md) để biết từng phần được cài đặt ở đâu và chỗ nào chưa khớp.
2. Xem `vietfintab/pipeline.py`: luồng baseline từ **ảnh bảng đã crop** → TATR → OCR → gán text vào ô → JSON/Markdown.
3. Xem `vietfintab/mapping.py`, `serialization.py`, `html_export.py` để hiểu xử lý ô và định dạng đầu ra.
4. Xem `legacy/workspace/` khi cần kiểm tra thử nghiệm LLM, layout toàn trang, LlamaParse hoặc cách tạo kết quả cũ.

## 2. Cấu trúc thư mục

```text
pdf_to_md/
├── vietfintab/                 # Mã dùng chung và CLI mới
│   ├── __main__.py             # convert / extract / evaluate
│   ├── pipeline.py             # Batch baseline, lưu các bước trung gian
│   ├── structure.py            # TATR + hậu xử lý từ nhánh sample
│   ├── mapping.py              # Tạo ô, gán OCR theo vị trí
│   ├── serialization.py        # JSON → Markdown có span/ref
│   ├── html_export.py          # JSON → HTML
│   ├── evaluation.py           # Ghép cặp theo tên file, báo cáo TEDS
│   └── metrics.py              # Wrapper table_recognition_metric
├── configs/tatr_training.py    # Config có sẵn; chưa chứng minh là config train cuối
├── models/                    # Checkpoint TATR có sẵn
├── data/
│   ├── structure_labels/      # Thư mục label gốc; không suy ra split từ tên này
│   ├── sample/                # labels, labels_html_gt, labels_md_gt, tests_img, structures
│   ├── validation_workspace/  # Ảnh, output trung gian, batches thực nghiệm gốc
│   └── content_workspace/     # Dữ liệu/render của nhánh contents
├── artifacts/                 # Kết quả VLM, LlamaParse, Paddle và file tạm cũ
├── vendor/                    # Hai cây ParseBench/Parsebanch, giữ riêng
├── legacy/workspace/          # Mã và ví dụ gốc; liên kết tương đối tới dữ liệu đã chuyển
├── tests/                     # Kiểm tra hồi quy và quy tắc ghép cặp
└── docs/                      # Đối chiếu paper, bản đồ đường dẫn, manifest kiểm tra
```

`data/validation_workspace` giữ nguyên nhóm con ban đầu vì chưa xác định chắc nguồn gốc từng kết quả. Tên `validation`, `labels` hoặc tên file **không xác nhận** đây là validation/test chính thức trong paper. Không gộp hai bản ParseBench vì chưa xác minh chúng tương đương.

[Map đường dẫn](docs/path-map.json) ghi nơi cũ → nơi mới. Các đường dẫn cũ bên trong `legacy/workspace` là symlink tương đối, không phải bản sao dữ liệu. Đường dẫn gốc bên ngoài `pdf_to_md` cần cập nhật theo map này. Khi chuyển sang máy khác cần giữ symlink hoặc dùng các đường dẫn mới. Các script cũ vẫn có đường dẫn Windows cố định; symlink không sửa được những đường dẫn đó.

## 3. Môi trường chạy

Các lệnh dưới đây chạy từ `pdf_to_md`:

```bash
cd pdf_to_md
python3 -m venv .venv
source .venv/bin/activate
python -m vietfintab --help
```

- `convert` và các kiểm tra mã thuần Python không cần mô hình/API.
- `extract` cần môi trường có `table_transformer.TableExtractionPipeline`, `vncv.ocr.extract_text`, OpenCV (`cv2`), Pillow và các phụ thuộc của hai wrapper trên. Chưa có source/lockfile xác định phiên bản của `table_transformer` và `vncv` trong phần mã dự án; cần lấy đúng môi trường đã dùng trước đây. Không cài tùy tiện một package trùng tên và coi là môi trường paper.
- `evaluate` cần các gói trong `requirements-eval.txt`. File này liệt kê phụ thuộc, chưa khóa phiên bản thực nghiệm.
- Checkpoint mặc định: `models/model_39_VietFinTab.pth`. Tên file không đủ chứng minh checkpoint thuộc split nào hoặc đạt điểm số nào.
- Môi trường `.venv` nằm trong mã vendor là hiện vật cũ, không dùng làm môi trường của CLI mới.

Cài phụ thuộc cho đánh giá nếu cần:

```bash
python -m pip install -r requirements-eval.txt
```

## 4. Các lệnh chạy

### Chuyển nhãn JSON sang Markdown hoặc HTML

Ví dụ dưới dùng một nhãn đang có trong bộ dữ liệu:

```bash
python -m vietfintab convert \
  --input data/sample/labels/EVF_Q2_2024_70.json \
  --output artifacts/demo/table.md --format markdown

python -m vietfintab convert \
  --input data/sample/labels/EVF_Q2_2024_70.json \
  --output artifacts/demo/table.html --format html
```

Đầu vào là `{"cells": [...]}` với `position = [row, col, rowspan, colspan]`, chỉ số bắt đầu từ 0. Không đưa JSON của nhánh `tatr_model/table_struture_rec.py` vào trực tiếp: nhánh đó dùng quy ước khác (xem tài liệu đối chiếu).

CLI từ chối ghi đè file đã có. Chọn đường dẫn đầu ra mới khi chạy lại.

### Baseline trên ảnh bảng

Sau khi chuẩn bị đúng phụ thuộc inference:

```bash
python -m vietfintab extract \
  --input-dir data/sample/tests_img \
  --output-dir artifacts/runs/baseline-demo \
  --checkpoint models/model_39_VietFinTab.pth \
  --device cpu --score-threshold 0.6 --limit 2
```

Đây là lệnh xử lý **ảnh của từng bảng**, chưa xử lý trực tiếp PDF nhiều trang hoặc toàn bộ vùng text ngoài bảng. Mỗi ảnh tạo một thư mục gồm:

| File | Nội dung |
|---|---|
| `tatr_cells.json` | Ô từ cấu trúc TATR, chưa gán OCR |
| `ocr.json` | Text OCR và bounding box |
| `mapped_cells.json` | Ô đã gán nội dung |
| `raw.md` | Markdown baseline, chưa sửa bằng LLM |
| `run.json` ở thư mục chạy | Đầu vào, checkpoint, device, ngưỡng, ảnh thành công/thất bại |

Lệnh từ chối thư mục output đã tồn tại và tên ảnh trùng stem. Nếu có ảnh lỗi, thông tin lỗi được lưu và tiến trình trả mã thoát 1. CLI mới đếm thành công thực tế; script cũ có thể đếm sai nếu dừng giữa batch. Bước OCR vẫn dùng wrapper `vncv` gốc; cần xác minh wrapper chạy tại máy hay gọi dịch vụ trước khi suy luận về chi phí và CPU-only.

### Đánh giá HTML bằng TEDS

```bash
python -m vietfintab evaluate \
  --gt-dir data/sample/labels_html_gt \
  --pred-dir artifacts/vlm_html/dat_xu_ly_output \
  --report artifacts/reports/vlm-teds.json
```

Hai thư mục phải chứa HTML bảng (có thể đuôi `.md`, `.html`, `.htm`), **không phải Markdown dạng pipe**. Ghép bằng stem tên file; báo cáo liệt kê cặp đã chấm, dự đoán thiếu và dự đoán dư. Giữ quy tắc gốc: **chỉ chấm giao hai tập**, dự đoán thiếu không tự động tính 0. Vì vậy phải báo cáo số cặp đi kèm điểm, không coi kết quả là toàn tập khi còn thiếu file.

Structure-only TEDS giữ cách loại text bằng regex của mã cũ; chưa thay bằng tùy chọn `structure_only` của thư viện. Đây không phải lệnh GTRM. Việc chuyển JSON → HTML có heuristic header/ô rỗng nên cần thống nhất cách chuyển trước khi so sánh các phương pháp.

### Kiểm tra không cần mô hình

```bash
python -m unittest discover -s tests -v
```

Bài kiểm tra hồi quy dùng nhãn local để so sánh trực tiếp kết quả converter mới/cũ; vì vậy cần giữ `data/sample/labels` và `legacy/workspace`. Các bài kiểm tra này không chứng minh chất lượng OCR/TATR/LLM.

## 5. Mã thử nghiệm gốc

Các nhánh chưa được xác định đủ để đưa vào CLI chung được giữ dưới `legacy/workspace`:

| Nhóm | Điểm bắt đầu | Lưu ý |
|---|---|---|
| Layout/PDF | `pdf_to_md.py`, `layout_detector.py` | Prototype 1 trang; OCR vùng text ngoài bảng đang bị comment |
| Sample baseline | `sample-4-5-26 copy/batch_validate.py`, `match.py` | Nguồn cho baseline mới; bước LLM trong batch đang tắt |
| LLM | `sample-4-5-26 copy/LLM_reconstructor.py`, `resume_reconstruction.py` | Prompt và gọi cloud; chưa coi là implementation operation-based của paper |
| Nhánh contents | `contents/to_md.py`, `contents/LLM_fix.py`, `contents/render.py` | Luồng chuyển đổi/render riêng, giữ để đối chiếu |
| LlamaParse | `llama_parse.py` | Gọi dịch vụ bên ngoài; cấu hình `agentic`, `version=latest` không khóa phiên bản |
| Batch thủ công | `prepare_batches.py`, `distribute_html.py`, `collect_and_rename.py` | Chọn 200 thư mục đầu, đường dẫn Windows cố định |
| Chuyển đổi cũ | Các file `convert_*.py`, `md_to_html.py` | Có nhiều heuristic khác nhau, không trộn kết quả mặc định |
| GTRM/ParseBench | `vendor/ParseBench`, `vendor/Parsebanch` | Giữ nguyên; cần xác định lệnh, phiên bản và input dùng cho bảng kết quả |

Một số script cũ chạy ngay khi import, tải model hoặc ghi file. Chúng là nguồn đối chiếu; dùng CLI mới cho tác vụ đã chuẩn hóa. `legacy` còn chứa cấu hình bí mật local, kể cả khóa ghi trực tiếp trong script LlamaParse gốc; thư mục này được ignore và **không nên đưa nguyên trạng lên repo/public**. Chưa gọi API trong đợt refactor này. Nếu muốn đưa nhánh dịch vụ vào CLI, chuyển khóa sang biến môi trường và chốt rõ model/prompt/version trước.

## 6. Những gì đã kiểm tra và chưa kiểm tra

- Manifest `docs/original-files.json` ghi đường dẫn, kích thước, SHA-256 của file gốc, bỏ qua `.venv`, `__pycache__`, `.git`. Dữ liệu, checkpoint và mã cũ được di chuyển, không sửa nội dung.
- Mã mới giữ hàm mapping, encoder Markdown và converter HTML từ nhánh sample. TATR chỉ đổi cách khởi tạo lazy, đường dẫn checkpoint và tham số device; thêm báo lỗi khi ảnh không đọc được.
- Đã kiểm tra converter trên nhãn local, mapping ô gộp/IoU=0, ghép cặp trùng stem, loại text, và CLI help.
- Chưa chạy inference TATR/OCR, API LLM/LlamaParse hoặc tái lập TEDS/GTRM vì môi trường inference gốc chưa đầy đủ. Không có kết luận mới về độ chính xác từ lần tổ chức mã này.
- Không chỉnh sửa `docs/sn-article.tex`. Các khác biệt code–paper cần dùng để sửa cách mô tả hoặc xác minh implementation trước khi tăng claim.
