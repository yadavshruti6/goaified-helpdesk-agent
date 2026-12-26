"""MCP-style tool interface.

Tools are declared with JSON-Schema input definitions (the MCP
`tools/list` shape) and invoked through JSON-RPC 2.0 `tools/call`.
The same dispatch powers:
- POST /api/tools on the HTTP server, and
- app/mcp_server.py, a stdio MCP server an MCP client can spawn.
"""
import json

TOOL_DEFINITIONS = [
    {"name": "search_policy",
     "description": "Search HR/IT policy documents and return cited chunks.",
     "inputSchema": {"type": "object", "properties": {
         "query": {"type": "string"},
         "top_k": {"type": "integer", "default": 3}},
         "required": ["query"]}},
    {"name": "create_ticket",
     "description": "Create a helpdesk ticket (PII is redacted before storage).",
     "inputSchema": {"type": "object", "properties": {
         "title": {"type": "string"}, "description": {"type": "string"},
         "category": {"type": "string"}, "priority": {"type": "string"},
         "requester": {"type": "string"}},
         "required": ["title"]}},
    {"name": "get_ticket_status",
     "description": "Fetch a ticket by id with its current status.",
     "inputSchema": {"type": "object", "properties": {
         "ticket_id": {"type": "integer"}}, "required": ["ticket_id"]}},
    {"name": "escalate_to_human",
     "description": "Escalate an unresolved issue to a human HR/IT specialist.",
     "inputSchema": {"type": "object", "properties": {
         "summary": {"type": "string"}, "requester": {"type": "string"}},
         "required": ["summary"]}},
]


def call_tool(agent, name, arguments):
    arguments = arguments or {}
    if name == "search_policy":
        return agent.search_policy(arguments["query"],
                                   top_k=int(arguments.get("top_k", 3)))
    if name == "create_ticket":
        return agent.create_ticket(
            title=arguments["title"],
            description=arguments.get("description", ""),
            category=arguments.get("category"),
            priority=arguments.get("priority", "medium"),
            requester=arguments.get("requester", "anonymous"))
    if name == "get_ticket_status":
        ticket = agent.get_ticket_status(arguments["ticket_id"])
        if ticket is None:
            raise ValueError(f"ticket {arguments['ticket_id']} not found")
        return ticket
    if name == "escalate_to_human":
        return agent.escalate_to_human(
            arguments["summary"],
            requester=arguments.get("requester", "anonymous"))
    raise ValueError(f"unknown tool: {name}")


def dispatch_jsonrpc(agent, payload):
    """Handle one JSON-RPC 2.0 request dict, return a response dict."""
    request_id = payload.get("id")
    method = payload.get("method", "")
    params = payload.get("params") or {}
    try:
        if method == "initialize":
            result = {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "goaified-helpdesk-agent", "version": "1.0.0"},
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOL_DEFINITIONS}
        elif method == "tools/call":
            output = call_tool(agent, params.get("name"), params.get("arguments"))
            result = {"content": [{"type": "text",
                                   "text": json.dumps(output, indent=2)}],
                      "isError": False}
        else:
            return {"jsonrpc": "2.0", "id": request_id,
                    "error": {"code": -32601, "message": f"method not found: {method}"}}
    except Exception as exc:  # tool errors are reported, never crash the server
        return {"jsonrpc": "2.0", "id": request_id,
                "error": {"code": -32000, "message": str(exc)}}
    return {"jsonrpc": "2.0", "id": request_id, "result": result}
