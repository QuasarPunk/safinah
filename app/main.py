from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.config import ROOT, Settings
from app.database import connect
from app.routes.access import router as access
from app.routes.advanced import router as advanced
from app.routes.api import DB, router
from app.services.provider import Provider


def create_app(settings=None):
    settings = settings or Settings()
    app = FastAPI(
        title="Safinah",
        version="0.3.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = settings
    app.state.engine = connect(settings)
    app.state.provider = Provider(settings)
    for routes in (router, advanced, access):
        app.include_router(routes)

    @app.middleware("http")
    async def secure(request, call_next):
        headers = request.headers
        if (
            headers.get("host") != urlsplit(settings.origin).netloc
            or headers.get("origin", settings.origin) != settings.origin
            or headers.get("sec-fetch-site") == "cross-site"
        ):
            return JSONResponse({"detail": "Origen inválido"}, 403)
        if (
            request.url.path.startswith("/api/")
            and request.url.path not in ("/api/login", "/api/health")
            and not request.cookies.get("sid")
        ):
            return JSONResponse(
                {"detail": "Iniciá sesión"}, 401, headers={"Cache-Control": "no-store"}
            )
        if request.method not in ("GET", "HEAD"):
            if (
                headers.get("origin") != settings.origin
                or headers.get("x-safinah") != "1"
            ):
                return JSONResponse({"detail": "Solicitud no autorizada"}, 403)
            if (
                "transfer-encoding" in headers
                or not headers.get("content-length", "0").isdigit()
                or int(headers.get("content-length", "0")) > settings.max_bytes + 65536
            ):
                return JSONResponse({"detail": "Solicitud demasiado grande"}, 413)
        try:
            response = await call_next(request)
        except Exception:
            if settings.mode == "test":
                raise
            return JSONResponse({"detail": "Error interno"}, 500)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        return response

    @app.exception_handler(RequestValidationError)
    async def validation(request, exc):
        return JSONResponse({"detail": "Datos inválidos. Revisá los campos."}, 422)

    app.mount("/static", StaticFiles(directory=ROOT / "app/static"), name="static")
    templates = Jinja2Templates(directory=ROOT / "app/templates")

    @app.exception_handler(IntegrityError)
    async def conflict(request, exc):
        return JSONResponse(
            {
                "detail": "Referencia inválida, registro en uso o identificador duplicado"
            },
            409,
        )

    @app.exception_handler(SQLAlchemyError)
    @app.exception_handler(OSError)
    async def failure(request, exc):
        return JSONResponse(
            {"detail": "Error de almacenamiento. Revisá los archivos y la base."}, 500
        )

    @app.get("/ingreso", include_in_schema=False)
    def signin(request: Request):
        return templates.TemplateResponse(
            request=request, name="access.html", context={"section": "ingreso"}
        )

    @app.get("/espacios", include_in_schema=False)
    def spaces(request: Request):
        from app.routes.access import spaces

        spaces(request)
        return templates.TemplateResponse(
            request=request, name="access.html", context={"section": "espacios"}
        )

    @app.exception_handler(401)
    async def missing(request, exc):
        if request.url.path.startswith("/api/"):
            return JSONResponse({"detail": exc.detail}, 401)
        return RedirectResponse("/ingreso")

    @app.get("/registro", include_in_schema=False)
    @app.get("/administracion", include_in_schema=False)
    @app.get("/perfil", include_in_schema=False)
    @app.get("/", include_in_schema=False)
    @app.get("/inventario", include_in_schema=False)
    @app.get("/inventario/{key}", include_in_schema=False)
    @app.get("/categorias", include_in_schema=False)
    @app.get("/ubicaciones", include_in_schema=False)
    def page(request: Request, db: DB, key: str = ""):
        from app.models import Workspace

        if request.url.path == "/administracion" and db.info["role"] != "admin":
            return JSONResponse({"detail": "Solo administradores"}, 403)
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "workspace": db.get(Workspace, db.info["space"]).name,
                "role": db.info["role"],
                "space": db.info["space"],
                "section": request.url.path.split("/")[1],
                "key": key,
            },
        )

    return app
