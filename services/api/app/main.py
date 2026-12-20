from fastapi import FastAPI

from app.routers import health, users

app = FastAPI(title="Legal Intelligence API")

app.include_router(health.router)
app.include_router(users.router)
