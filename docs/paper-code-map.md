# Đối chiếu paper và mã hiện có

Nguồn đối chiếu chính: `../../docs/sn-article.tex` (bản submit), các ghi chú reviewer trong `../../docs/Tong-hop-reviewer.md`, và bản thảo dataset `../../docs/Table_Annotation_Research.pdf`. Bản thảo dataset là tài liệu nội bộ của cùng nghiên cứu, không phải công trình công bố độc lập. Các đường dẫn dưới đây tính từ `pdf_to_md`.

## Bản đồ đọc mã

Tác giả đã xác nhận nhánh `sample-4-5-26 copy` có mã hóa ô gộp `span/ref` là nhánh dùng trong paper. Các module mới trong `vietfintab/` tiếp tục theo nhánh này. Nhánh `contents` chỉ giữ để tham khảo; không lấy cách lặp text của nhánh đó để mô tả linearization trong paper.

| Phần trong paper | Mã/dữ liệu tương ứng | Mức độ xác nhận |
|---|---|---|
| §3.1 TableLabeling | `data/sample/labels`, `data/structure_labels` là các nhãn hiện có | Chưa có mã ứng dụng annotation độc lập trong phần mã được chuẩn hóa; không dùng nhãn để suy ra quy trình QA |
| §3.2 VietFinTab | `data/sample/`, `data/validation_workspace/` | Chưa có manifest train/validation/test chứng minh 9.000 hay 8.306/2.077; tên thư mục không chứng minh split |
| §3.3.1 TSR | `vietfintab/structure.py`, `models/model_39_VietFinTab.pth`, `configs/tatr_training.py` | Có inference + hậu xử lý; chưa xác nhận provenance checkpoint, config thực train và điểm số |
| §3.3.2 OCR | `vietfintab/pipeline.py` gọi `vncv.ocr.extract_text` | Nhánh sample được xác nhận dùng trong paper; tác giả xác nhận vncv là wrapper của VietOCR. Cần truy phiên bản/cấu hình chạy nếu báo cáo chi tiết thực nghiệm. Prototype toàn trang dùng PaddleOCR là nhánh riêng |
| §3.3.3 Content Mapping | `vietfintab/mapping.py` | Tâm bbox → IoU → khoảng cách; nhánh khoảng cách có giới hạn thực thi bên dưới |
| §3.4 Table Detection | `legacy/workspace/layout_detector.py`, `pdf_to_md.py` | Có PP-DocLayout_plus-L, crop bảng/text; không phải pipeline tài liệu đầy đủ |
| §3.4 Table Linearization | `vietfintab/serialization.py`, `html_export.py` | Có span/ref và HTML rowspan/colspan; ký hiệu khác paper, chưa có chứng minh round-trip tổng quát |
| §3.4 LLM-based Reconstruction | `legacy/workspace/sample-4-5-26 copy/LLM_reconstructor.py` và `contents/LLM_fix.py` | Có thực nghiệm sửa Markdown. Chưa xác định được executor operation-based và validator khớp mô tả paper |
| §4 Evaluation, TEDS | `vietfintab/evaluation.py`, `metrics.py` | Có chấm HTML theo cặp; hiện giữ cách tính của code cũ |
| §4 GriTS/TRM/GTRM | Hai cây trong `vendor/` | Có mã benchmark đi kèm; chưa truy ra đầy đủ run/config/input tạo bảng kết quả |
| LlamaParse baseline | `legacy/workspace/llama_parse.py`, `artifacts/llamaparse_*` | Script gọi API, đầu ra `.md`; tên thư mục có chữ `html` không đảm bảo nội dung HTML |

## Các điểm phải phân biệt khi viết lại paper

### 1. Hai quy ước vị trí ô

- Nhánh sample (được tách thành package mới): `[row, col, rowspan, colspan]`, zero-based. Ví dụ `[0, 1, 2, 1]` là ô ở hàng 0/cột 1, gộp 2 hàng.
- `legacy/workspace/tatr_model/table_struture_rec.py`: `[row_start, row_end, col_start, col_end]`, hai biên đều inclusive. Cùng ô trên là `[0, 1, 1, 1]`.

Không tự đoán schema từ bốn con số vì hai biểu diễn có thể cùng hợp lệ. CLI `convert` chỉ nhận schema sample; cần biết nguồn JSON trước khi dùng.

### 2. Ký hiệu Markdown chưa trùng bản mô tả

