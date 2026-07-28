from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse

from app.config import settings
from app.database import Base, engine, SessionLocal, ensure_schema
from app.seed import seed_if_empty
from app.routers import health, auth, products, cart, orders, refunds, users, addresses, merchants
from app.templates.reset_password import RESET_PASSWORD_HTML

@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_schema()
    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()
    yield

app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception):
    # FastAPI HTTPException already has detail; keep generic fallback
    from fastapi import HTTPException

    if isinstance(exc, HTTPException):
        detail = exc.detail
        if isinstance(detail, dict) and "code" in detail:
            return JSONResponse(status_code=exc.status_code, content=detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.status_code, "message": str(detail), "data": {}},
        )
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": str(exc), "data": {}},
    )


app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(products.router, prefix=settings.api_prefix)
app.include_router(cart.router, prefix=settings.api_prefix)
app.include_router(orders.router, prefix=settings.api_prefix)
app.include_router(refunds.router, prefix=settings.api_prefix)
app.include_router(users.router, prefix=settings.api_prefix)
app.include_router(addresses.router, prefix=settings.api_prefix)
app.include_router(merchants.router, prefix=settings.api_prefix)


@app.get("/")
def root():
    return {"message": settings.app_name, "docs": "/docs"}


@app.get("/reset-password", response_class=HTMLResponse)
def reset_password_page():
    """邮箱中的重置密码网页（前端表单页）。"""
    return HTMLResponse(content=RESET_PASSWORD_HTML)
