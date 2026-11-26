import pytest
from app.document_loader import load_document,chunk_pages

def test_txt_loads_utf8(): assert load_document("a.txt",b"hello")[0]["text"]=="hello"
def test_unsupported_extension():
    with pytest.raises(ValueError): load_document("a.docx",b"x")
def test_chunk_overlap_validation():
    with pytest.raises(ValueError): chunk_pages([{"text":"abc","page":1}],100,100)
def test_chunks_preserve_page():
    chunks=chunk_pages([{"text":"A sentence. "*100,"page":2}],250,30)
    assert len(chunks)>1 and all(c["page"]==2 for c in chunks)
