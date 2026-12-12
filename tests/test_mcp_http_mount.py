"""MCP streamable-http 挂载测试。

容器部署时龙虾走 HTTP（/mcp），宿主机 stdio 入口不变。
断言：/mcp 能完成 initialize；/api/* 没被 mount 吞掉；挂错路径拿不到 MCP。

三个断言放同一个用例：官方 SDK 的 session manager 全进程只允许 run() 一次，
没法每个用例各起一遍 lifespan。
"""

from fastapi.testclient import TestClient

from app.api import app

_INIT = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "test", "version": "0"},
    },
}

_HEADERS = {"Accept": "application/json, text/event-stream"}


def test_mcp_mount_on_dashboard(fresh_db):
    # base_url 带 127.0.0.1:端口：SDK 的 DNS-rebinding 防护只认 127.0.0.1:<port>
    # 形态的 Host 头（不带端口的裸 host 也会被 421 拒掉）。
    with TestClient(app, base_url="http://127.0.0.1:8899") as client:
        resp = client.post("/mcp", json=_INIT, headers=_HEADERS)
        assert resp.status_code in (200, 202)

        state = client.get("/api/state")
        assert state.status_code == 200
        assert "projects" in state.json()

        wrong = client.post("/mcp/mcp", json=_INIT, headers=_HEADERS)
        assert wrong.status_code == 404
