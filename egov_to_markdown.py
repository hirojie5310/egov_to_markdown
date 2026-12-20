from __future__ import annotations

import re
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path


def fetch_bytes(url: str) -> bytes:
    import urllib.request

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
        },
    )
    with urllib.request.urlopen(request) as response:
        return response.read()


def sentence_text(node: ET.Element | None) -> str:
    if node is None:
        return ""
    parts = [text.strip() for text in node.itertext() if text.strip()]
    return "".join(parts)


def append_table(table: ET.Element, lines: list[str]) -> None:
    rows: list[list[str]] = []
    # Markdownではセルを結合できないため、左上以外は空欄にする。
    occupied_until: dict[int, int] = {}
    for row in table:
        if row.tag not in {"TableHeaderRow", "TableRow"}:
            continue
        cells = []
        for cell in row:
            if cell.tag not in {"TableHeaderColumn", "TableColumn"}:
                continue
            while occupied_until.get(len(cells), 0) > len(rows):
                cells.append("")
            text = sentence_text(cell).replace("\\", "\\\\").replace("|", "\\|")
            cells.append("<br>".join(text.splitlines()))
            colspan = int(cell.get("colspan", "1"))
            rowspan = int(cell.get("rowspan", "1"))
            if rowspan > 1:
                start = len(cells) - 1
                for col in range(start, start + colspan):
                    occupied_until[col] = len(rows) + rowspan
            cells.extend([""] * (colspan - 1))
        rows.append(cells)

    width = max(map(len, rows), default=0)
    if not width:
        return
    if lines and lines[-1]:
        lines.append("")
    lines.extend(["### 表", ""])
    # 見出し専用の行がない法令でも、先頭行を見出しとして使う。
    rows.insert(1, ["---"] * width)
    for cells in rows:
        cells.extend([""] * (width - len(cells)))
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")


def append_law_children(node: ET.Element, lines: list[str], depth: int = 0) -> None:
    for child in node:
        tag = child.tag

        if tag == "Article":
            title = sentence_text(child.find("ArticleTitle")) if child.find("ArticleTitle") is not None else ""
            caption = sentence_text(child.find("ArticleCaption")) if child.find("ArticleCaption") is not None else ""
            if title:
                lines.append(f"## {title}")
                lines.append("")
            if caption:
                lines.append(caption)
                lines.append("")
            append_law_children(child, lines, depth)
            continue

        if tag in {"MainProvision", "AppdxTable", "AppdxNote", "AppdxStyle", "Appdx"}:
            append_law_children(child, lines, depth)
            continue

        if tag == "Paragraph":
            number = sentence_text(child.find("ParagraphNum")) if child.find("ParagraphNum") is not None else ""
            caption = sentence_text(child.find("ParagraphCaption")) if child.find("ParagraphCaption") is not None else ""
            if caption:
                lines.append(f"### {caption}")
                lines.append("")
            paragraph_sentence = child.find("ParagraphSentence")
            if paragraph_sentence is not None:
                text = sentence_text(paragraph_sentence)
                if number:
                    text = f"{number} {text}"
                if text:
                    lines.append(text)
                    lines.append("")
            append_law_children(child, lines, depth)
            continue

        if re.fullmatch(r"(Item|Subitem[1-9]|Subitem10)", tag):
            title_node_name = f"{tag}Title"
            sentence_node_name = f"{tag}Sentence"
            item_title = sentence_text(child.find(title_node_name)) if child.find(title_node_name) is not None else ""
            sentence = child.find(sentence_node_name)
            columns = child.findall(f"{sentence_node_name}/Column")
            item_sentence = "　".join(map(sentence_text, columns)) if columns else sentence_text(sentence)
            prefix = "  " * depth + "- "
            content = " ".join(part for part in [item_title, item_sentence] if part).strip()
            if content:
                lines.append(f"{prefix}{content}")
            append_law_children(child, lines, depth + 1)
            continue

        if tag == "Table":
            append_table(child, lines)
            continue

        if tag == "TableStruct":
            append_law_children(child, lines, depth)
            continue

        if tag in {"Part", "Chapter", "Section", "Subsection", "Division", "SupplProvision"}:
            label = ""
            for label_tag in [
                "PartTitle",
                "ChapterTitle",
                "SectionTitle",
                "SubsectionTitle",
                "DivisionTitle",
                "SupplProvisionLabel",
            ]:
                label_node = child.find(label_tag)
                if label_node is not None:
                    label = sentence_text(label_node)
                    break
            if label:
                lines.append(f"## {label}")
                lines.append("")
            append_law_children(child, lines, depth)
            continue

    if lines and lines[-1] != "":
        lines.append("")


