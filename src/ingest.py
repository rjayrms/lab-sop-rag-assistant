import json
from pathlib import Path


def parse_sop_file(file_path: Path) -> list[dict]:
    """Reads a markdown SOP file and splits it into metadata-tagged chunks."""
    # Read the entire text of the file and split it into a list of individual lines
    text = file_path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()

    # Step A: Extract top-level metadata (SOP_ID, Title, Instrument, Effective_Date)
    metadata = {"source_file": file_path.name}
    body_lines = []
    in_header = True

    for line in lines:
        # Once we hit the first '## ' section header, we are done reading top metadata
        if line.startswith("## "):
            in_header = False

        if in_header and ":" in line:
            # Split 'SOP_ID: SOP-QC-014' at the first colon into key and value
            key, value = line.split(":", 1)
            metadata[key.strip().lower()] = value.strip()
        elif not in_header:
            body_lines.append(line)
    ##print(metadata)
    # Step B: Group the remaining lines into separate chunks per '## ' section
    chunks = []
    current_section = "General"
    current_content = []

    for line in body_lines:
        if line.startswith("## "):
            # Save the previous section before starting the new one
            if current_content:
                chunks.append({
                    **metadata,  # Copies all metadata fields into this dictionary
                    "section": current_section,
                    "text": "\n".join(current_content).strip(),
                })
            # Update the section name (removing '## ') and reset the content list
            current_section = line.replace("## ", "").strip()
            current_content = []
        else:
            current_content.append(line)

    # Save the final section at the end of the file
    if current_content:
        chunks.append({
            **metadata,
            "section": current_section,
            "text": "\n".join(current_content).strip(),
        })

    return chunks


def main():
    raw_dir = Path("data/raw_sops")
    output_file = Path("data/processed/chunks.json")

    all_chunks = []
    # Loop through every .md file inside data/raw_sops/
    for sop_file in sorted(raw_dir.glob("*.md")):
        file_chunks = parse_sop_file(sop_file)
        all_chunks.extend(file_chunks)
        print(f"Parsed {sop_file.name}: {len(file_chunks)} sections")

    # Save all parsed chunks into a formatted JSON file
    output_file.write_text(json.dumps(all_chunks, indent=2), encoding="utf-8")
    print(f"\nSaved {len(all_chunks)} total chunks to {output_file}")


if __name__ == "__main__":
    main()
