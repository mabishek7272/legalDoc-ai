from fastapi import FastAPI

from app.routers import health, status, users

app = FastAPI(title="Legal Intelligence API")

app.include_router(health.router)
app.include_router(users.router)
app.include_router(status.router)