def egov_xml_to_markdown(title: str, url: str, xml_text: str) -> str:
    root = ET.fromstring(xml_text)
    law = root.find(".//Law")
    if law is None:
        raise RuntimeError(f"法令XMLの解析に失敗しました: {url}")

    law_num_node = law.find("./LawNum")
    law_num = sentence_text(law_num_node) if law_num_node is not None else ""
    law_title = sentence_text(law.find(".//LawTitle")) if law.find(".//LawTitle") is not None else title
    enact_statement = sentence_text(law.find(".//EnactStatement")) if law.find(".//EnactStatement") is not None else ""

    lines = [
        f"# {law_title}",
        "",
        f"- Source: {url}",
    ]
    if law_num:
        lines.append(f"- Law Number: {law_num}")
    enforcement_date = root.findtext("revision_info/amendment_enforcement_date", "").strip()
    if enforcement_date:
        lines.append(f"- Effective Date: {enforcement_date}")
    lines.append("")

    if enact_statement:
        lines.append(enact_statement)
        lines.append("")

    law_body = law.find("LawBody")
    if law_body is None:
        raise RuntimeError(f"法令本文が見つかりませんでした: {url}")

    append_law_children(law_body, lines)
    return "\n".join(lines).strip() + "\n"


def parse_law_id(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    match = re.fullmatch(r"/(?:law|api/1/lawdata)/([A-Za-z0-9]+)/?", parsed.path)
    if parsed.scheme != "https" or parsed.netloc.lower() != "laws.e-gov.go.jp" or not match:
        raise ValueError("https://laws.e-gov.go.jp/law/法令ID の形式で指定してください。")
    if parsed.query:
        raise ValueError("時点指定などのクエリには対応していません。法令IDまでのURLを指定してください。")

    return match.group(1)


def law_api_url(law_id: str) -> str:
    return f"https://laws.e-gov.go.jp/api/2/law_data/{law_id}?response_format=xml"


def render_law(law_id: str, xml_text: str) -> tuple[str, str]:
    source = f"https://laws.e-gov.go.jp/law/{law_id}"
    markdown = egov_xml_to_markdown(law_id, source, xml_text)
    title = markdown.partition("\n")[0].removeprefix("# ").strip() or law_id
    safe_title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", title)
    return f"egov_{safe_title}.md", markdown


def convert(url: str, output: Path | None = None) -> Path:
    law_id = parse_law_id(url)
    xml = fetch_bytes(law_api_url(law_id))
    filename, markdown = render_law(law_id, xml.decode("utf-8"))
    path = output or Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(markdown, encoding="utf-8")
    return path


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="e-Gov 法令検索の法令を Markdown に変換します。")
    parser.add_argument("url", help="e-Gov の法令ページの URL")
    parser.add_argument("-o", "--output", type=Path, help="保存先（既定は現在のフォルダーの egov_法令名.md）")
    args = parser.parse_args()
    try:
        path = convert(args.url, args.output)
    except (ValueError, OSError, RuntimeError, ET.ParseError) as exc:
        parser.exit(1, f"変換に失敗しました: {exc}\n")
    print(f"保存しました: {path.resolve()}")


if __name__ == "__main__":
    main()
