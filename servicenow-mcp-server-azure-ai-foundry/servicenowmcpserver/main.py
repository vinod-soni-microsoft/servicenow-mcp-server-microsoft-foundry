from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import json
import os
from servicenow_client import ServiceNowClient

# Initialize FastAPI
app = FastAPI(title="ServiceNow MCP Server")

class QueryRequest(BaseModel):
    query: str
    limit: int = 5

@app.get("/")
async def root():
    return {"status": "running", "service": "ServiceNow MCP Server"}

@app.post("/mcp/search_incidents")
async def search_incidents_endpoint(request: QueryRequest):
    """
    MCP Tool: Search Incidents
    """
    try:
        client = ServiceNowClient()
        results = client.search_incidents(request.query, request.limit)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/mcp/search_change_requests")
async def search_change_requests_endpoint(request: QueryRequest):
    """
    MCP Tool: Search Change Requests
    """
    try:
        client = ServiceNowClient()
        results = client.search_change_requests(request.query, request.limit)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # For local debugging
    uvicorn.run(app, host="0.0.0.0", port=8000)