Paper mô tả `{id=ID}` và `@ID`. Encoder sample tạo `{span=ID rs=... cs=...}` và `{ref=ID}`, với ID như `1A`. Encoder bỏ newline trong text; span rỗng không được gắn anchor; chưa xử lý toàn diện dấu `|` và ký hiệu trùng với nội dung. Converter HTML đổi ô rỗng thành `-` và suy đoán header. Vì vậy không nên dùng chính mã này để khẳng định chuyển đổi lossless/bijective cho mọi đầu vào.

### 3. Content mapping có fallback khác trực giác

Trong `match_text_to_cells`, nếu tâm không nằm trong ô, `best_iou` khởi tạo bằng `-1`. Khi mọi IoU = 0 và danh sách ô không rỗng, ô đầu tiên vẫn được chọn. Nhánh khoảng cách gần nhất sau đó không chạy. Refactor giữ hành vi này để không đổi kết quả thực nghiệm; nếu sửa thuật toán, cần tách thành thay đổi riêng và đánh giá lại.

Sau khi lọc theo score, cần kiểm tra thêm tính nhất quán giữa chỉ số `row_nums`/`column_nums` của span và danh sách hàng/cột còn lại. Việc gom mã chưa giải quyết vấn đề này.

### 4. LLM đang có không đủ chứng minh operation-based

Trong nhánh sample, `llm_reconstructor()` hiện gọi `llm_fix_grammatical_error()` rồi trả kết quả Markdown. `batch_validate.py` đã comment bước LLM; `resume_reconstruction.py` xử lý riêng. Chưa thấy bộ áp dụng operation và kiểm tra cấu trúc hoàn chỉnh tương ứng ví dụ JSON operations trong paper ở phần mã dự án đã chuẩn hóa. Không chuyển hướng tái cấu trúc toàn trang thành một đóng góp đã được triển khai/đánh giá: đó vẫn là hướng điều chỉnh đã thảo luận.

### 5. Xử lý toàn trang vẫn là prototype

`pdf_to_md.py` render PDF một trang, detect vùng, xử lý bảng; nhánh OCR vùng text đang comment. Một số file tạm có tên cố định và model được khởi tạo khi import ở nhánh cũ. CLI mới chỉ chuẩn hóa đường chạy ảnh bảng, không khẳng định đã có thứ tự đọc toàn trang, liên kết caption/text hay tài liệu nhiều trang.

### 6. Đánh giá cần chốt tập và cách chuyển đổi

CLI TEDS chấm giao tên file; báo cáo đầy đủ missing/extra. Chưa gắn mỗi folder kết quả với model, prompt, split và phương pháp trong bảng paper. Các script batch còn chọn 200 thư mục đầu; không dùng kết quả đó như bằng chứng đã chạy đủ 1.000 bảng. Chưa có đánh giá exact-match riêng cho ô số hoặc định lượng cải thiện OCR trong mã chuẩn hóa.

## Liên hệ với 9 ý reviewer

1. **Dữ liệu/split:** lập manifest theo báo cáo/công ty/kỳ từ dữ liệu thật; không suy từ tên folder. Code hiện chưa giải quyết tính đại diện của 13 công ty/1.000 bảng.
2. **Vai trò LLM:** phân biệt Markdown reconstruction đang có, operation-based chưa xác minh, và hướng tái cấu trúc trang dự kiến.
3. **Độ chính xác nội dung:** có đường chấm TEDS nhưng chưa có exact-match ô số; không ghi là đã bổ sung thực nghiệm này.
4. **Tái lập:** đã tách CLI, checkpoint/config/data và lưu đường dẫn; còn thiếu phiên bản môi trường, provenance checkpoint và run gốc.
5. **Gán nhãn/QA:** cần kiểm tra quy trình annotation thực tế; chưa suy ra được từ các nhãn xuất ra.
6. **Tính mở rộng:** các đường chạy mới vẫn phục vụ bảng tài chính đang có, không thêm claim liên ngành.
7. **Phần cứng/chi phí:** TATR mặc định CPU không chứng minh toàn pipeline chạy local CPU; wrapper OCR và LLM cloud cần ghi rõ.
8. **Đóng góp:** phân biệt mô hình pretrained/wrapper bên ngoài với dataset, tool và cách kết hợp pipeline của nghiên cứu.
9. **Chuyển đổi/cấu trúc:** sửa cách diễn đạt theo schema, encoding và giới hạn thực của code; chưa khẳng định validator hoặc round-trip đã hoàn thiện.
