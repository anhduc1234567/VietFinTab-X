"""Original span/ref Markdown encoder; position is [row, col, rowspan, colspan]."""
def col_to_excel(c):
    res = ""
    c += 1
    while c > 0:
        c, r = divmod(c - 1, 26)
        res = chr(65 + r) + res
    return res

def make_id(r, c):
    return f"{r+1}{col_to_excel(c)}"

def clean_text(text):
    return text.replace("\n", " ").strip()

def pad_text(text, width):
    return clean_text(text).ljust(width)

def build_grid(cells):
    max_row = max(c["position"][0] + c["position"][2] - 1 for c in cells)
    max_col = max(c["position"][1] + c["position"][3] - 1 for c in cells)

    n_rows = max_row + 1
    n_cols = max_col + 1

    grid = [["" for _ in range(n_cols)] for _ in range(n_rows)]

    cells = sorted(cells, key=lambda x: (x["position"][0], x["position"][1]))

    for cell in cells:
        r0, c0, rs, cs = cell["position"]
        text = clean_text(cell.get("text", ""))

        is_span = cell.get("is_span", (rs > 1 or cs > 1))

        if is_span and text:
            cid = make_id(r0, c0)

            for dr in range(rs):
                for dc in range(cs):
                    r = r0 + dr
                    c = c0 + dc

                    if dr == 0 and dc == 0:
                        grid[r][c] = f"{text} {{span={cid} rs={rs} cs={cs}}}"
                    else:
                        grid[r][c] = f"{{ref={cid}}}"
        else:
            for dr in range(rs):
                for dc in range(cs):
                    r = r0 + dr
                    c = c0 + dc
                    grid[r][c] = text

    return grid

def json_to_md(data):
    cells = data["cells"]
    grid = build_grid(cells)

    md = ""
    for row in grid:
        md += "| " + " | ".join(row) + " |\n"
         


    return md

def json_to_md_pretty(data):
    cells = data["cells"]
    grid = build_grid(cells)

    n_rows = len(grid)
    n_cols = len(grid[0]) if n_rows > 0 else 0

    col_widths = [0] * n_cols
    for c in range(n_cols):
        for r in range(n_rows):
            col_widths[c] = max(col_widths[c], len(clean_text(grid[r][c])))

    # pad
    for r in range(n_rows):
        for c in range(n_cols):
            grid[r][c] = pad_text(grid[r][c], col_widths[c])

    # build md
    md = ""
    for r in range(n_rows):
        md += "| " + " | ".join(grid[r]) + " |\n"
        if r == 0:
            sep = [("-" * max(3, col_widths[c])) for c in range(n_cols)]
            md += "| " + " | ".join(sep) + " |\n"
        

    return md
