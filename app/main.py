from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.config import ROOT, Settings
from app.database import connect
from app.routes.advanced import router as advanced
from app.routes.api import router


def create_app(settings=None):
    app = FastAPI(title="Safinah", version="0.2.0")
    app.state.settings = settings or Settings()
    app.state.engine = connect(app.state.settings)
    app.include_router(router)
    app.include_router(advanced)

    @app.middleware("http")
    async def local(request, call_next):
        import re

        host = request.headers.get("host", "").lower()
        testing = (
            request.client
            and request.client.host == "testclient"
            and host == "testserver"
        )
        if getattr(app.state, "desktop", False) and request.url.path in {
            "/docs",
            "/redoc",
            "/docs/oauth2-redirect",
        }:
            return JSONResponse(
                {"detail": "Abrí la documentación en modo servidor"}, 404
            )
        origin = request.headers.get("origin")
        if not testing and (
            not request.client
            or request.client.host not in {"127.0.0.1", "::1", "testclient"}
        ):
            return JSONResponse({"detail": "Solo acceso local"}, 403)
        if (
            not (testing or re.fullmatch(r"(127\.0\.0\.1|localhost)(:\d{1,5})?", host))
            or (origin and origin != "http://" + host)
            or request.headers.get("sec-fetch-site") == "cross-site"
        ):
            return JSONResponse({"detail": "Origen local inválido"}, 403)
        if (
            request.method in ("POST", "PATCH", "DELETE", "PUT")
            and not origin
            and not testing
            and not (
                request.headers.get("content-type", "").split(";")[0]
                == "application/json"
                or request.headers.get("x-safinah") == "1"
            )
        ):
            return JSONResponse(
                {"detail": "Falta origen local o cabecera X-Safinah"}, 403
            )
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Cache-Control"] = "no-store"
        if not request.url.path.startswith(("/docs", "/redoc")):
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
            )
        return response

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

    @app.get("/", include_in_schema=False)
    @app.get("/inventario", include_in_schema=False)
    @app.get("/inventario/{key}", include_in_schema=False)
    @app.get("/categorias", include_in_schema=False)
    @app.get("/ubicaciones", include_in_schema=False)
    def page(request: Request, key: str = ""):
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"section": request.url.path.split("/")[1], "key": key},
        )

    return app


app = create_app()
