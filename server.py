#!/usr/bin/env python3
"""HTTP server (stdlib only — no Flask/pip install needed).

Run:  python3 server.py            # http://localhost:8000
      PORT=9000 python3 server.py

Endpoints:
  GET  /                              chat + voice UI
  GET  /api/health
  POST /api/chat        {message, requester?}
  GET  /api/tickets?status=&requester=
  POST /api/tickets     {title, description?, category?, priority?, requester?}
  GET  /api/tickets/<id>
  PATCH /api/tickets/<id>  {status}
  GET  /api/policies/search?q=leave
  POST /api/tools       JSON-RPC 2.0 (MCP-style tools/list, tools/call)
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from app.agent import HelpdeskAgent
from app.tickets import TicketStore
from app.tools import dispatch_jsonrpc

ROOT = Path(__file__).resolve().parent
AGENT = HelpdeskAgent(ticket_store=TicketStore(str(ROOT / "helpdesk.db")))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep demo output clean; no PII in logs
        pass

    def _send_json(self, payload, status=200):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return {}

    def do_GET(self):
        parsed = urlparse(self.path)
        path, query = parsed.path, parse_qs(parsed.query)
        if path in ("/", "/index.html"):
            html = (ROOT / "static" / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
        elif path == "/api/health":
            self._send_json({"status": "ok", "service": "goaified-helpdesk-agent"})
        elif path == "/api/tickets":
            self._send_json({"tickets": AGENT.tickets.list(
                status=(query.get("status") or [None])[0],
                requester=(query.get("requester") or [None])[0])})
        elif path.startswith("/api/tickets/"):
            ticket = AGENT.get_ticket_status(path.rsplit("/", 1)[1])
            self._send_json(ticket or {"error": "ticket not found"},
                            200 if ticket else 404)
        elif path == "/api/policies/search":
            q = (query.get("q") or [""])[0]
            self._send_json({"results": AGENT.search_policy(q)})
        else:
            self._send_json({"error": "not found"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        data = self._read_json()
        try:
            if path == "/api/chat":
                self._send_json(AGENT.chat(data.get("message", ""),
                                           requester=data.get("requester", "anonymous")))
            elif path == "/api/tickets":
                ticket = AGENT.create_ticket(
                    title=data.get("title", ""),
                    description=data.get("description", ""),
                    category=data.get("category"),
                    priority=data.get("priority", "medium"),
                    requester=data.get("requester", "anonymous"))
                self._send_json(ticket, 201)
            elif path == "/api/tools":
                self._send_json(dispatch_jsonrpc(AGENT, data))
            else:
                self._send_json({"error": "not found"}, 404)
        except (ValueError, KeyError) as exc:
            self._send_json({"error": str(exc)}, 400)

    def do_PATCH(self):
        path = urlparse(self.path).path
        data = self._read_json()
        if path.startswith("/api/tickets/"):
            try:
                ticket = AGENT.tickets.update_status(
                    int(path.rsplit("/", 1)[1]), data.get("status", ""))
            except ValueError as exc:
                return self._send_json({"error": str(exc)}, 400)
            return self._send_json(ticket or {"error": "ticket not found"},
                                   200 if ticket else 404)
        self._send_json({"error": "not found"}, 404)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"GoAified helpdesk agent running at http://localhost:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
