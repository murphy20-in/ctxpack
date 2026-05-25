from __future__ import annotations

from ctxpack.mcp_server import MCPServer


class TestMCP:
    def test_mcp_port_defaults(self) -> None:
        server = MCPServer()
        assert server.port == 6754

    def test_mcp_custom_port(self) -> None:
        server = MCPServer(port=9999)
        assert server.port == 9999
        assert server.host == "localhost"
