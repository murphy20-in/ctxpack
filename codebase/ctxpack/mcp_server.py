from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from ctxpack.compiler import compile as compile_context
from ctxpack.compiler import emit_mcp_response
from ctxpack.config import load_config
from ctxpack.contracts.constants import MCP_DEFAULT_HOST, MCP_DEFAULT_PORT
from ctxpack.contracts.models import SchemaCtx


class MCPServer:
    def __init__(self, host: str = MCP_DEFAULT_HOST, port: int = MCP_DEFAULT_PORT) -> None:
        self.host = host
        self.port = port
        self._server: Any = None

    def start(self) -> None:
        try:
            from http.server import BaseHTTPRequestHandler, HTTPServer
        except ImportError:
            print("Install httpx for MCP server support")
            return

        class MCPHandler(BaseHTTPRequestHandler):
            server_instance: MCPServer = None  # type: ignore[assignment]

            def do_GET(self) -> None:
                if self.path == "/ctxpack_get_context":
                    self._handle_get_context()
                elif self.path == "/ctxpack_audit":
                    self._handle_audit()
                else:
                    self.send_response(404)
                    self.end_headers()
                    self.wfile.write(b"Not found")

            def do_POST(self) -> None:
                if self.path == "/ctxpack_save_note":
                    self._handle_save_note()
                elif self.path == "/ctxpack_save_session":
                    self._handle_save_session()
                else:
                    self.send_response(404)
                    self.end_headers()
                    self.wfile.write(b"Not found")

            def _handle_get_context(self) -> None:
                try:
                    repo = self._find_repo()
                    config = load_config(repo / ".ctx" / "config.yaml")
                    schema_text = (repo / ".ctx" / "schema.ctx.yaml").read_text()
                    raw = yaml.safe_load(schema_text)
                    schema = SchemaCtx(**raw)
                    from ctxpack.contracts.models import SessionContext
                    compiled = compile_context(schema, SessionContext(), config)
                    data = emit_mcp_response(compiled)
                    self._json_response(data)
                except Exception as e:
                    self._json_response({"error": str(e)}, status=500)

            def _handle_audit(self) -> None:
                try:
                    repo = self._find_repo()
                    from ctxpack.audit import audit
                    config = load_config(repo / ".ctx" / "config.yaml")
                    schema_text = (repo / ".ctx" / "schema.ctx.yaml").read_text()
                    raw = yaml.safe_load(schema_text)
                    schema = SchemaCtx(**raw)
                    result = audit(schema, None, config, repo)
                    self._json_response({
                        "sections": result.sections,
                        "total_tokens": result.total_tokens,
                        "warnings": [w.message for w in result.drift_warnings],
                    })
                except Exception as e:
                    self._json_response({"error": str(e)}, status=500)

            def _handle_save_note(self) -> None:
                try:
                    length = int(self.headers.get("Content-Length", 0))
                    body = json.loads(self.rfile.read(length)) if length else {}
                    note = body.get("note", "")
                    if not note:
                        self._json_response(
                        {"saved": False, "error": "no note provided"}, status=400
                    )
                        return
                    repo = self._find_repo()
                    notes_file = repo / ".ctx" / ".session_notes"
                    with notes_file.open("a") as f:
                        f.write(note + "\n")
                    self._json_response({"saved": True})
                except Exception as e:
                    self._json_response({"saved": False, "error": str(e)}, status=500)

            def _handle_save_session(self) -> None:
                try:
                    repo = self._find_repo()
                    from ctxpack.session import SessionManager
                    mgr = SessionManager()
                    load_result = mgr.load(repo_path=repo)
                    if not load_result.ok:
                        self._json_response(
                            {"result": "failed", "error": load_result.errors},
                            status=500,
                        )
                        return
                    result = mgr.save()
                    self._json_response({"result": "saved" if result.ok else "failed"})
                except Exception as e:
                    self._json_response({"result": "error", "error": str(e)}, status=500)

            def _find_repo(self) -> Path:
                cwd = Path.cwd()
                for parent in [cwd] + list(cwd.parents):
                    if (parent / ".ctx").is_dir():
                        return parent
                raise FileNotFoundError("No .ctx/ found")

            def _json_response(self, data: dict[str, Any], status: int = 200) -> None:
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(data).encode())

        MCPHandler.server_instance = self
        server = HTTPServer((self.host, self.port), MCPHandler)
        print(f"MCP server listening on {self.host}:{self.port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            server.shutdown()

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
