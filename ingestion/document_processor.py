"""
document_processor.py — Updated for deep folder hierarchies
Supports unlimited nested subfolders under content/
"""

import os
import re


def strip_frontmatter(text: str) -> str:
    """
    Remove YAML frontmatter (--- block) before chunking.
    Prevents metadata YAML from polluting vector embeddings.
    """
    if text.startswith("---"):
        end = text.find("---", 3)
        if end != -1:
            return text[end + 3:].strip()
    return text


def extract_frontmatter(text: str) -> dict:
    """
    Parse YAML frontmatter into a dict.
    Returns empty dict if no frontmatter found.
    Only handles simple key: value pairs (no nested YAML).
    """
    meta = {}
    if not text.startswith("---"):
        return meta
    end = text.find("---", 3)
    if end == -1:
        return meta
    block = text[3:end].strip()
    for line in block.splitlines():
        if ":" in line:
            key, _, val = line.partition(":")
            meta[key.strip()] = val.strip().strip('"').strip("'")
    return meta


def chunk_markdown(text: str, source_title: str) -> list[str]:
    """
    Splits a markdown article into chunks by ## headers.
    Skips chunks that are too short (<60 words).
    Merges short chunks with the next one to avoid weak embeddings.
    """
    # Strip frontmatter before chunking
    text = strip_frontmatter(text)

    sections = re.split(r"\n(?=## )", text)
    raw_chunks = []

    for section in sections:
        section = section.strip()
        if not section:
            continue
        # Skip title-only lines (# Header with no content below)
        if section.startswith("# ") and "##" not in section:
            continue
        raw_chunks.append(section)

    # Merge very short chunks with the next chunk
    # Short chunks (<60 words) produce poor embeddings
    merged = []
    i = 0
    while i < len(raw_chunks):
        chunk = raw_chunks[i]
        word_count = len(chunk.split())
        if word_count < 60 and i + 1 < len(raw_chunks):
            # Merge with next chunk
            merged.append(chunk + "\n\n" + raw_chunks[i + 1])
            i += 2
        else:
            merged.append(chunk)
            i += 1

    return merged


def load_articles(content_folder: str) -> list[tuple]:
    """
    Recursively scans ALL subfolders under content_folder.
    Returns list of (relative_path, title, full_text, metadata).

    relative_path is used for chunk IDs — stable across ingestion runs
    as long as files don't move between folders.

    metadata dict contains:
      - source_title: extracted from # H1 heading
      - source_file: filename only
      - source_path: relative path from content root
      - category: top-level folder (e.g. "01-foundations")
      - subcategory: second-level folder (e.g. "what-is-money")
      - level: from frontmatter if present, else "beginner"
      - pillar: from frontmatter if present, else category
    """
    articles = []

    content_folder = os.path.abspath(content_folder)

    for root, dirs, files in os.walk(content_folder):
        # Sort dirs in-place so os.walk visits them alphabetically
        dirs.sort()

        for filename in sorted(files):
            if not filename.endswith(".md"):
                continue

            filepath = os.path.join(root, filename)

            # Relative path from content root — used for chunk IDs
            rel_path = os.path.relpath(filepath, content_folder)
            # Normalize to forward slashes on Windows
            rel_path = rel_path.replace("\\", "/")

            with open(filepath, "r", encoding="utf-8") as f:
                text = f.read()

            # Extract frontmatter metadata
            fm = extract_frontmatter(text)

            # Extract title from # H1 heading
            title_match = re.search(r"^# (.+)", text, re.MULTILINE)
            title = (
                fm.get("title")
                or (title_match.group(1).strip() if title_match else None)
                or filename.replace(".md", "").replace("-", " ").title()
            )

            # Derive category and subcategory from folder structure
            parts = rel_path.split("/")
            category    = parts[0] if len(parts) > 1 else "uncategorized"
            subcategory = parts[1] if len(parts) > 2 else ""

            metadata = {
                "source_title": title,
                "source_file":  filename,
                "source_path":  rel_path,
                "category":     category,
                "subcategory":  subcategory,
                "level":        fm.get("level", "beginner"),
                "pillar":       fm.get("pillar", category),
                "quiz_ready":   fm.get("quiz_ready", "false"),
                "india_relevant": fm.get("india_relevant", "false"),
            }

            articles.append((rel_path, title, text, metadata))

    print(f"[load_articles] Found {len(articles)} articles in {content_folder}")
    return articles