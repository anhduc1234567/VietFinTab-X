# Hai nhánh gán OCR và xuất Markdown

Có hai nhánh triển khai riêng. Tác giả đã xác nhận **nhánh sample là nhánh dùng trong paper**, có ký hiệu tham chiếu cho ô gộp; đây là nhánh chính để tiếp tục chuẩn hóa mã. Tên bên dưới dựa trên thư mục gốc. Khác biệt xuất hiện ở cả **gán text vào ô** và **biểu diễn ô gộp**, không chỉ ở cách format Markdown.

| Đặc điểm | Nhánh `contents` | Nhánh `sample-4-5-26 copy` |
|---|---|---|
| Điểm vào | `legacy/workspace/pdf_to_md.py` → `contents/to_md.py` | `legacy/workspace/sample-4-5-26 copy/match.py`, `batch_validate.py` |
| Gán OCR | `map_text_to_cells`: xét từng ô, nhận mọi text có diện tích giao dương | `match_text_to_cells`: xét từng text, chọn một ô theo tâm, rồi IoU |
| Text đè qua biên hai ô | Có thể được chép vào cả hai ô | Gán tối đa một ô; tâm trên biên hoặc nhiều ô chứa tâm thì chọn ô gặp đầu tiên |
| Text không giao ô nào | Không được đưa vào bảng | Với danh sách ô không rỗng, IoU đều 0 vẫn chọn ô đầu tiên; fallback khoảng cách không chạy trong trường hợp này |
| Thứ tự text trong ô | Sort theo y, nối bằng khoảng trắng | Gom dòng theo tâm y với ngưỡng 10 pixel, sort x trong dòng, nối bằng `\>`; newline sau đó bị encoder thay bằng khoảng trắng |
| Schema `position` | `[row_start, row_end, col_start, col_end]`, inclusive | `[row, col, rowspan, colspan]` |
| Hàm xuất | `build_table` → `table_to_markdown` | `build_grid` → `json_to_md` / `json_to_md_pretty` |
| Ô gộp có text | Lặp text tại tất cả vị trí trong vùng gộp | Anchor `{span=ID rs=... cs=...}` và các vị trí `{ref=ID}` |
| LLM | `markdown_creator` gọi LLM và trả Markdown đã sửa; lưu cả raw/reconstructed | Encoder không gọi LLM. `match.py` phần chạy trực tiếp có gọi; `batch_validate.py` đang comment bước này |
| Sau refactor | Còn nguyên trong `legacy/workspace/contents/` | Được tách thêm vào `vietfintab/mapping.py`, `serialization.py`, `pipeline.py` |

## Ví dụ đã kiểm tra bằng chính hàm gốc

Một OCR bbox chứa `100`, kéo từ x=8 đến x=14, cắt qua biên x=10 của hai ô:

- `contents`: nội dung hai ô là `100`, `100`.
- `sample`: nội dung hai ô là rỗng, `100` vì tâm bbox nằm trong ô thứ hai.

Một ô `Doanh thu` gộp hai cột:

Nhánh `contents`:

```text
| Doanh thu | Doanh thu |
| --- | --- |
```

Nhánh `sample` (dạng raw):

```text
| Doanh thu {span=1A rs=1 cs=2} | {ref=1A} |
```

Nhánh đầu làm phẳng vùng gộp và không ghi quan hệ gộp vào Markdown. Nhánh sau có ghi quan hệ đó nhưng vẫn có giới hạn, ví dụ span rỗng không được gắn anchor. Đây là khác biệt chức năng, chưa phải kết luận phương pháp nào có điểm thực nghiệm cao hơn.

## Phân biệt với các tên hàm dễ gây nhầm

`json_to_md` và `json_to_md_pretty` trong nhánh sample dùng chung `build_grid`: cùng cách mã hóa ô gộp. Bản pretty căn khoảng trắng và thêm dòng phân cách header; đó không phải hai thuật toán mapping.

Các script Markdown → HTML, xuất báo cáo visualization và LlamaParse là các luồng chuyển đổi/đánh giá khác; không phải hai nhánh OCR-to-cell đang so sánh ở đây.

## Ý nghĩa đối với refactor và paper

CLI hiện tại lấy từ nhánh sample, phù hợp với xác nhận của tác giả về nhánh dùng trong paper. Các lần sửa mapping, xuất Markdown và đối chiếu phương pháp tiếp theo dùng implementation này làm căn cứ. Nhánh contents giữ riêng để tham khảo, chưa bị gộp hay ghi đè. Không dùng schema JSON của hai nhánh thay thế trực tiếp cho nhau.

Ký hiệu thực tế của nhánh sample là `{span=ID rs=... cs=...}`/`{ref=ID}`, vẫn khác `{id=ID}`/`@ID` trong bài. Khi sửa paper cần thống nhất mô tả với implementation này. Việc xác nhận nhánh chính chưa thay thế việc truy lại checkpoint, split, cấu hình LLM và run cụ thể tạo các điểm số báo cáo.
