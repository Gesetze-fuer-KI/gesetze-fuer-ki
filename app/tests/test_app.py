"""The app production serves (server.create_app): /mcp open to everyone, /health, and the docs site next to them."""

from starlette.testclient import TestClient

import server

LIST = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
ACCEPT = {"Accept": "application/json, text/event-stream"}


def test_app_serves_mcp_health_and_site(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("die Doku")
    monkeypatch.setattr(server, "SITE_DIR", tmp_path)
    monkeypatch.delenv("ALLOWED_HOSTS", raising=False)
    with TestClient(server.create_app()) as http:
        assert http.get("/").text == "die Doku"
        health = http.get("/health").json()
        assert health["status"] == "ok" and health["ready"] is False
        started = http.post("/mcp", headers=ACCEPT, json={
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}})
        assert started.status_code == 200


def test_allowed_hosts_refuses_another_host_but_not_the_health_check(monkeypatch):
    monkeypatch.setenv("ALLOWED_HOSTS", "gesetze.example")
    with TestClient(server.create_app()) as http:
        assert http.post("/mcp", headers={**ACCEPT, "Host": "evil.example"}, json=LIST).status_code >= 400
        assert http.get("/health", headers={"Host": "localhost"}).json()["status"] == "ok"
