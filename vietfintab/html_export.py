"""Original JSON to HTML conversion, including header and empty-cell heuristics."""
import html

def clean_text(text):
    return " ".join(str(text or "").split())

def table_size(cells):
    max_row = 0
    max_col = 0
    for cell in cells:
        row, col, rowspan, colspan = cell["position"]
        max_row = max(max_row, row + rowspan)
        max_col = max(max_col, col + colspan)
    return max_row, max_col

def build_cell_grid(cells):
    n_rows, n_cols = table_size(cells)
    grid = [[None for _ in range(n_cols)] for _ in range(n_rows)]
    covered = set()

    for cell in sorted(cells, key=lambda item: (item["position"][0], item["position"][1])):
        row, col, rowspan, colspan = cell["position"]
        grid[row][col] = cell

        for row_offset in range(rowspan):
            for col_offset in range(colspan):
                covered_row = row + row_offset
                covered_col = col + col_offset
                if covered_row == row and covered_col == col:
                    continue
                covered.add((covered_row, covered_col))

    return grid, covered

def infer_header_count(grid, covered):
    if not grid:
        return 0

    header_count = 1
    for row_index in range(1, min(3, len(grid))):
        if any((row_index, col_index) in covered for col_index in range(len(grid[row_index]))):
            header_count += 1
            continue
        break

    return header_count

def cell_to_html(cell, tag):
    text = clean_text(cell.get("text", ""))
    if not text:
        text = "-"

    _, _, rowspan, colspan = cell["position"]
    attrs = []
    if rowspan > 1:
        attrs.append(f'rowspan="{rowspan}"')
    if colspan > 1:
        attrs.append(f'colspan="{colspan}"')

    attr_text = f" {' '.join(attrs)}" if attrs else ""
    return f"      <{tag}{attr_text}>{html.escape(text)}</{tag}>"

def row_to_html(row, row_index, covered, tag):
    lines = ["    <tr>"]
    for col_index, cell in enumerate(row):
        if (row_index, col_index) in covered:
            continue

        if cell is None:
            lines.append(f"      <{tag}>-</{tag}>")
            continue

        lines.append(cell_to_html(cell, tag))

    lines.append("    </tr>")
    return lines

def json_to_html(data):
    grid, covered = build_cell_grid(data["cells"])
    header_count = infer_header_count(grid, covered)

    lines = ["<table>"]

    if header_count:
        lines.append("  <thead>")
        for row_index, row in enumerate(grid[:header_count]):
            lines.extend(row_to_html(row, row_index, covered, "th"))
        lines.append("  </thead>")

    body_rows = grid[header_count:]
    if body_rows:
        lines.append("  <tbody>")
        for offset, row in enumerate(body_rows):
            row_index = header_count + offset
            lines.extend(row_to_html(row, row_index, covered, "td"))
        lines.append("  </tbody>")

    lines.append("</table>")
    return "\n".join(lines) + "\n"

def convert_all_labels():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    json_files = sorted(INPUT_DIR.glob("*.json"))
    converted = 0
    errors = []

    for json_path in json_files:
        output_path = OUTPUT_DIR / f"{json_path.stem}.md"

        try:
            with json_path.open("r", encoding="utf-8") as f:
                data = json.load(f)

            output_path.write_text(json_to_html(data), encoding="utf-8")
            converted += 1
        except Exception as exc:
            errors.append((json_path.name, str(exc)))

    print(f"Converted {converted}/{len(json_files)} JSON files to {OUTPUT_DIR}")

    if errors:
        print("Errors:")
        for name, message in errors:
            print(f"- {name}: {message}")
        raise SystemExit(1)
