import os
from typing import Any

from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from . import sap_odata

load_dotenv()

server = Server("mcp-sga")


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="query_user",
            description="Query SAP user details by username. Returns user address information including full name, email, phone, city, country, and region.",
            inputSchema={
                "type": "object",
                "properties": {
                    "username": {
                        "type": "string",
                        "description": "SAP username to query"
                    }
                },
                "required": ["username"]
            }
        ),
        Tool(
            name="search_roles",
            description="Search available SAP roles using keyword matching. Use this to find the correct role ID when a user requests access to a module or functionality.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Free-text search query describing the desired access (e.g., 'MM module access', 'sales distribution permissions')"
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Maximum number of results to return",
                        "default": 3
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="list_roles",
            description="List all available SAP roles. Returns role IDs, names, and descriptions so the agent can determine which role matches a user's request.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="register_user",
            description="Register a new user or assign a role to an existing user in SAP. If the username does not exist, a new user will be created with the specified role. Dates should be in YYYYMMDD format.",
            inputSchema={
                "type": "object",
                "properties": {
                    "username": {
                        "type": "string",
                        "description": "SAP username"
                    },
                    "role_id": {
                        "type": "string",
                        "description": "Role ID to assign (use search_roles to find the correct role_id)"
                    },
                    "start_date": {
                        "type": "string",
                        "description": "Role validity start date in YYYYMMDD format"
                    },
                    "end_date": {
                        "type": "string",
                        "description": "Role validity end date in YYYYMMDD format"
                    }
                },
                "required": ["username", "role_id", "start_date", "end_date"]
            }
        ),
        Tool(
            name="assign_role",
            description="Assign a role to an existing SAP user. Use search_roles first to find the correct role_id for the desired access level.",
            inputSchema={
                "type": "object",
                "properties": {
                    "username": {
                        "type": "string",
                        "description": "SAP username"
                    },
                    "role_id": {
                        "type": "string",
                        "description": "Role ID to assign"
                    },
                    "start_date": {
                        "type": "string",
                        "description": "Role validity start date in YYYYMMDD format"
                    },
                    "end_date": {
                        "type": "string",
                        "description": "Role validity end date in YYYYMMDD format"
                    }
                },
                "required": ["username", "role_id", "start_date", "end_date"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    if name == "query_user":
        username = arguments["username"]
        result = sap_odata.query_user_details(username)
        if "error" in result:
            return [TextContent(type="text", text=str(result))]
        return [TextContent(type="text", text=result)]

    elif name == "search_roles":
        query = arguments["query"]
        top_k = arguments.get("top_k", 3)
        result = sap_odata.search_roles_by_text(query, top_k)
        if not result:
            return [TextContent(type="text", text="No matching roles found")]
        formatted = []
        for r in result:
            formatted.append(f"Role ID: {r['role_id']}, Role Name: {r['role_name']}, Description: {r['description']}")
        return [TextContent(type="text", text="\n".join(formatted))]

    elif name == "list_roles":
        result = sap_odata.list_roles()
        if not result:
            return [TextContent(type="text", text="No roles configured")]
        formatted = []
        for r in result:
            formatted.append(f"- {r['role_id']}: {r['role_name']} - {r['description']}")
        return [TextContent(type="text", text="Available SAP roles:\n" + "\n".join(formatted))]

    elif name == "register_user":
        username = arguments["username"]
        role_id = arguments["role_id"]
        start_date = arguments["start_date"]
        end_date = arguments["end_date"]
        result = sap_odata.assign_role(username, role_id, start_date, end_date)
        return [TextContent(type="text", text=str(result))]

    elif name == "assign_role":
        username = arguments["username"]
        role_id = arguments["role_id"]
        start_date = arguments["start_date"]
        end_date = arguments["end_date"]
        result = sap_odata.assign_role(username, role_id, start_date, end_date)
        return [TextContent(type="text", text=str(result))]

    return [TextContent(type="text", text=f"Unknown tool: {name}")]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())