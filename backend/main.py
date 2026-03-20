from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from core.database import init_db
from core.scheduler import bootstrap_scheduler, shutdown_scheduler
from api.auth import router as auth_router
from api.plugins import router as plugins_router
from api.tasks import router as tasks_router
from plugins.plugin_manager import load_plugins

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    load_plugins()
    await bootstrap_scheduler()
    yield
    await shutdown_scheduler()

app = FastAPI(
    title="AutoSpider Studio API",
    description="可视化爬虫平台 API",
    version="0.1.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3006", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(plugins_router)
app.include_router(tasks_router)

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "AutoSpider Studio"}
