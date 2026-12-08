"""Original sample branch: bounding boxes -> cells -> OCR assignment."""
import math

def get_center(bbox):
    x0, y0, x1, y1 = bbox
    return ((x0 + x1) / 2, (y0 + y1) / 2)

def point_in_bbox(pt, bbox):
    x, y = pt
    x0, y0, x1, y1 = bbox
    return x0 <= x <= x1 and y0 <= y <= y1

def compute_iou(b1, b2):
    x0 = max(b1[0], b2[0])
    y0 = max(b1[1], b2[1])
    x1 = min(b1[2], b2[2])
    y1 = min(b1[3], b2[3])

    inter = max(0, x1 - x0) * max(0, y1 - y0)
    area1 = (b1[2] - b1[0]) * (b1[3] - b1[1])
    area2 = (b2[2] - b2[0]) * (b2[3] - b2[1])

    union = area1 + area2 - inter
    return inter / union if union > 0 else 0

def center_distance(b1, b2):
    c1 = get_center(b1)
    c2 = get_center(b2)
    return math.hypot(c1[0] - c2[0], c1[1] - c2[1])

def convert_box_to_bbox(data):
    def polygon_to_bbox(box):
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        return [min(xs), min(ys), max(xs), max(ys)]

    result = []
    for item in data:
        new_item = item.copy()  # tránh sửa data gốc
        
        box = item.get("box", [])
        bbox = polygon_to_bbox(box)
        
        new_item["bbox"] = bbox
        new_item.pop("box", None)  # xóa box
        
        result.append(new_item)
    
    return result

def build_cells(rows, columns, spans):
    cells = []
    covered = set()

    for s in spans:
        r0 = min(s["row_nums"])
        c0 = min(s["column_nums"])
        rs = len(s["row_nums"])
        cs = len(s["column_nums"])
 
        for r in s["row_nums"]:
            for c in s["column_nums"]:
                covered.add((r, c))

        cells.append({
            "position": [r0, c0, rs, cs],
            "bbox": list(map(int, s["bbox"])),
            "is_span": True
        })

    for i, r in enumerate(rows):
        for j, c in enumerate(columns):
            if (i, j) in covered:
                continue

            bbox = [
                int(c["bbox"][0]),
                int(r["bbox"][1]),
                int(c["bbox"][2]),
                int(r["bbox"][3]),
            ]

            cells.append({
                "position": [i, j, 1, 1],
                "bbox": bbox,
                "is_span": False
            })

    return cells

def build_cells_v2(rows, columns):
    """
    Tao cell 1x1 tu row + column, bo qua spanning cell.
    Input:
      - rows: list object row, moi object co key "bbox"
      - columns: list object column, moi object co key "bbox"
    Output:
      - cells: list dict {"position": [r, c, 1, 1], "bbox": [...], "is_span": False}
    """
    # Sap xep de dam bao thu tu logic top->bottom, left->right
    rows_sorted = sorted(rows, key=lambda r: (r["bbox"][1] + r["bbox"][3]) / 2)
    cols_sorted = sorted(columns, key=lambda c: (c["bbox"][0] + c["bbox"][2]) / 2)

    cells = []
    for i, r in enumerate(rows_sorted):
        for j, c in enumerate(cols_sorted):
            x1 = int(c["bbox"][0])
            y1 = int(r["bbox"][1])
            x2 = int(c["bbox"][2])
            y2 = int(r["bbox"][3])

            cells.append({
                "position": [i, j, 1, 1],
                "bbox": [x1, y1, x2, y2],
                "is_span": False,
            })

    return cells

def group_texts_by_line(text_items, y_thresh=10):
    """
    text_items: list of (bbox, text)
    """
    lines = []

    for bbox, text in text_items:
        y_center = (bbox[1] + bbox[3]) / 2

        placed = False
        for line in lines:
            # so với center của line
            if abs(y_center - line["y"]) < y_thresh:
                line["items"].append((bbox, text))
                placed = True
                break

        if not placed:
            lines.append({
                "y": y_center,
                "items": [(bbox, text)]
            })

    # sort line top → bottom
    lines.sort(key=lambda l: l["y"])

    return lines

def build_text_with_layout(text_items):
    lines = group_texts_by_line(text_items)

    final_lines = []

    for line in lines:
        # sort trái → phải
        items = sorted(line["items"], key=lambda x: x[0][0])

        texts = [t for (_, t) in items]

        # cùng hàng → "+"
        final_lines.append(" \> ".join(texts))

    # khác hàng → xuống dòng
    return "\n".join(final_lines)

def match_text_to_cells(cells, ocr_items):
    for cell in cells:
        cell["texts"] = []

    for item in ocr_items:
        text = item["text"]
        bbox = item["bbox"]
        center = get_center(bbox)

        best_cell = None

        # RULE 1
        for cell in cells:
            if point_in_bbox(center, cell["bbox"]):
                best_cell = cell
                break

        # RULE 2
        if best_cell is None:
            best_iou = -1
            for cell in cells:
                iou = compute_iou(bbox, cell["bbox"])
                if iou > best_iou:
                    best_iou = iou
                    best_cell = cell

        # RULE 3
        if best_cell is None:
            best_dist = float("inf")
            for cell in cells:
                dist = center_distance(bbox, cell["bbox"])
                if dist < best_dist:
                    best_dist = dist
                    best_cell = cell

        if best_cell is not None:
            best_cell["texts"].append((bbox, text))

    for cell in cells:
        cell["text"] = build_text_with_layout(cell["texts"])
        del cell["texts"]

    return cells
