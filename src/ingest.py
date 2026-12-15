import json
import re
from pathlib import Path
from typing import Dict, List, Optional
import pymupdf4llm
from docx import Document


def parse_markdown_text(text: str, source_name: str) -> List[Dict]:
    """Parses Markdown text with optional key:value top metadata and ## section headers."""
    lines = text.splitlines()
    metadata: Dict[str, str] = {"source_file": source_name}
    body_lines: List[str] = []
    in_header = True

    for line in lines:
        if line.startswith("# ") or line.startswith("## "):
            in_header = False

        if in_header and ":" in line and not line.lstrip().startswith(("-", "*", "|")):
            key, value = line.split(":", 1)
            clean_key = key.strip().lower()
            if clean_key in {"sop_id", "title", "instrument", "effective_date"}:
                metadata[clean_key] = value.strip()
                continue

        if not in_header:
            body_lines.append(line)

    chunks: List[Dict] = []
    current_section = "General"
    current_content: List[str] = []

    for line in body_lines:
        if line.startswith("## ") or line.startswith("# "):
            if current_content and "\n".join(current_content).strip():
                chunks.append({
                    **metadata,
                    "section": current_section,
                    "text": "\n".join(current_content).strip(),
                })
            current_section = re.sub(r"^#+\s+", "", line).strip()
            current_content = []
        else:
            current_content.append(line)

    if current_content and "\n".join(current_content).strip():
        chunks.append({
            **metadata,
            "section": current_section,
            "text": "\n".join(current_content).strip(),
        })

    return chunks


def parse_markdown_sop(file_path: Path) -> List[Dict]:
    """Reads a UTF-8-SIG Markdown SOP file and splits it into metadata-tagged chunks."""
    text = file_path.read_text(encoding="utf-8-sig")
    return parse_markdown_text(text, file_path.name)


def parse_pdf_sop(file_path: Path) -> List[Dict]:
    """Converts a PDF SOP to Markdown (preserving tables) and splits by headings."""
    md_text = pymupdf4llm.to_markdown(str(file_path))
    return parse_markdown_text(md_text, file_path.name)


def parse_docx_sop(file_path: Path) -> List[Dict]:
    """Parses a DOCX SOP including both paragraphs and tables grouped by headings."""
    doc = Document(str(file_path))
    lines: List[str] = []

    # Iterate through body elements in document order (paragraphs + tables)
    for child in doc.element.body:
        tag = child.tag.split("}")[-1]
        if tag == "p":
            for para in doc.paragraphs:
                if para._element is child:
                    text = para.text.strip()
                    if not text:
                        continue
                    if para.style.name.startswith("Heading"):
                        lines.append(f"## {text}")
                    else:
                        lines.append(text)
                    break
        elif tag == "tbl":
            for table in doc.tables:
                if table._element is child:
                    rows = []
                    for row in table.rows:
                        cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                        rows.append("| " + " | ".join(cells) + " |")
                    if rows:
                        header_sep = "| " + " | ".join(["---"] * len(table.rows[0].cells)) + " |"
                        rows.insert(1, header_sep)
                        lines.extend(rows)
                    break

    return parse_markdown_text("\n".join(lines), file_path.name)


def chunk_section(chunk: Dict, max_chars: int = 2000, chunk_size: int = 1800, overlap: int = 200) -> List[Dict]:
    """Splits sections exceeding max_chars into overlapping sub-chunks."""
    text = chunk["text"]
    if len(text) <= max_chars:
        return [chunk]

    sub_chunks: List[Dict] = []
    start = 0
    part_num = 1
    step = chunk_size - overlap

    while start < len(text):
        end = min(start + chunk_size, len(text))
        new_chunk = chunk.copy()
        new_chunk["text"] = text[start:end].strip()
        new_chunk["section"] = f"{chunk['section']} (Part {part_num})"
        sub_chunks.append(new_chunk)

        if end >= len(text):
            break
        start += step
        part_num += 1

    return sub_chunks


def parse_sop_file(file_path: Path, override_meta: Optional[Dict] = None) -> List[Dict]:
    """Unified router for .md, .pdf, and .docx SOP ingestion."""
    suffix = file_path.suffix.lower()

    if suffix == ".md":
        raw_chunks = parse_markdown_sop(file_path)
    elif suffix == ".pdf":
        raw_chunks = parse_pdf_sop(file_path)
    elif suffix == ".docx":
        raw_chunks = parse_docx_sop(file_path)
    else:
        return []

    final_chunks: List[Dict] = []
    for chunk in raw_chunks:
        if override_meta:
            clean_overrides = {k: v for k, v in override_meta.items() if v}
            chunk.update(clean_overrides)

        chunk.setdefault("source_file", file_path.name)
        chunk.setdefault("sop_id", file_path.stem.upper())
        chunk.setdefault("title", file_path.stem)
        chunk.setdefault("instrument", "General")
        chunk.setdefault("effective_date", "Unknown")
        chunk.setdefault("status", "Effective")

        final_chunks.extend(chunk_section(chunk))

    return final_chunks



def main():
    raw_dir = Path("data/raw_sops")
    output_file = Path("data/processed/chunks.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)

    all_chunks: List[Dict] = []
    supported_exts = {".md", ".pdf", ".docx"}

    for sop_file in sorted(raw_dir.iterdir()):
        if sop_file.is_file() and sop_file.suffix.lower() in supported_exts:
            file_chunks = parse_sop_file(sop_file)
            all_chunks.extend(file_chunks)
            print(f"Parsed {sop_file.name}: {len(file_chunks)} chunks")

    output_file.write_text(json.dumps(all_chunks, indent=2), encoding="utf-8")
    print(f"\nSaved {len(all_chunks)} total chunks to {output_file}")


if __name__ == "__main__":
    main()
