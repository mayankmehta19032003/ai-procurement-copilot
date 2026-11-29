
def chunk_pdf_text(
    extraction_result: dict,
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> list[dict]:
    """
    Divide extracted PDF text into smaller overlapping chunks.

    Args:
        extraction_result: Output returned by extract_pdf_text().
        chunk_size: Maximum number of characters in a chunk.
        chunk_overlap: Number of characters shared between chunks.

    Returns:
        A list of chunks with source filename and page metadata.
    """

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if chunk_overlap < 0:
        raise ValueError("Chunk overlap cannot be negative.")

    if chunk_overlap >= chunk_size:
        raise ValueError("Chunk overlap must be smaller than chunk size.")

    if not isinstance(extraction_result, dict):
        raise TypeError("Extraction result must be a dictionary.")

    filename = extraction_result.get("filename")
    pages = extraction_result.get("pages")

    if not isinstance(filename, str) or not isinstance(pages, list):
        raise ValueError("Invalid PDF extraction result.")

    chunks = []

    for page in pages:
        page_number = page.get("page_number")
        page_text = page.get("text", "")

        if not isinstance(page_text, str):
            raise ValueError("Page text must be a string.")

        if not page_text.strip():
            continue

        start = 0

        while start < len(page_text):
            end = min(start + chunk_size, len(page_text))

            chunk_text = page_text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "chunk_id": f"{filename}_page_{page_number}_chunk_{len(chunks) + 1}",
                    "filename": filename,
                    "page_number": page_number,
                    "text": chunk_text
                })

            if end == len(page_text):
                break

            start = end - chunk_overlap

    return chunks
