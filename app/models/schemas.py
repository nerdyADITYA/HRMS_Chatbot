from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# User & Auth Schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: str = "employee"


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# Document Upload & Metadata Schemas
class DocumentUploadResponse(BaseModel):
    id: str
    filename: str
    file_size_bytes: int
    file_type: str
    company: str
    department: str
    total_pages: Optional[int]
    total_chunks: int
    created_at: datetime


class DocumentMetadataResponse(DocumentUploadResponse):
    model_config = ConfigDict(from_attributes=True)


# Chat Schemas
class ChatSessionCreate(BaseModel):
    title: Optional[str] = "New HR Query"


class ChatSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    title: str
    created_at: datetime
    updated_at: datetime


class SourceCitation(BaseModel):
    document_name: str
    company: str
    department: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    snippet: str
    score: float


class ChatMessageRequest(BaseModel):
    session_id: Optional[str] = None
    question: str = Field(..., min_length=1)
    company: Optional[str] = None
    department: Optional[str] = None
    stream: bool = True


class ChatMessageResponse(BaseModel):
    message_id: str
    session_id: str
    sender: str
    content: str
    sources: List[SourceCitation] = []
    latency_ms: Optional[float] = None
    created_at: datetime


# Admin & System Stats
class SystemStatsResponse(BaseModel):
    total_users: int
    total_documents: int
    total_chunks: int
    total_chat_sessions: int
    total_messages: int
    vector_store_type: str
    llm_model: str
