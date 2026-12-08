"""Markdown table (with {span=…}/{ref=…} markers) -> HTML table. Moved verbatim from the validation workspace converter so scoring does not depend on data/."""
import html
import re

SPAN_RE = re.compile(r"\{span=([^\s}]+)\s+rs=(\d+)\s+cs=(\d+)\}")
REF_RE = re.compile(r"^\{ref=[^}]+\}$")


def is_separator_row(cells):
    return all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells)


def parse_markdown_rows(markdown):
    rows = []
    for line in markdown.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue

        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if is_separator_row(cells):
            continue

        rows.append(cells)

    return rows


def clean_cell_text(text):
    text = SPAN_RE.sub("", text)
    text = text.replace(r"\>", ">").replace(r"\^", "^")
    return " ".join(text.split())


def cell_to_html(cell, tag):
    if REF_RE.fullmatch(cell.strip()):
        return None

    attrs = []
    span_match = SPAN_RE.search(cell)
    if span_match:
        _, rowspan, colspan = span_match.groups()
        if int(rowspan) > 1:
            attrs.append(f'rowspan="{rowspan}"')
        if int(colspan) > 1:
            attrs.append(f'colspan="{colspan}"')

    text = clean_cell_text(cell)
    if not text:
        text = "-"

    attr_text = f" {' '.join(attrs)}" if attrs else ""
    return f"      <{tag}{attr_text}>{html.escape(text)}</{tag}>"


def row_to_html(row, tag):
    lines = ["    <tr>"]
    for cell in row:
        cell_html = cell_to_html(cell, tag)
        if cell_html is not None:
            lines.append(cell_html)
    lines.append("    </tr>")
    return lines


def infer_header_count(rows):
    if not rows:
        return 0

    header_count = 1
    for row in rows[1:3]:
        if any(REF_RE.fullmatch(cell.strip()) for cell in row):
            header_count += 1
            continue
        break

    return header_count


def markdown_to_html(markdown):
    rows = parse_markdown_rows(markdown)
    header_count = infer_header_count(rows)
    lines = ["<table>"]

    if header_count:
        lines.append("  <thead>")
        for row in rows[:header_count]:
            lines.extend(row_to_html(row, "th"))
        lines.append("  </thead>")

    body_rows = rows[header_count:]
    if body_rows:
        lines.append("  <tbody>")
        for row in body_rows:
            lines.extend(row_to_html(row, "td"))
        lines.append("  </tbody>")

    lines.append("</table>")
    return "\n".join(lines) + "\n"
