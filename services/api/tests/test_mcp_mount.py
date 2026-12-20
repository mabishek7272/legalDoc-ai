from fastapi.testclient import TestClient

from app.main import app


def test_mcp_mounted_at_mcp_path_enforces_auth_end_to_end(monkeypatch):
    # This is the only test in the whole suite that enters the real app's
    # lifespan (which drives mcp.session_manager.run()): that session
    # manager is a process-wide singleton whose run() can only be called
    # once per process (see mcp.server.streamable_http_manager). Both
    # assertions live in one `with` block so there's exactly one lifespan
    # entry for the whole test session.
    monkeypatch.setenv("SERVICE_TOKEN", "secret-token")

    with TestClient(app) as client:
        unauthenticated = client.post(
            "/mcp/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        )

        authenticated = client.post(
            "/mcp/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
            headers={
                "Authorization": "Bearer secret-token",
                "Accept": "application/json, text/event-stream",
            },
        )

    assert unauthenticated.status_code == 401
    # The MCP protocol itself still needs an "initialize" handshake before
    # "tools/list", so this isn't a 200 -- the point here is that a valid
    # token isn't rejected at the auth layer, and (with the lifespan fix)
    # doesn't 500 from the session manager's task group never having
    # started.
    assert authenticated.status_code not in (401, 403, 500)
