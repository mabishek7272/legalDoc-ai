from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.mcp_server import build_mcp_app, mcp
from app.routers import health, status, users

_mcp_app = build_mcp_app()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Mounting a Starlette sub-app via app.mount() does not forward
    # lifespan events to it, so the MCP session manager's task group
    # never starts (it raises "Task group is not initialized" on first
    # request) unless we drive it here. This is the pattern the mcp SDK's
    # own FastMCP.session_manager docstring describes for mounting FastMCP
    # inside another ASGI app. _mcp_app must be built (streamable_http_app
    # called) before this runs, which happens at module import above.
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Legal Intelligence API", lifespan=lifespan)

app.include_router(health.router)
app.include_router(users.router)
app.include_router(status.router)
app.mount("/mcp", _mcp_app)
