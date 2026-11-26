from pydantic import BaseModel, Field
class AskRequest(BaseModel):
    question: str=Field(min_length=3,max_length=1000)
    document_id: str|None=None
    chat_id: str|None=None
class Source(BaseModel):
    chunk_id: str
    page: int|None=None
    excerpt: str
    distance: float
class AskResponse(BaseModel):
    answer: str
    grounded: bool
    sources: list[Source]
    trace: list[str]
    chat_id: str
    document_id: str
