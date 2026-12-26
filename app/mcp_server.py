"""Stdio MCP server: newline-delimited JSON-RPC 2.0.

Run:  python3 -m app.mcp_server
An MCP client (Claude Desktop, Cursor, etc.) can spawn this process
and call search_policy / create_ticket / get_ticket_status /
escalate_to_human. Notifications (no id) get no response, per JSON-RPC.
"""
import json
import sys

from .agent import HelpdeskAgent
from .tickets import TicketStore
from .tools import dispatch_jsonrpc


def main():
    agent = HelpdeskAgent(ticket_store=TicketStore("helpdesk.db"))
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if "id" not in payload:  # notification, e.g. notifications/initialized
            continue
        response = dispatch_jsonrpc(agent, payload)
        sys.stdout.write(json.dumps(response) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
