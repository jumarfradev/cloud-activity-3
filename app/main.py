"""Application entry-point.

Creates the FastAPI application, initialises Tortoise ORM on startup (schemas are
created by Aerich migrations in production; ``generate_schemas`` may be enabled
for local/dev use), wires the two app routers and registers a single handler
that maps any ``DomainError`` to its HTTP status code.
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from tortoise.contrib.fastapi import register_tortoise

from app.authentication.api.router import router as authentication_router
from app.config import settings
from app.database import TORTOISE_ORM
from app.files.api.router import router as files_router
from app.shared.exceptions import DomainError

app = FastAPI(
    title="Cloud Computing · Activity 3 · Clean/Hexagonal FastAPI + PostgreSQL",
    description=(
        "Authentication and file-storage API organised with SOLID principles and "
        "hexagonal architecture (api / domain / persistence / dependency_injection), "
        "persisting to PostgreSQL through the Tortoise ORM. Tokens are sent in the "
        "`Auth` header."
    ),
    version="3.0.0",
)

# Tortoise ORM lifecycle. Schemas are created by Aerich migrations in
# production; ``generate_schemas`` can be enabled locally for convenience.
register_tortoise(
    app,
    config=TORTOISE_ORM,
    generate_schemas=settings.generate_schemas,
    add_exception_handlers=False,
)


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


app.include_router(authentication_router)
app.include_router(files_router)


@app.get("/", tags=["health"], summary="Health check")
def health() -> dict:
    return {"status": "ok"}
