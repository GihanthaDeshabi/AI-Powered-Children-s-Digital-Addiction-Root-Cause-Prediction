import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text

from app.config import get_settings
from app.ml import classifier, speech
from app.routers import assessments, auth, children, overview
from app.security import Db

log = logging.getLogger("uvicorn.error")
settings = get_settings()
models = {"state": "loading"}


def load_models() -> None:
    try:
        classifier.warm_up()
        speech.warm_up()
        models["state"] = "ready"
        log.info("Speech and classification models are ready")
    except Exception:
        models["state"] = "failed"
        log.exception("The models could not be loaded. Run: python scripts/dev.py setup")


@asynccontextmanager
async def lifespan(_: FastAPI):
    if len(settings.jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET must have at least 32 characters")
    if settings.warm_models:
        threading.Thread(target=load_models, daemon=True).start()
    else:
        models["state"] = "on demand"
    yield


app = FastAPI(
    title="Children's Digital Behaviour Assessment",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)


@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Permissions-Policy"] = "microphone=(self), camera=(), geolocation=()"
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    if not request.url.path.startswith("/api/docs"):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "media-src 'self' blob:; font-src 'self' data:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
    return response


@app.exception_handler(RequestValidationError)
async def invalid(_: Request, error: RequestValidationError):
    """One readable sentence instead of a list. The submitted values are not repeated."""
    first = error.errors()[0]
    field = str(first["loc"][-1]).replace("_", " ")
    message = first["msg"].removeprefix("Value error, ")
    return JSONResponse({"detail": f"{field.capitalize()}: {message}"}, status_code=422)


@app.get("/api/health", tags=["Overview"])
def health(db: Db) -> dict:
    db.execute(text("SELECT 1"))
    return {"database": "ready", "models": models["state"]}


for module in (auth, children, assessments, overview):
    app.include_router(module.router)


@app.get("/{path:path}", include_in_schema=False)
def frontend(path: str):
    """Serves the built frontend. Unknown paths get index.html, because routing happens there."""
    if path == "api" or path.startswith("api/"):
        raise HTTPException(404, "Not found")
    root = settings.frontend_dist.resolve()
    file = (root / path).resolve()
    if path and file.is_relative_to(root) and file.is_file():
        cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
        return FileResponse(file, headers={"Cache-Control": cache})
    if not (root / "index.html").exists():
        raise HTTPException(404, "The frontend is not built. Run: python scripts/dev.py setup")
    return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})
