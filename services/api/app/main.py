from fastapi import FastAPI

from app.routers import health

app = FastAPI(title="Legal Intelligence API")

app.include_router(health.router)
