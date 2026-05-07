"""
MCP (Model Context Protocol) Handler
Handles MCP protocol methods and tool definitions
"""

from typing import Dict, List, Any

class MCPHandler:
    """Handles MCP protocol interactions"""

    def __init__(self):
        self.server_info = {
            "name": "servicenow-mcp",
            "version": "1.0.0"
        }

        # Define MCP tools
        self.tools = [
            {
                "name": "search_incidents",
                "description": "Search for incidents in ServiceNow",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "ServiceNow encoded query string (e.g. active=true)"
                        },
                        "limit": {
                            "type": "integer",
                            "default": 5
                        }
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "search_change_requests",
                "description": "Search for change requests in ServiceNow",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "ServiceNow encoded query string"
                        },
                        "limit": {
                            "type": "integer",
                            "default": 5
                        }
                    },
                    "required": ["query"]
                }
            }
        ]

    def handle_initialize(self, params: Dict[str, Any]) -> Dict:
        """Handle MCP initialize request"""
        return {
            "protocolVersion": "2024-11-05",
            "serverInfo": self.server_info,
            "capabilities": {
                "tools": {}
            }
        }

    def handle_tools_list(self) -> Dict:
        """Handle MCP tools/list request"""
        return {
            "tools": self.tools
        }
