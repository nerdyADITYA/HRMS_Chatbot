from app.chunking.splitter import IntelligentChunker
from app.document_loader.loaders import DocumentChunkRaw


def test_chunker_splitting():
    chunker = IntelligentChunker(chunk_size=50, chunk_overlap=10)
    raw = [DocumentChunkRaw(text="Hello world. " * 50, page_number=1, section="Intro")]
    
    processed = chunker.split_raw_chunks(
        raw_chunks=raw,
        doc_id="doc123",
        filename="test.txt",
        company="Global",
        department="HR"
    )

    assert len(processed) > 1
    assert processed[0].metadata["doc_id"] == "doc123"
    assert processed[0].metadata["company"] == "Global"
    assert processed[0].metadata["department"] == "HR"
