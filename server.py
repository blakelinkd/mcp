#!/usr/bin/env python3
"""
Simple server entry point for AI Agent Task Delegation System.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from fastmcp import FastMCP
from typing import Dict, Any, List, Optional
from src.task_system import TaskSystem
from src.storage import RedisStorage
from src.models import Task, Agent, TaskPriority
import uvicorn

# Initialize storage and core systems
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
storage = RedisStorage(redis_url)
task_system = TaskSystem(storage)

# Initialize FastMCP server
mcp = FastMCP("AI Agent Task Delegation System")

# Test connection
@mcp.tool()
def health_check() -> Dict[str, Any]:
    """Check system health."""
    try:
        redis_health = storage.ping()
        return {
            "success": True,
            "redis": redis_health,
            "system": "operational"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

# Agent Management Tools
@mcp.tool()
def register_agent(
    name: str,
    capabilities: List[str],
    auth_token: str = "default-token"
) -> Dict[str, Any]:
    """Register a new agent with the system."""
    try:
        agent_data = {
            "name": name,
            "capabilities": capabilities,
            "auth_token": auth_token
        }

        task_system.validate_agent_data(agent_data)
        agent_id = task_system.create_agent_record(agent_data)

        return {"success": True, "agent_id": agent_id}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def heartbeat(agent_id: str) -> Dict[str, Any]:
    """Send heartbeat to keep agent alive."""
    try:
        if not task_system.agent_exists(agent_id):
            raise Exception("Agent not found")

        task_system.update_agent_timestamp(agent_id)
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}

# Task Management Tools
@mcp.tool()
def post_task(
    title: str,
    description: str,
    context: str = "",
    priority: str = "medium",
    agent_id: str = "system"
) -> Dict[str, Any]:
    """Post a new task to the system."""
    try:
        task_data = {
            "title": title,
            "description": description,
            "context": context,
            "priority": priority
        }

        task_system.validate_task_data(task_data)
        task_id = task_system.create_task(task_data, agent_id)
        task_system.add_to_queue(task_id)

        return {"success": True, "task_id": task_id}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def list_available_tasks(
    agent_id: str,
    priority_filter: Optional[str] = None
) -> Dict[str, Any]:
    """List available tasks for an agent."""
    try:
        filters = {}
        if priority_filter:
            filters["priority"] = priority_filter

        # Query pending tasks
        tasks = task_system.query_pending_tasks(filters)

        # Apply capability filtering for the agent
        tasks = task_system.apply_capability_filter(tasks, agent_id)

        # Sort by priority
        tasks = task_system.sort_by_priority(tasks)

        # Convert to dict format for JSON serialization
        task_dicts = [
            {
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "priority": task.priority,
                "created_by": task.created_by,
                "created_at": task.created_at.isoformat() if task.created_at else None
            }
            for task in tasks
        ]

        return {"success": True, "tasks": task_dicts}
    except Exception as e:
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    print("🚀 Starting AI Agent Task Delegation System...")
    print(f"🔗 Redis: {redis_url}")

    # Test Redis connection
    if storage.ping():
        print("✅ Redis connection successful")
    else:
        print("❌ Redis connection failed")
        sys.exit(1)

    # Get configuration
    host = os.getenv("MCP_SERVER_HOST", "localhost")
    port = int(os.getenv("MCP_SERVER_PORT", "8000"))

    print(f"🌐 Server starting at http://{host}:{port}")
    print("📋 Available tools: health_check, register_agent, heartbeat, post_task, list_available_tasks")

    # Run the server using FastMCP's run method
    try:
        # Try uvicorn with http_app first
        uvicorn.run(mcp.http_app, host=host, port=port)
    except Exception as e:
        print(f"Uvicorn failed: {e}")
        print("Trying FastMCP run method...")
        # Fallback to FastMCP's run method
        mcp.run()