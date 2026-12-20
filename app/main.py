from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.config import Settings
from app.database import connect
from app.routes.api import router


def create_app(settings=None):
    app = FastAPI(title="Safinah")
    app.state.settings = settings or Settings()
    app.state.engine = connect(app.state.settings)
    app.include_router(router)
    app.mount("/static", StaticFiles(directory="app/static"), name="static")
    templates = Jinja2Templates(directory="app/templates")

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
