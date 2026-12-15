"""REST Route modules for CMO Agent API."""
from evidence_rag.api.routes.health import router as health_router
from evidence_rag.api.routes.query import router as query_router
from evidence_rag.api.routes.proposals import router as proposals_router
from evidence_rag.api.routes.auth import router as auth_router
from evidence_rag.api.routes.dashboard import router as dashboard_router
from evidence_rag.api.routes.governance import router as governance_router
from evidence_rag.api.routes.cmo_chat import router as cmo_chat_router
from evidence_rag.api.routes.artha import router as artha_router
from evidence_rag.api.routes.masterdb import router as masterdb_router
from evidence_rag.api.routes.contracts import router as contracts_router
from evidence_rag.api.routes.cmo_ops import router as cmo_ops_router
from evidence_rag.api.routes.integrations import router as integrations_router

__all__ = [
    "health_router",
    "query_router",
    "proposals_router",
    "auth_router",
    "dashboard_router",
    "governance_router",
    "cmo_chat_router",
    "artha_router",
    "masterdb_router",
    "contracts_router",
    "cmo_ops_router",
    "integrations_router",
]
