"""API routes configuration."""
from fastapi import APIRouter

from backend.app.api.routes.agent import router as agent_router
from backend.app.api.routes.auth import router as auth_router
from backend.app.api.routes.chat import router as chat_router
from backend.app.api.routes.conversations import router as conversations_router
from backend.app.api.routes.documents import router as documents_router
from backend.app.api.routes.evaluation import router as evaluation_router
from backend.app.api.routes.files import router as files_router
from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.memory import router as memory_router
from backend.app.api.routes.mission import router as mission_router
from backend.app.api.routes.orchestration import router as orchestration_router
from backend.app.api.routes.workflows import router as workflows_router
from backend.app.api.routes.notifications import router as notifications_router
from backend.app.api.routes.computer_use import router as computer_use_router
from backend.app.api.routes.intelligence import router as intelligence_router
from backend.app.api.routes.projects import router as projects_router
from backend.app.api.routes.admin import router as admin_router
from backend.app.api.routes.usage import router as usage_router
from backend.app.api.routes.skills import router as skills_router
from backend.app.api.routes.browser import router as browser_router
from backend.app.api.routes.research import router as research_router
from backend.app.api.routes.artifacts import router as artifacts_router
from backend.app.api.routes.scheduler import router as scheduler_router
from backend.app.api.routes.production import router as production_router

api_router = APIRouter(prefix="/api")

# Routers with specific prefixes FIRST (order matters for route matching)
api_router.include_router(auth_router)
api_router.include_router(conversations_router)
api_router.include_router(chat_router)
api_router.include_router(agent_router)
api_router.include_router(files_router)
api_router.include_router(documents_router)
api_router.include_router(research_router)

api_router.include_router(mission_router)
api_router.include_router(orchestration_router)
api_router.include_router(notifications_router)
api_router.include_router(computer_use_router)
api_router.include_router(intelligence_router)
api_router.include_router(projects_router)
api_router.include_router(admin_router)
api_router.include_router(usage_router)
api_router.include_router(skills_router)
api_router.include_router(browser_router)
api_router.include_router(artifacts_router)
api_router.include_router(scheduler_router)
api_router.include_router(production_router)

# Routers WITHOUT prefixes LAST (have catch-all routes like /{id})
api_router.include_router(health_router)
api_router.include_router(memory_router)
api_router.include_router(evaluation_router)
api_router.include_router(workflows_router)

__all__ = ["api_router"]

