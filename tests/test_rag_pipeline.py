
import pymupdf

from app.rag.index_builder import build_document_index
from app.rag.retriever import retrieve_relevant_chunks


def test_real_pdf_indexing_and_retrieval(tmp_path):
    # 1. Create a real PDF.
    pdf_path = tmp_path / "vendor_quote.pdf"

    pdf = pymupdf.open()
    page = pdf.new_page()

    page.insert_text(
        (72, 72),
        "Vendor Alpha offers laptops with 16 GB RAM, "
        "512 GB SSD storage, and a 24-month warranty. "
        "The delivery period is 10 days."
    )

    pdf.save(pdf_path)
    pdf.close()

    # 2. Build the actual FAISS index.
    store_directory = tmp_path / "faiss_store"

    indexing_result = build_document_index(
        pdf_path=pdf_path,
        store_directory=store_directory
    )

    assert indexing_result["filename"] == "vendor_quote.pdf"
    assert indexing_result["total_pages"] == 1
    assert indexing_result["total_chunks"] >= 1
    assert indexing_result["embedding_dimension"] == 384

    # 3. Retrieve information using a real query.
    results = retrieve_relevant_chunks(
        query="What warranty does Vendor Alpha offer?",
        store_directory=store_directory,
        top_k=1
    )

    # 4. Verify the retrieved evidence.
    assert len(results) == 1
    assert results[0]["filename"] == "vendor_quote.pdf"
    assert results[0]["page_number"] == 1
    assert "24-month warranty" in results[0]["text"]
    assert results[0]["similarity_score"] > 0
