"""
Main FastMCP application for AI Agent Task Delegation System.
"""

import os
from fastmcp import FastMCP
from typing import Dict, Any, List, Optional
from .task_system import TaskSystem
from .storage import RedisStorage
from .models import Task, Agent, TaskPriority, ComplexityScores
import uvicorn


# Initialize storage and core systems
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
storage = RedisStorage(redis_url)
task_system = TaskSystem(storage)

# Initialize FastMCP server
mcp = FastMCP("AI Agent Task Delegation")


# Agent Management Tools
@mcp.tool()
def register_agent(
    name: str,
    capabilities: List[str],
    auth_token: str = "default-token",
    complexity_range: Optional[Dict[str, float]] = None,
    context_limits: Optional[Dict[str, int]] = None
) -> Dict[str, Any]:
    """Register a new agent with the system."""
    try:
        agent_data = {
            "name": name,
            "capabilities": capabilities,
            "auth_token": auth_token,
            "complexity_range": complexity_range,
            "context_limits": context_limits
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
    dependencies: Optional[List[str]] = None,
    agent_id: str = "system"
) -> Dict[str, Any]:
    """Post a new task to the system."""
    try:
        task_data = {
            "title": title,
            "description": description,
            "context": context,
            "priority": priority,
            "dependencies": dependencies or []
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
    filters: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """List available tasks for an agent."""
    try:
        # Query pending tasks
        tasks = task_system.query_pending_tasks(filters)

        # Apply capability filtering for the agent (always applied)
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
                "created_at": task.created_at.isoformat(),
                "complexity": task.complexity.model_dump() if task.complexity else None
            }
            for task in tasks
        ]

        return {"success": True, "tasks": task_dicts}
    except Exception as e:
        return {"success": False, "error": str(e)}


@mcp.tool()
def claim_task(task_id: str, agent_id: str) -> Dict[str, Any]:
    """Claim a task for execution."""
    try:
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if task.status != "pending":
            raise Exception("Task already claimed")

        if not task_system.acquire_lock(task_id, agent_id):
            raise Exception("Lock acquisition failure")

        task_system.update_task_status(task_id, "claimed")
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


@mcp.tool()
def complete_task(
    task_id: str,
    agent_id: str,
    results: Dict[str, Any]
) -> Dict[str, Any]:
    """Complete a task with results."""
    try:
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if task.status == "completed":
            raise Exception("Task already completed")

        if task.claimed_by != agent_id:
            raise Exception("Agent doesn't own task")

        task_system.update_task_status(task_id, "completed")
        task_system.store_results(task_id, results)
        task_system.release_lock(task_id, agent_id)

        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


@mcp.tool()
def abandon_task(task_id: str, agent_id: str) -> Dict[str, Any]:
    """Abandon a claimed task."""
    try:
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if task.claimed_by != agent_id:
            raise Exception("Agent doesn't own task")

        task_system.update_task_status(task_id, "pending")
        task_system.release_lock(task_id, agent_id)

        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


# Task Monitoring Tools
@mcp.tool()
def get_task_status(task_id: str, agent_id: str) -> Dict[str, Any]:
    """Get task status."""
    try:
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if not task_system.validate_access(agent_id, task):
            raise Exception("Access denied")

        return {"success": True, "status": task.status}
    except Exception as e:
        return {"success": False, "error": str(e)}


@mcp.tool()
def get_task_results(task_id: str, agent_id: str) -> Dict[str, Any]:
    """Get task completion results."""
    try:
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if task.status != "completed":
            raise Exception("Task not completed")

        if not task_system.validate_access(agent_id, task):
            raise Exception("Access denied")

        results = task_system.get_task_results(task_id)
        if not results:
            raise Exception("Results not found")

        return {"success": True, "results": results}
    except Exception as e:
        return {"success": False, "error": str(e)}


# Health check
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


if __name__ == "__main__":
    # Get configuration from environment
    host = os.getenv("MCP_SERVER_HOST", "0.0.0.0")
    port = int(os.getenv("MCP_SERVER_PORT", "8000"))

    # Run the server
    uvicorn.run(mcp.http_app(), host=host, port=port)