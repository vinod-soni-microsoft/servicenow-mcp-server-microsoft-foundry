import azure.functions as func
import logging
import json
import os
from typing import Dict, Any
from servicenow_client import ServiceNowClient
from mcp_handler import MCPHandler

# Initialize MCP handler
mcp_handler = MCPHandler()

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

@app.route(route="mcp", methods=["GET", "POST", "OPTIONS"])
async def mcp_endpoint(req: func.HttpRequest) -> func.HttpResponse:
    """
    Main MCP endpoint supporting SSE (Server-Sent Events) transport

    GET: SSE endpoint for MCP communication
    POST: Handle MCP JSON-RPC requests
    OPTIONS: CORS preflight
    """
    logging.info(f'MCP endpoint called: {req.method} {req.url}')

    # Handle CORS preflight
    if req.method == 'OPTIONS':
        return func.HttpResponse(
            status_code=204,
            headers={
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type, Accept',
                'Access-Control-Max-Age': '86400'
            }
        )

    # Handle SSE connection (GET request)
    if req.method == 'GET':
        return handle_sse_connection(req)

    # Handle JSON-RPC request (POST)
    if req.method == 'POST':
        return await handle_jsonrpc_request(req)

    return func.HttpResponse(
        "Method not allowed",
        status_code=405,
        headers={'Access-Control-Allow-Origin': '*'}
    )


def handle_sse_connection(req: func.HttpRequest) -> func.HttpResponse:
    """
    Handle SSE connection for MCP protocol
    Note: Azure Functions has limitations with long-lived SSE connections
    """
    # Send SSE response with endpoint information
    # Note: In a real production environment with proper SSE support, 
    # you might need a different approach for the endpoint URL.
    # Here we assume the client can post back to the same URL.
    response_data = json.dumps({
        "jsonrpc": "2.0",
        "method": "endpoint",
        "params": {
            "endpoint": req.url,
            "capabilities": {
                "tools": True
            }
        }
    })

    sse_message = f"data: {response_data}\n\n"

    return func.HttpResponse(
        sse_message,
        status_code=200,
        headers={
            'Content-Type': 'text/event-stream',
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'Access-Control-Allow-Origin': '*'
        }
    )


async def handle_jsonrpc_request(req: func.HttpRequest) -> func.HttpResponse:
    """Handle MCP JSON-RPC requests"""
    try:
        # Parse request body
        body = req.get_json()
        logging.info(f'Received JSON-RPC request: {body}')

        # Handle different MCP methods
        method = body.get('method')
        params = body.get('params', {})
        request_id = body.get('id')

        response = None

        if method == 'initialize':
            response = mcp_handler.handle_initialize(params)

        elif method == 'tools/list':
            response = mcp_handler.handle_tools_list()

        elif method == 'tools/call':
            tool_name = params.get('name')
            tool_args = params.get('arguments', {})
            response = await handle_tool_call(tool_name, tool_args)

        else:
            response = {
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}"
                }
            }

        # Build JSON-RPC response
        jsonrpc_response = {
            "jsonrpc": "2.0",
            "id": request_id
        }

        if "error" in response:
            jsonrpc_response["error"] = response["error"]
        else:
            jsonrpc_response["result"] = response

        return func.HttpResponse(
            json.dumps(jsonrpc_response),
            status_code=200,
            headers={
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            }
        )

    except ValueError as e:
        logging.error(f'Invalid JSON: {e}')
        return func.HttpResponse(
            json.dumps({
                "jsonrpc": "2.0",
                "error": {
                    "code": -32700,
                    "message": "Parse error"
                },
                "id": None
            }),
            status_code=400,
            headers={
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            }
        )

    except Exception as e:
        logging.error(f'Error handling request: {e}')
        return func.HttpResponse(
            json.dumps({
                "jsonrpc": "2.0",
                "error": {
                    "code": -32603,
                    "message": f"Internal error: {str(e)}"
                },
                "id": None
            }),
            status_code=500,
            headers={
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            }
        )


async def handle_tool_call(tool_name: str, arguments: Dict[str, Any]) -> Dict:
    """Route tool calls to appropriate ServiceNow client functions"""
    try:
        client = ServiceNowClient()
        
        if tool_name == 'search_incidents':
            query = arguments.get('query')
            limit = arguments.get('limit', 5)
            if not query:
                return {
                    "error": {
                        "code": -32602,
                        "message": "Missing required parameter: query"
                    }
                }
            data = client.search_incidents(query, limit)

        elif tool_name == 'search_change_requests':
            query = arguments.get('query')
            limit = arguments.get('limit', 5)
            if not query:
                return {
                    "error": {
                        "code": -32602,
                        "message": "Missing required parameter: query"
                    }
                }
            data = client.search_change_requests(query, limit)

        else:
            return {
                "error": {
                    "code": -32601,
                    "message": f"Unknown tool: {tool_name}"
                }
            }

        # Return results in MCP format
        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(data, indent=2)
                }
            ]
        }

    except Exception as e:
        logging.error(f'Error executing tool {tool_name}: {e}')
        return {
            "error": {
                "code": -32603,
                "message": f"Error executing tool: {str(e)}"
            }
        }

@app.route(route="health", methods=["GET"])
def health_check(req: func.HttpRequest) -> func.HttpResponse:
    """Health check endpoint"""
    return func.HttpResponse(
        json.dumps({"status": "healthy"}),
        status_code=200,
        headers={
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        }
    )
