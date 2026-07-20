from app.api.auth_routes import router as auth_router
from app.api.document_routes import router as doc_router
from app.api.chat_routes import router as chat_router
from app.api.admin_routes import router as admin_router

__all__ = ["auth_router", "doc_router", "chat_router", "admin_router"]
