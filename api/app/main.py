from contextlib import asynccontextmanager

from fastapi import FastAPI

from .db import close_pool, open_pool
from .routers import admin, apps, hooks, jobs, publish
from .settings import settings


@asynccontextmanager
async def lifespan(_: FastAPI):
    await open_pool()
    yield
    await close_pool()


app = FastAPI(title="Utility apps hub API", lifespan=lifespan,
              docs_url="/docs" if settings.env == "dev" else None, redoc_url=None)

# publish before admin, so /admin/publish/... is not read as an admin table name
for r in (apps.router, hooks.router, jobs.router, publish.router, admin.router):
    app.include_router(r)


@app.get("/health")
async def health():
    return {"ok": True}
