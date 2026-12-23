from contextlib import asynccontextmanager

import asyncpg
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .db import close_pool, open_pool
from .routers import admin, apps, crm, hooks, jobs, publish
from .settings import settings


@asynccontextmanager
async def lifespan(_: FastAPI):
    await open_pool()
    yield
    await close_pool()


app = FastAPI(title="Utility apps hub API", lifespan=lifespan,
              docs_url="/docs" if settings.env == "dev" else None, redoc_url=None)

if settings.admin_origin:
    # The admin and the API are on different subdomains, so the browser asks permission first.
    app.add_middleware(CORSMiddleware, allow_origins=[settings.admin_origin], allow_credentials=True,
                       allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Content-Type"])


@app.exception_handler(asyncpg.IntegrityConstraintViolationError)
async def constraint_error(_: Request, e: asyncpg.IntegrityConstraintViolationError):
    if isinstance(e, asyncpg.UniqueViolationError):
        return JSONResponse({"detail": "Something with this slug or name already exists."}, 409)
    if isinstance(e, asyncpg.NotNullViolationError):
        return JSONResponse({"detail": f"'{e.column_name}' is needed."}, 422)
    if isinstance(e, asyncpg.ForeignKeyViolationError):
        return JSONResponse({"detail": "This points at something that does not exist."}, 422)
    return JSONResponse({"detail": "A value is outside what is allowed."}, 422)


@app.exception_handler(asyncpg.DataError)
async def data_error(_: Request, e: asyncpg.DataError):
    return JSONResponse({"detail": f"A value has the wrong form: {e}"}, 422)


# publish and crm before admin, so their paths are not read as admin table names
for r in (apps.router, hooks.router, jobs.router, publish.router, crm.router, admin.router):
    app.include_router(r)


@app.get("/health")
async def health():
    return {"ok": True}
