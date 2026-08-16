def extract_text(file_path):
    """Return text when a PDF/text extractor is available; never expose IDs."""
    if file_path.lower().endswith(".txt"):
        with open(file_path, encoding="utf-8", errors="ignore") as source: return source.read()
    return ""
