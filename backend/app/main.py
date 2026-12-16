from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import auth, estadisticas, negocios, public, reglas


def create_app() -> FastAPI:
    app = FastAPI(
        title="chatbot_ra API",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )

    @app.get("/api/health")
    async def health() -> dict:
        return {"status": "ok"}

    # Permite consumir las estadísticas públicas por API key desde el navegador
    # de otra aplicación. No usa cookies (auth por header/query api_key).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "OPTIONS"],
        allow_headers=["X-API-Key"],
    )

    app.include_router(auth.router, prefix="/api")
    app.include_router(negocios.router, prefix="/api")
    app.include_router(reglas.router, prefix="/api")
    app.include_router(public.router, prefix="/api")
    app.include_router(estadisticas.router, prefix="/api")

    return app


app = create_app()
