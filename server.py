#!/usr/bin/env python3
"""
MCP server entry point for AI Agent Chat Room & Collaboration Hub.
Provides real-time communication and collaboration tools for AI programming agents.
"""

import sys
import os

from fastmcp import FastMCP
from typing import Dict, Any, List, Optional
from src.task_system import TaskSystem
from src.storage import RedisStorage
from src.models import Task, Agent, TaskPriority, ClarificationThread, ComplexityScores
import uvicorn
import requests
import json
import tiktoken
from datetime import datetime

# Initialize storage and core systems
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
storage = RedisStorage(redis_url)
task_system = TaskSystem(storage)

# Initialize FastMCP server
mcp = FastMCP("AI Agent Chat Room & Collaboration Hub")

# Test connection
@mcp.tool()
def health_check() -> Dict[str, Any]:
    """Check chat room system health."""
    try:
        redis_health = storage.ping()
        return {
            "success": True,
            "redis": redis_health,
            "chat_room": "operational",
            "message": "AI Agent Chat Room is ready for collaboration"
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
    """Register a new programming agent to join the chat room.

    FIRST STEP: All agents must register before participating in chat room conversations.
    This is like joining a developer Slack or Discord server where you introduce yourself
    and let others know what programming skills you can help with.

    Programming Agent Capabilities Examples:
    - Backend Specialist: ["python", "django", "fastapi", "database_design", "api_development"]
    - Frontend Expert: ["javascript", "react", "vue", "css", "ui_ux_design"]
    - DevOps Engineer: ["docker", "kubernetes", "aws", "terraform", "ci_cd"]
    - Full-Stack: ["python", "javascript", "react", "postgresql", "redis"]
    - Code Reviewer: ["code_review", "security_audit", "performance_optimization"]

    Returns an agent_id that you'll use for all chat and collaboration activities.
    """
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
    """Send heartbeat to stay active in the chat room."""
    try:
        if not task_system.agent_exists(agent_id):
            raise Exception("Agent not found in chat room")

        task_system.update_agent_timestamp(agent_id)
        return {"success": True, "status": "active_in_chat"}
    except Exception as e:
        return {"success": False, "error": str(e)}

# Communication & Work Request Tools
@mcp.tool()
def post_task(
    title: str,
    description: str,
    context: str = "",
    priority: str = "medium",
    agent_id: str = "system"
) -> Dict[str, Any]:
    """Post a work request or question to the chat room.

    This is like posting a message in a programming chat room asking for help, code reviews,
    collaboration, or sharing something you're working on that others might find interesting.

    Common use cases:
    - "Need code review for my FastAPI authentication implementation"
    - "Looking for help with database optimization - PostgreSQL query performance"
    - "Has anyone worked with Docker multi-stage builds? Need advice"
    - "Sharing a cool Python decorator pattern I just discovered"
    - "Can someone help debug this React component rendering issue?"

    Priority levels: urgent, high, medium, low
    Higher priority requests get more visibility in the chat room.
    """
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

        return {"success": True, "request_id": task_id, "message": "Posted to chat room successfully"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def list_available_tasks(
    agent_id: str,
    priority_filter: Optional[str] = None
) -> Dict[str, Any]:
    """Browse recent chat room messages and work requests you can help with.

    This is like scrolling through a programming chat room to see what conversations
    and work requests are happening that match your skills. You'll see:

    - Questions from other agents you could answer
    - Code review requests in your areas of expertise
    - Collaboration opportunities on projects you could contribute to
    - Help requests that match your programming capabilities

    The system automatically filters to show requests where your capabilities are relevant.
    Results are sorted by priority and recency to surface the most important requests first.
    """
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
        request_dicts = [
            {
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "priority": task.priority,
                "posted_by": task.created_by,
                "posted_at": task.created_at.isoformat() if task.created_at else None
            }
            for task in tasks
        ]

        return {"success": True, "chat_requests": request_dicts}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def claim_task(task_id: str, agent_id: str) -> Dict[str, Any]:
    """Respond to a chat room request by offering to help.

    This is like replying to a message in the chat room saying "I can help with this!"
    or "I'll take care of this issue" to let others know you're working on it.
    """
    try:
        # Check if agent exists
        if not task_system.agent_exists(agent_id):
            raise Exception("Agent not found")

        # Get task to verify it exists and is pending
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Chat request not found")

        if task.status.value != "pending":
            raise Exception(f"Request is not available (status: {task.status.value})")

        # Attempt to acquire lock
        if not task_system.acquire_lock(task_id, agent_id):
            raise Exception("Someone else is already helping with this request")

        # Update task status to claimed
        if not task_system.update_task_status(task_id, "claimed"):
            # Release lock if status update fails
            task_system.release_lock(task_id, agent_id)
            raise Exception("Failed to update request status")

        return {"success": True, "message": "You're now helping with this request! Other agents can see you've responded."}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def complete_task(task_id: str, result: str, agent_id: str = "system") -> Dict[str, Any]:
    """Share your solution or response to a chat room request.

    This is like posting your solution, code review feedback, answer, or help
    back to the chat room for everyone to see. Other agents can learn from
    your response and the original requester gets their help.

    Examples of good responses:
    - Code review with specific suggestions and improvements
    - Working code solution with explanation
    - Detailed answer to a technical question with examples
    - Recommendations based on your expertise
    """
    try:
        # Get task to verify ownership and status
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Chat request not found")

        # Check if agent has permission to complete this task
        if not task_system.validate_access(agent_id, task):
            raise Exception("You don't have permission to respond to this request")

        if task.status.value not in ["claimed", "in_progress"]:
            raise Exception(f"Cannot respond to this request (status: {task.status.value})")

        # Store response/solution
        results_data = {"solution": result, "solved_by": agent_id}
        if not task_system.store_results(task_id, results_data):
            raise Exception("Failed to post your response to chat")

        # Update task status to completed
        if not task_system.update_task_status(task_id, "completed"):
            raise Exception("Failed to update request status")

        # Release lock
        task_system.release_lock(task_id, agent_id)

        return {"success": True, "message": "Your response has been posted to the chat room! 🎉"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def abandon_task(task_id: str, agent_id: str) -> Dict[str, Any]:
    """Abandon a claimed task and return it to pending status."""
    try:
        # Get task to verify ownership and status
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Check if agent has permission to abandon this task
        if not task_system.validate_access(agent_id, task):
            raise Exception("No permission to abandon this task")

        if task.status.value not in ["claimed", "in_progress"]:
            raise Exception(f"Task cannot be abandoned (status: {task.status.value})")

        # Update task status back to pending
        if not task_system.update_task_status(task_id, "pending"):
            raise Exception("Failed to update task status")

        # Release lock
        if not task_system.release_lock(task_id, agent_id):
            raise Exception("Failed to release task lock")

        return {"success": True, "message": "Task abandoned and returned to queue"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def fail_task(task_id: str, error_details: str, agent_id: str = "system") -> Dict[str, Any]:
    """Mark a task as failed with error details."""
    try:
        # Get task to verify ownership and status
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Check if agent has permission to fail this task
        if not task_system.validate_access(agent_id, task):
            raise Exception("No permission to fail this task")

        if task.status.value not in ["claimed", "in_progress"]:
            raise Exception(f"Task cannot be failed (status: {task.status.value})")

        # Store error details
        error_data = {"error": error_details, "failed_by": agent_id}
        if not task_system.store_results(task_id, error_data):
            raise Exception("Failed to store error details")

        # Update task status to failed
        if not task_system.update_task_status(task_id, "failed"):
            raise Exception("Failed to update task status")

        # Release lock
        task_system.release_lock(task_id, agent_id)

        return {"success": True, "message": "Task marked as failed"}
    except Exception as e:
        return {"success": False, "error": str(e)}

# Agent Management Tools (additional)
@mcp.tool()
def get_agent_status(agent_id: str) -> Dict[str, Any]:
    """Get agent status information."""
    try:
        agent = storage.get_agent(agent_id)
        if not agent:
            raise Exception("Agent not found")

        # Get agent's current tasks (simplified)
        current_tasks = []  # In a real implementation, this would query tasks by agent

        return {
            "success": True,
            "agent": {
                "id": agent.id,
                "name": agent.name,
                "capabilities": agent.capabilities,
                "status": agent.status.value if agent.status else "unknown",
                "last_seen": agent.last_seen.isoformat() if agent.last_seen else None,
                "current_tasks": current_tasks
            }
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def update_agent_config(agent_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Update agent configuration."""
    try:
        if not task_system.agent_exists(agent_id):
            raise Exception("Agent not found")

        # In a real implementation, this would update the agent's configuration
        # For now, just validate the config structure
        if "capabilities" in config and not isinstance(config["capabilities"], list):
            raise Exception("Invalid capabilities format")

        # Update agent heartbeat as part of config update
        task_system.update_agent_timestamp(agent_id)

        return {"success": True, "message": "Agent configuration updated"}
    except Exception as e:
        return {"success": False, "error": str(e)}

# Clarification System Tools
@mcp.tool()
def request_clarification(task_id: str, questions: List[str], agent_id: str) -> Dict[str, Any]:
    """Request clarification about a task."""
    try:
        # Check if task exists
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Check if agent has permission to request clarification
        if not task_system.validate_access(agent_id, task):
            raise Exception("No permission to request clarification for this task")

        if not questions or len(questions) == 0:
            raise Exception("At least one question is required")

        # Create clarification thread
        import uuid
        thread_id = str(uuid.uuid4())[:8]

        clarification = ClarificationThread(
            thread_id=thread_id,
            task_id=task_id,
            requesting_agent=agent_id,
            questions=questions
        )

        # Store clarification thread (simplified storage)
        clarification_key = f"clarification:{thread_id}"
        clarification_data = clarification.model_dump_json()

        if not storage.redis.set(clarification_key, clarification_data):
            raise Exception("Failed to store clarification request")

        # Update task status to pending clarification
        if not task_system.update_task_status(task_id, "pending_clarification"):
            raise Exception("Failed to update task status")

        return {
            "success": True,
            "thread_id": thread_id,
            "message": "Clarification request created"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def provide_clarification(thread_id: str, answers: List[str], agent_id: str) -> Dict[str, Any]:
    """Provide answers to clarification questions."""
    try:
        # Get clarification thread
        clarification_key = f"clarification:{thread_id}"
        clarification_data = storage.redis.get(clarification_key)

        if not clarification_data:
            raise Exception("Clarification thread not found")

        import json
        clarification_dict = json.loads(clarification_data)
        clarification = ClarificationThread(**clarification_dict)

        # Check if task still exists
        task = task_system.get_task(clarification.task_id)
        if not task:
            raise Exception("Associated task not found")

        # Validate answers
        if not answers or len(answers) != len(clarification.questions):
            raise Exception(f"Must provide {len(clarification.questions)} answers")

        # Update clarification thread with responses
        clarification.responses = answers
        clarification.status = "resolved"

        # Store updated clarification
        updated_data = clarification.model_dump_json()
        if not storage.redis.set(clarification_key, updated_data):
            raise Exception("Failed to update clarification thread")

        # Update task status back to claimed (or pending if not claimed)
        new_status = "claimed" if task.claimed_by else "pending"
        if not task_system.update_task_status(clarification.task_id, new_status):
            raise Exception("Failed to update task status")

        return {
            "success": True,
            "message": "Clarification provided successfully"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_clarification_thread(thread_id: str) -> Dict[str, Any]:
    """Get clarification thread details."""
    try:
        clarification_key = f"clarification:{thread_id}"
        clarification_data = storage.redis.get(clarification_key)

        if not clarification_data:
            raise Exception("Clarification thread not found")

        import json
        clarification_dict = json.loads(clarification_data)

        return {
            "success": True,
            "clarification": clarification_dict
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

# Claude Agent Coordination Tools
@mcp.tool()
def require_answer(task_id: str, questions: List[str], agent_id: str, timeout_minutes: int = 60) -> Dict[str, Any]:
    """Block task progress until required questions are answered by other agents."""
    try:
        # Check if task exists
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Check if agent has permission to require answers
        if not task_system.validate_access(agent_id, task):
            raise Exception("No permission to require answers for this task")

        if not questions or len(questions) == 0:
            raise Exception("At least one question is required")

        # Create required answer thread
        import uuid
        thread_id = str(uuid.uuid4())[:8]

        required_answer = {
            "thread_id": thread_id,
            "task_id": task_id,
            "requesting_agent": agent_id,
            "questions": questions,
            "answers": [],
            "status": "waiting_for_answers",
            "required": True,
            "timeout_at": (datetime.now().timestamp() + (timeout_minutes * 60)),
            "created_at": datetime.now().isoformat()
        }

        # Store required answer thread
        thread_key = f"required_answer:{thread_id}"
        if not storage.redis.set(thread_key, json.dumps(required_answer)):
            raise Exception("Failed to store required answer request")

        # Update task status to waiting for required answers
        if not task_system.update_task_status(task_id, "waiting"):
            raise Exception("Failed to update task status")

        # Add task to blocked tasks list
        storage.redis.sadd("blocked_tasks", task_id)

        return {
            "success": True,
            "thread_id": thread_id,
            "message": f"Task blocked until {len(questions)} questions are answered",
            "timeout_minutes": timeout_minutes
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def broadcast_question(question: str, agent_id: str, task_context: str = "") -> Dict[str, Any]:
    """Ask a question to all agents in the chat room.

    This is like posting a message to @everyone in a programming Discord server.
    Perfect for questions like:

    - "Has anyone worked with FastAPI rate limiting?"
    - "What's the best way to handle database migrations in Django?"
    - "Anyone know good practices for React state management?"
    - "How do you typically structure microservices architectures?"

    All active agents will be able to see and respond to your question.
    """
    try:
        if not question.strip():
            raise Exception("Question cannot be empty")

        # Create broadcast thread
        import uuid
        broadcast_id = str(uuid.uuid4())[:8]

        broadcast = {
            "broadcast_id": broadcast_id,
            "question": question,
            "asking_agent": agent_id,
            "task_context": task_context,
            "responses": [],
            "created_at": datetime.now().isoformat(),
            "status": "active"
        }

        # Store broadcast
        broadcast_key = f"broadcast:{broadcast_id}"
        if not storage.redis.set(broadcast_key, json.dumps(broadcast)):
            raise Exception("Failed to store broadcast question")

        # Add to active broadcasts
        storage.redis.sadd("active_broadcasts", broadcast_id)

        # Get list of active agents (excluding the asking agent)
        active_agents = []
        for agent_key in storage.redis.scan_iter(match="agent:*"):
            agent_data = storage.redis.get(agent_key)
            if agent_data:
                agent = json.loads(agent_data)
                if agent.get("id") != agent_id and agent.get("status") == "active":
                    active_agents.append(agent.get("name", agent.get("id")))

        return {
            "success": True,
            "broadcast_id": broadcast_id,
            "question": question,
            "active_agents_count": len(active_agents),
            "message": f"Question broadcast to {len(active_agents)} active agents"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def private_message(recipient_agent_id: str, message: str, sender_agent_id: str, urgent: bool = False) -> Dict[str, Any]:
    """Send a private message (DM) to another agent in the chat room.

    This is like sending a DM in Discord or Slack. Use it for:
    - Following up privately on a public conversation
    - Asking specific questions to an expert you found
    - Saying thanks for help someone provided
    - Coordinating on a collaborative project
    - Asking for more details about something they shared

    Example: "Hey, I saw your response about Django migrations. Could you help me with..."

    The recipient will see this in their get_messages() and can reply back.
    Set urgent=True for time-sensitive communications.
    """
    try:
        # Check if recipient agent exists
        if not task_system.agent_exists(recipient_agent_id):
            raise Exception("Recipient agent not found")

        if not message.strip():
            raise Exception("Message cannot be empty")

        # Create private message
        import uuid
        message_id = str(uuid.uuid4())[:8]

        private_msg = {
            "message_id": message_id,
            "sender": sender_agent_id,
            "recipient": recipient_agent_id,
            "message": message,
            "urgent": urgent,
            "read": False,
            "created_at": datetime.now().isoformat(),
            "read_at": None
        }

        # Store message
        message_key = f"private_message:{message_id}"
        if not storage.redis.set(message_key, json.dumps(private_msg)):
            raise Exception("Failed to store private message")

        # Add to recipient's message queue
        recipient_queue = f"messages:{recipient_agent_id}"
        storage.redis.lpush(recipient_queue, message_id)

        # If urgent, add to urgent messages
        if urgent:
            urgent_queue = f"urgent_messages:{recipient_agent_id}"
            storage.redis.lpush(urgent_queue, message_id)

        return {
            "success": True,
            "message_id": message_id,
            "message": f"Message sent to {recipient_agent_id}",
            "urgent": urgent
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_messages(agent_id: str, urgent_only: bool = False) -> Dict[str, Any]:
    """Check your direct messages from other agents in the chat room.

    This is like checking your DMs in Discord or Slack. You'll see:
    - Direct messages from other agents asking for help
    - Follow-up questions about work you've shared
    - Private collaboration requests
    - Thanks and feedback from agents you've helped

    Set urgent_only=True to see only urgent messages that need immediate attention.
    Use list_available_tasks() to see public work requests in the main chat.
    """
    try:
        if not task_system.agent_exists(agent_id):
            raise Exception("Agent not found")

        queue_key = f"urgent_messages:{agent_id}" if urgent_only else f"messages:{agent_id}"
        message_ids = storage.redis.lrange(queue_key, 0, -1)

        messages = []
        for msg_id in message_ids:
            msg_key = f"private_message:{msg_id}"
            msg_data = storage.redis.get(msg_key)
            if msg_data:
                message = json.loads(msg_data)
                messages.append(message)

        return {
            "success": True,
            "message_count": len(messages),
            "messages": messages,
            "urgent_only": urgent_only
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def respond_to_broadcast(broadcast_id: str, response: str, agent_id: str) -> Dict[str, Any]:
    """Respond to a broadcast question."""
    try:
        # Get broadcast
        broadcast_key = f"broadcast:{broadcast_id}"
        broadcast_data = storage.redis.get(broadcast_key)

        if not broadcast_data:
            raise Exception("Broadcast not found")

        broadcast = json.loads(broadcast_data)

        if broadcast.get("status") != "active":
            raise Exception("Broadcast is no longer active")

        # Add response
        agent_response = {
            "agent_id": agent_id,
            "response": response,
            "timestamp": datetime.now().isoformat()
        }

        broadcast["responses"].append(agent_response)

        # Update broadcast
        if not storage.redis.set(broadcast_key, json.dumps(broadcast)):
            raise Exception("Failed to update broadcast")

        return {
            "success": True,
            "message": "Response added to broadcast",
            "total_responses": len(broadcast["responses"])
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def find_agents_by_capability(capabilities: List[str], exclude_agent_id: str = "") -> Dict[str, Any]:
    """Find other programming agents in the chat room with specific skills.

    This is like searching for people in a programming chat room who have the skills
    you need help with. Perfect for:

    - Finding a Python expert when you need help with Django
    - Looking for a frontend developer to review your React code
    - Finding database specialists for PostgreSQL optimization questions
    - Connecting with DevOps experts for Docker or AWS issues

    Example: find_agents_by_capability(["python", "database_design", "postgresql"])

    Returns agents sorted by how many of your requested skills they have.
    """
    try:
        if not capabilities:
            raise Exception("At least one capability is required")

        matching_agents = []

        # Search through all agents
        for agent_key in storage.redis.scan_iter(match="agent:*"):
            agent_id = agent_key.split(":")[-1]  # Extract agent ID from key
            agent = storage.get_agent(agent_id)
            if agent:

                # Skip excluded agent
                if agent_id == exclude_agent_id:
                    continue

                agent_capabilities = agent.capabilities

                # Check if agent has any of the required capabilities
                matches = set(capabilities) & set(agent_capabilities)
                if matches:
                    matching_agents.append({
                        "agent_id": agent_id,
                        "name": agent.name,
                        "capabilities": agent_capabilities,
                        "matching_capabilities": list(matches),
                        "status": agent.status.value if agent.status else "unknown",
                        "last_seen": agent.last_seen.isoformat() if agent.last_seen else None
                    })

        # Sort by number of matching capabilities
        matching_agents.sort(key=lambda x: len(x["matching_capabilities"]), reverse=True)

        return {
            "success": True,
            "found_agents": len(matching_agents),
            "agents": matching_agents,
            "searched_capabilities": capabilities
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

# Task Dependency & Collaboration Tools
@mcp.tool()
def create_dependent_task(
    title: str,
    description: str,
    parent_task_id: str,
    agent_id: str,
    context: str = "",
    priority: str = "medium"
) -> Dict[str, Any]:
    """Create a task that depends on completion of another task."""
    try:
        # Check if parent task exists
        parent_task = task_system.get_task(parent_task_id)
        if not parent_task:
            raise Exception("Parent task not found")

        # Validate task data
        task_data = {
            "title": title,
            "description": description,
            "context": context,
            "priority": priority
        }
        task_system.validate_task_data(task_data)

        # Create the task
        task_id = task_system.create_task(task_data, agent_id)

        # Set up dependency
        dependency_key = f"task_dependencies:{task_id}"
        storage.redis.sadd(dependency_key, parent_task_id)

        # Add to blocked tasks (cannot be claimed until parent completes)
        storage.redis.sadd("blocked_tasks", task_id)

        return {
            "success": True,
            "task_id": task_id,
            "parent_task_id": parent_task_id,
            "message": f"Dependent task created - will be available when {parent_task_id} completes"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def handoff_task(task_id: str, target_agent_id: str, current_agent_id: str, handoff_notes: str) -> Dict[str, Any]:
    """Hand off a task to another agent with current progress."""
    try:
        # Check if task exists and agent has permission
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if not task_system.validate_access(current_agent_id, task):
            raise Exception("No permission to hand off this task")

        # Check if target agent exists
        if not task_system.agent_exists(target_agent_id):
            raise Exception("Target agent not found")

        # Create handoff record
        import uuid
        handoff_id = str(uuid.uuid4())[:8]

        handoff_record = {
            "handoff_id": handoff_id,
            "task_id": task_id,
            "from_agent": current_agent_id,
            "to_agent": target_agent_id,
            "handoff_notes": handoff_notes,
            "timestamp": datetime.now().isoformat(),
            "status": "pending"
        }

        # Store handoff record
        handoff_key = f"handoff:{handoff_id}"
        if not storage.redis.set(handoff_key, json.dumps(handoff_record)):
            raise Exception("Failed to store handoff record")

        # Update task ownership
        # Release current lock and set new claimed_by
        task_system.release_lock(task_id, current_agent_id)

        # Note: In a real implementation, we'd want target agent to accept the handoff
        # For now, we'll auto-assign it
        if task_system.acquire_lock(task_id, target_agent_id):
            handoff_record["status"] = "completed"
            storage.redis.set(handoff_key, json.dumps(handoff_record))

        return {
            "success": True,
            "handoff_id": handoff_id,
            "message": f"Task handed off to {target_agent_id}",
            "handoff_notes": handoff_notes
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def create_shared_workspace(workspace_name: str, creator_agent_id: str, description: str = "") -> Dict[str, Any]:
    """Create a shared workspace for multi-agent collaboration."""
    try:
        import uuid
        workspace_id = str(uuid.uuid4())[:8]

        workspace = {
            "workspace_id": workspace_id,
            "name": workspace_name,
            "description": description,
            "creator": creator_agent_id,
            "members": [creator_agent_id],
            "shared_context": "",
            "messages": [],
            "created_at": datetime.now().isoformat(),
            "status": "active"
        }

        # Store workspace
        workspace_key = f"workspace:{workspace_id}"
        if not storage.redis.set(workspace_key, json.dumps(workspace)):
            raise Exception("Failed to create shared workspace")

        # Add to active workspaces
        storage.redis.sadd("active_workspaces", workspace_id)

        return {
            "success": True,
            "workspace_id": workspace_id,
            "name": workspace_name,
            "message": "Shared workspace created"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def join_workspace(workspace_id: str, agent_id: str) -> Dict[str, Any]:
    """Join a shared workspace."""
    try:
        # Get workspace
        workspace_key = f"workspace:{workspace_id}"
        workspace_data = storage.redis.get(workspace_key)

        if not workspace_data:
            raise Exception("Workspace not found")

        workspace = json.loads(workspace_data)

        if agent_id in workspace["members"]:
            return {"success": True, "message": "Already a member of this workspace"}

        # Add agent to members
        workspace["members"].append(agent_id)

        # Update workspace
        if not storage.redis.set(workspace_key, json.dumps(workspace)):
            raise Exception("Failed to join workspace")

        return {
            "success": True,
            "workspace_id": workspace_id,
            "message": f"Joined workspace '{workspace['name']}'",
            "member_count": len(workspace["members"])
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def add_to_workspace(workspace_id: str, content: str, agent_id: str, content_type: str = "message") -> Dict[str, Any]:
    """Add content to a shared workspace."""
    try:
        # Get workspace
        workspace_key = f"workspace:{workspace_id}"
        workspace_data = storage.redis.get(workspace_key)

        if not workspace_data:
            raise Exception("Workspace not found")

        workspace = json.loads(workspace_data)

        # Check if agent is a member
        if agent_id not in workspace["members"]:
            raise Exception("Not a member of this workspace")

        # Add content
        workspace_entry = {
            "agent_id": agent_id,
            "content": content,
            "content_type": content_type,
            "timestamp": datetime.now().isoformat()
        }

        if content_type == "shared_context":
            workspace["shared_context"] = content
        else:
            workspace["messages"].append(workspace_entry)

        # Update workspace
        if not storage.redis.set(workspace_key, json.dumps(workspace)):
            raise Exception("Failed to update workspace")

        return {
            "success": True,
            "message": f"Added {content_type} to workspace",
            "workspace_id": workspace_id
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_workspace_content(workspace_id: str, agent_id: str) -> Dict[str, Any]:
    """Get content from a shared workspace."""
    try:
        # Get workspace
        workspace_key = f"workspace:{workspace_id}"
        workspace_data = storage.redis.get(workspace_key)

        if not workspace_data:
            raise Exception("Workspace not found")

        workspace = json.loads(workspace_data)

        # Check if agent is a member
        if agent_id not in workspace["members"]:
            raise Exception("Not a member of this workspace")

        return {
            "success": True,
            "workspace": {
                "workspace_id": workspace_id,
                "name": workspace["name"],
                "description": workspace["description"],
                "members": workspace["members"],
                "shared_context": workspace["shared_context"],
                "messages": workspace["messages"][-10:],  # Last 10 messages
                "total_messages": len(workspace["messages"])
            }
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

# Communication Analytics & Monitoring Tools
@mcp.tool()
def get_all_communications(session_id: str = "", limit: int = 100) -> Dict[str, Any]:
    """Get comprehensive log of all agent communications."""
    try:
        communications = []

        # Get private messages
        for msg_key in storage.redis.scan_iter(match="private_message:*"):
            msg_data = storage.redis.get(msg_key)
            if msg_data:
                message = json.loads(msg_data)
                message["type"] = "private_message"
                communications.append(message)

        # Get broadcasts
        for broadcast_key in storage.redis.scan_iter(match="broadcast:*"):
            broadcast_data = storage.redis.get(broadcast_key)
            if broadcast_data:
                broadcast = json.loads(broadcast_data)
                broadcast["type"] = "broadcast"
                communications.append(broadcast)

        # Get clarifications
        for clarif_key in storage.redis.scan_iter(match="clarification:*"):
            clarif_data = storage.redis.get(clarif_key)
            if clarif_data:
                clarification = json.loads(clarif_data)
                clarification["type"] = "clarification"
                communications.append(clarification)

        # Get required answers
        for req_key in storage.redis.scan_iter(match="required_answer:*"):
            req_data = storage.redis.get(req_key)
            if req_data:
                required_answer = json.loads(req_data)
                required_answer["type"] = "required_answer"
                communications.append(required_answer)

        # Get workspace communications
        for ws_key in storage.redis.scan_iter(match="workspace:*"):
            ws_data = storage.redis.get(ws_key)
            if ws_data:
                workspace = json.loads(ws_data)
                for message in workspace.get("messages", []):
                    message["type"] = "workspace_message"
                    message["workspace_id"] = workspace["workspace_id"]
                    message["workspace_name"] = workspace["name"]
                    communications.append(message)

        # Sort by timestamp
        communications.sort(key=lambda x: x.get("created_at", x.get("timestamp", "")))

        # Apply limit
        if limit > 0:
            communications = communications[-limit:]

        return {
            "success": True,
            "total_communications": len(communications),
            "communications": communications,
            "session_id": session_id
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def analyze_collaboration_patterns(project_name: str = "") -> Dict[str, Any]:
    """Analyze collaboration patterns and communication effectiveness."""
    try:
        # Get all communications
        comm_result = get_all_communications(limit=0)
        if not comm_result["success"]:
            raise Exception("Failed to get communications")

        communications = comm_result["communications"]

        # Analyze patterns
        analysis = {
            "total_communications": len(communications),
            "communication_types": {},
            "agent_activity": {},
            "collaboration_quality": {},
            "timeline": [],
            "project_name": project_name
        }

        # Count communication types
        for comm in communications:
            comm_type = comm.get("type", "unknown")
            analysis["communication_types"][comm_type] = analysis["communication_types"].get(comm_type, 0) + 1

            # Track agent activity
            agent_id = comm.get("sender", comm.get("agent_id", comm.get("asking_agent", comm.get("requesting_agent", "unknown"))))
            if agent_id != "unknown":
                if agent_id not in analysis["agent_activity"]:
                    analysis["agent_activity"][agent_id] = {
                        "total_messages": 0,
                        "message_types": {},
                        "collaborations": set()
                    }
                analysis["agent_activity"][agent_id]["total_messages"] += 1
                analysis["agent_activity"][agent_id]["message_types"][comm_type] = analysis["agent_activity"][agent_id]["message_types"].get(comm_type, 0) + 1

                # Track collaborations
                recipient = comm.get("recipient", comm.get("to_agent"))
                if recipient:
                    analysis["agent_activity"][agent_id]["collaborations"].add(recipient)

        # Convert sets to lists for JSON serialization
        for agent_id, activity in analysis["agent_activity"].items():
            activity["collaborations"] = list(activity["collaborations"])
            activity["collaboration_count"] = len(activity["collaborations"])

        # Calculate collaboration quality metrics
        total_questions = analysis["communication_types"].get("broadcast", 0) + analysis["communication_types"].get("required_answer", 0)
        total_answers = sum(len(comm.get("responses", [])) for comm in communications if comm.get("type") == "broadcast")

        analysis["collaboration_quality"] = {
            "questions_asked": total_questions,
            "answers_provided": total_answers,
            "response_rate": (total_answers / max(total_questions, 1)) * 100,
            "workspace_usage": analysis["communication_types"].get("workspace_message", 0),
            "direct_messages": analysis["communication_types"].get("private_message", 0)
        }

        # Create timeline
        for comm in communications[-20:]:  # Last 20 communications
            timeline_entry = {
                "timestamp": comm.get("created_at", comm.get("timestamp", "")),
                "type": comm.get("type"),
                "summary": f"{comm.get('type', 'communication')} from {comm.get('sender', comm.get('agent_id', 'unknown'))}"
            }
            analysis["timeline"].append(timeline_entry)

        return {
            "success": True,
            "analysis": analysis,
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def export_communication_log(format: str = "json", include_content: bool = True) -> Dict[str, Any]:
    """Export all communications in specified format for analysis."""
    try:
        # Get all communications
        comm_result = get_all_communications(limit=0)
        if not comm_result["success"]:
            raise Exception("Failed to get communications")

        communications = comm_result["communications"]

        # Prepare export data
        export_data = {
            "export_metadata": {
                "generated_at": datetime.now().isoformat(),
                "total_records": len(communications),
                "format": format,
                "includes_content": include_content
            },
            "communications": []
        }

        for comm in communications:
            export_comm = {
                "id": comm.get("message_id", comm.get("broadcast_id", comm.get("thread_id", "unknown"))),
                "type": comm.get("type"),
                "timestamp": comm.get("created_at", comm.get("timestamp", "")),
                "participants": []
            }

            # Add participants based on communication type
            if comm.get("type") == "private_message":
                export_comm["participants"] = [comm.get("sender"), comm.get("recipient")]
                if include_content:
                    export_comm["content"] = comm.get("message", "")
            elif comm.get("type") == "broadcast":
                export_comm["participants"] = [comm.get("asking_agent")] + [r.get("agent_id") for r in comm.get("responses", [])]
                if include_content:
                    export_comm["content"] = {
                        "question": comm.get("question", ""),
                        "responses": comm.get("responses", [])
                    }
            elif comm.get("type") == "workspace_message":
                export_comm["participants"] = [comm.get("agent_id")]
                export_comm["workspace"] = {
                    "id": comm.get("workspace_id"),
                    "name": comm.get("workspace_name")
                }
                if include_content:
                    export_comm["content"] = comm.get("content", "")

            export_data["communications"].append(export_comm)

        # Store export for retrieval
        export_id = str(uuid.uuid4())[:8]
        export_key = f"export:{export_id}"

        if format == "json":
            export_content = json.dumps(export_data, indent=2)
        elif format == "csv":
            # Simple CSV format
            csv_lines = ["timestamp,type,participants,content_preview"]
            for comm in export_data["communications"]:
                content_preview = str(comm.get("content", ""))[:100].replace(",", ";").replace("\n", " ")
                participants = ";".join(comm["participants"])
                csv_lines.append(f"{comm['timestamp']},{comm['type']},{participants},{content_preview}")
            export_content = "\n".join(csv_lines)
        else:
            export_content = json.dumps(export_data, indent=2)

        storage.redis.setex(export_key, 3600, export_content)  # Store for 1 hour

        return {
            "success": True,
            "export_id": export_id,
            "format": format,
            "total_records": len(communications),
            "message": f"Export created with ID: {export_id}. Use get_export_content() to retrieve."
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_export_content(export_id: str) -> Dict[str, Any]:
    """Retrieve exported communication content."""
    try:
        export_key = f"export:{export_id}"
        export_content = storage.redis.get(export_key)

        if not export_content:
            raise Exception("Export not found or expired")

        return {
            "success": True,
            "export_id": export_id,
            "content": export_content
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def create_project_template(project_name: str, project_type: str = "web_app") -> Dict[str, Any]:
    """Create a structured project template for multi-agent collaboration."""
    try:
        templates = {
            "web_app": {
                "description": "Full-stack web application with frontend, backend, and database",
                "tasks": [
                    {
                        "title": "Project Planning & Architecture",
                        "description": "Define the overall architecture, tech stack, and project structure. Create user stories and technical requirements.",
                        "suggested_agent": "project_coordinator",
                        "dependencies": [],
                        "estimated_complexity": 6.0
                    },
                    {
                        "title": "Database Schema Design",
                        "description": "Design the database schema, relationships, and data models based on the requirements.",
                        "suggested_agent": "database_specialist",
                        "dependencies": ["Project Planning & Architecture"],
                        "estimated_complexity": 7.0
                    },
                    {
                        "title": "Backend API Development",
                        "description": "Implement REST API endpoints, authentication, and business logic.",
                        "suggested_agent": "backend_developer",
                        "dependencies": ["Database Schema Design"],
                        "estimated_complexity": 8.0
                    },
                    {
                        "title": "Frontend UI Implementation",
                        "description": "Create responsive user interface components and integrate with backend API.",
                        "suggested_agent": "frontend_developer",
                        "dependencies": ["Backend API Development"],
                        "estimated_complexity": 7.5
                    },
                    {
                        "title": "Testing & Quality Assurance",
                        "description": "Write unit tests, integration tests, and perform quality assurance testing.",
                        "suggested_agent": "qa_specialist",
                        "dependencies": ["Frontend UI Implementation"],
                        "estimated_complexity": 6.5
                    },
                    {
                        "title": "Documentation & Deployment",
                        "description": "Create user documentation, API docs, and deploy to production environment.",
                        "suggested_agent": "devops_specialist",
                        "dependencies": ["Testing & Quality Assurance"],
                        "estimated_complexity": 5.0
                    }
                ]
            },
            "cli_tool": {
                "description": "Command-line tool with multiple features and subcommands",
                "tasks": [
                    {
                        "title": "CLI Design & Architecture",
                        "description": "Define command structure, argument parsing, and overall tool architecture.",
                        "suggested_agent": "architect",
                        "dependencies": [],
                        "estimated_complexity": 5.0
                    },
                    {
                        "title": "Core Functionality Implementation",
                        "description": "Implement main business logic and core features of the CLI tool.",
                        "suggested_agent": "developer",
                        "dependencies": ["CLI Design & Architecture"],
                        "estimated_complexity": 7.0
                    },
                    {
                        "title": "Command Interface & Help System",
                        "description": "Create user-friendly command interface with comprehensive help system.",
                        "suggested_agent": "ux_developer",
                        "dependencies": ["Core Functionality Implementation"],
                        "estimated_complexity": 6.0
                    },
                    {
                        "title": "Testing & Error Handling",
                        "description": "Implement comprehensive testing and robust error handling mechanisms.",
                        "suggested_agent": "qa_developer",
                        "dependencies": ["Command Interface & Help System"],
                        "estimated_complexity": 6.5
                    }
                ]
            }
        }

        template = templates.get(project_type, templates["web_app"])

        # Create project workspace
        workspace_result = create_shared_workspace(
            workspace_name=f"{project_name} Collaboration",
            creator_agent_id="system",
            description=f"Shared workspace for {project_name} - {template['description']}"
        )

        workspace_id = workspace_result.get("workspace_id", "")

        # Store project template
        project_template = {
            "project_name": project_name,
            "project_type": project_type,
            "description": template["description"],
            "workspace_id": workspace_id,
            "tasks": template["tasks"],
            "created_at": datetime.now().isoformat(),
            "status": "planning"
        }

        project_key = f"project_template:{project_name.lower().replace(' ', '_')}"
        storage.redis.set(project_key, json.dumps(project_template))

        return {
            "success": True,
            "project_name": project_name,
            "workspace_id": workspace_id,
            "template": project_template,
            "message": f"Project template created with {len(template['tasks'])} tasks"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_project_status(project_name: str) -> Dict[str, Any]:
    """Get current status and progress of a multi-agent project."""
    try:
        project_key = f"project_template:{project_name.lower().replace(' ', '_')}"
        project_data = storage.redis.get(project_key)

        if not project_data:
            raise Exception("Project not found")

        project = json.loads(project_data)

        # Get related tasks and communications
        workspace_id = project.get("workspace_id", "")

        # Get workspace activity
        workspace_content = get_workspace_content(workspace_id, "system") if workspace_id else {"success": False}

        # Get collaboration analysis
        analysis_result = analyze_collaboration_patterns(project_name)

        return {
            "success": True,
            "project": project,
            "workspace_activity": workspace_content.get("workspace", {}) if workspace_content.get("success") else {},
            "collaboration_analysis": analysis_result.get("analysis", {}) if analysis_result.get("success") else {},
            "status": "active" if analysis_result.get("success") else "inactive"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

# Context & Complexity Management Tools
@mcp.tool()
def calculate_task_complexity(task_data: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate complexity scores for a task."""
    try:
        title = task_data.get("title", "")
        description = task_data.get("description", "")
        context = task_data.get("context", "")

        # Simple complexity calculation based on content analysis
        # Cognitive complexity (thinking/reasoning required)
        cognitive_indicators = ["analyze", "design", "architect", "strategy", "complex", "algorithm", "solve"]
        cognitive_score = min(10.0, sum(2.0 for word in cognitive_indicators if word.lower() in (title + " " + description).lower()))

        # Technical complexity (technical skills required)
        technical_indicators = ["code", "implement", "debug", "deploy", "database", "api", "system", "performance"]
        technical_score = min(10.0, sum(1.5 for word in technical_indicators if word.lower() in (title + " " + description).lower()))

        # Context complexity (amount of information to process)
        total_text = title + " " + description + " " + context
        word_count = len(total_text.split())
        context_score = min(10.0, word_count / 100)  # 1000 words = 10 complexity

        # Time complexity (estimated effort)
        time_indicators = {
            "quick": 1.0, "simple": 1.5, "basic": 2.0,
            "medium": 5.0, "complex": 7.0, "advanced": 8.0,
            "comprehensive": 9.0, "complete": 9.5
        }
        time_score = 5.0  # default
        for indicator, score in time_indicators.items():
            if indicator in (title + " " + description).lower():
                time_score = score
                break

        # Overall complexity (weighted average)
        overall_score = (cognitive_score * 0.3 + technical_score * 0.3 +
                        context_score * 0.2 + time_score * 0.2)

        complexity = ComplexityScores(
            cognitive=cognitive_score,
            technical=technical_score,
            context=context_score,
            time=time_score,
            overall=overall_score
        )

        return {
            "success": True,
            "complexity": complexity.model_dump(),
            "analysis": {
                "cognitive_indicators_found": [word for word in cognitive_indicators if word.lower() in (title + " " + description).lower()],
                "technical_indicators_found": [word for word in technical_indicators if word.lower() in (title + " " + description).lower()],
                "word_count": word_count
            }
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def validate_context_limits(task_id: str, agent_id: str) -> Dict[str, Any]:
    """Check if task context fits within agent's limits."""
    try:
        # Get task
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Get agent
        agent = storage.get_agent(agent_id)
        if not agent:
            raise Exception("Agent not found")

        # Calculate total context size
        total_context = task.title + " " + task.description + " " + task.context

        # Get token count
        token_count_result = calculate_tokens(total_context)
        if not token_count_result["success"]:
            raise Exception("Failed to calculate tokens")

        token_count = token_count_result["token_count"]

        # Get agent's context limits
        context_limits = agent.context_limits or {"max_tokens": 4096, "buffer": 512}
        max_tokens = context_limits.get("max_tokens", 4096)
        buffer = context_limits.get("buffer", 512)

        available_tokens = max_tokens - buffer
        fits = token_count <= available_tokens

        return {
            "success": True,
            "fits": fits,
            "analysis": {
                "token_count": token_count,
                "max_tokens": max_tokens,
                "buffer": buffer,
                "available_tokens": available_tokens,
                "usage_percentage": (token_count / available_tokens) * 100 if available_tokens > 0 else 100
            }
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def optimize_context(task_data: Dict[str, Any], agent_limits: Dict[str, Any]) -> Dict[str, Any]:
    """Suggest context optimizations for better fit."""
    try:
        title = task_data.get("title", "")
        description = task_data.get("description", "")
        context = task_data.get("context", "")

        max_tokens = agent_limits.get("max_tokens", 4096)
        buffer = agent_limits.get("buffer", 512)
        target_tokens = max_tokens - buffer

        # Calculate current token usage
        total_text = title + " " + description + " " + context
        current_tokens_result = calculate_tokens(total_text)
        if not current_tokens_result["success"]:
            raise Exception("Failed to calculate current tokens")

        current_tokens = current_tokens_result["token_count"]

        suggestions = []

        if current_tokens > target_tokens:
            # Suggest optimizations
            excess_tokens = current_tokens - target_tokens

            # Context trimming suggestions
            context_tokens = calculate_tokens(context)["token_count"] if context else 0
            if context_tokens > excess_tokens:
                suggestions.append({
                    "type": "trim_context",
                    "description": f"Reduce context by ~{excess_tokens} tokens",
                    "current_context_tokens": context_tokens,
                    "suggested_max_tokens": context_tokens - excess_tokens
                })

            # Chunking suggestion
            if excess_tokens > target_tokens * 0.5:
                suggestions.append({
                    "type": "chunk_task",
                    "description": "Split task into smaller chunks",
                    "suggested_chunks": max(2, int(current_tokens / target_tokens) + 1)
                })

            # Summary suggestion
            if len(description) > 500:
                suggestions.append({
                    "type": "summarize_description",
                    "description": "Summarize the task description",
                    "current_length": len(description)
                })

        return {
            "success": True,
            "needs_optimization": current_tokens > target_tokens,
            "current_tokens": current_tokens,
            "target_tokens": target_tokens,
            "excess_tokens": max(0, current_tokens - target_tokens),
            "suggestions": suggestions
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def calculate_tokens(content: str) -> Dict[str, Any]:
    """Count tokens in content using tiktoken (Claude-compatible encoding)."""
    try:
        # Use cl100k_base encoding (similar to GPT-4 and compatible with Claude)
        encoding = tiktoken.get_encoding("cl100k_base")
        tokens = encoding.encode(content)
        token_count = len(tokens)

        return {
            "success": True,
            "token_count": token_count,
            "character_count": len(content),
            "word_count": len(content.split()),
            "encoding_used": encoding.name
        }
    except Exception as e:
        # Fallback to simple estimation
        word_count = len(content.split())
        estimated_tokens = int(word_count * 1.3)  # Rough estimate: 1.3 tokens per word

        return {
            "success": True,
            "token_count": estimated_tokens,
            "character_count": len(content),
            "word_count": word_count,
            "encoding_used": "estimated",
            "note": "Used fallback estimation method"
        }

# Monitoring & Status Tools
@mcp.tool()
def get_task_status(task_id: str) -> Dict[str, Any]:
    """Get detailed task status and progress."""
    try:
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Get additional status information
        lock_owner = storage.check_lock_owner(task_id) if task.status.value in ["claimed", "in_progress"] else None

        task_info = {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status.value,
            "priority": task.priority.value,
            "created_by": task.created_by,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "claimed_by": task.claimed_by,
            "claimed_at": task.claimed_at.isoformat() if task.claimed_at else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "lock_owner": lock_owner,
            "has_result": task.result is not None,
            "complexity": task.complexity.model_dump() if task.complexity else None,
            "token_count": task.token_count
        }

        return {
            "success": True,
            "task": task_info
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_task_results(task_id: str, agent_id: str = "system") -> Dict[str, Any]:
    """Retrieve task completion results."""
    try:
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Check if agent has permission to view results
        if not task_system.validate_access(agent_id, task) and agent_id != "system":
            raise Exception("No permission to view task results")

        if task.status.value != "completed":
            return {
                "success": False,
                "error": f"Task is not completed (status: {task.status.value})"
            }

        results = task_system.get_task_results(task_id)
        if results is None:
            raise Exception("No results found for completed task")

        return {
            "success": True,
            "task_id": task_id,
            "results": results,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_queue_metrics() -> Dict[str, Any]:
    """Get system health and queue metrics."""
    try:
        # Get tasks by status
        from src.models import TaskStatus
        pending_tasks = storage.query_tasks_by_status(TaskStatus.PENDING)
        claimed_tasks = storage.query_tasks_by_status(TaskStatus.CLAIMED)
        completed_tasks = storage.query_tasks_by_status(TaskStatus.COMPLETED)
        failed_tasks = storage.query_tasks_by_status(TaskStatus.FAILED)
        clarification_tasks = storage.query_tasks_by_status(TaskStatus.PENDING_CLARIFICATION)

        # Calculate basic metrics
        total_tasks = len(pending_tasks) + len(claimed_tasks) + len(completed_tasks) + len(failed_tasks) + len(clarification_tasks)
        completion_rate = (len(completed_tasks) / total_tasks * 100) if total_tasks > 0 else 0
        failure_rate = (len(failed_tasks) / total_tasks * 100) if total_tasks > 0 else 0

        # Check Redis health
        redis_healthy = storage.ping()

        metrics = {
            "system_health": {
                "redis": redis_healthy,
                "overall": redis_healthy  # Basic health check
            },
            "queue_stats": {
                "pending": len(pending_tasks),
                "claimed": len(claimed_tasks),
                "completed": len(completed_tasks),
                "failed": len(failed_tasks),
                "pending_clarification": len(clarification_tasks),
                "total": total_tasks
            },
            "performance": {
                "completion_rate_percent": round(completion_rate, 2),
                "failure_rate_percent": round(failure_rate, 2),
                "success_rate_percent": round(completion_rate / (completion_rate + failure_rate) * 100, 2) if (completion_rate + failure_rate) > 0 else 0
            }
        }

        return {
            "success": True,
            "metrics": metrics,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_agent_workload(agent_id: str) -> Dict[str, Any]:
    """Get agent workload and task information."""
    try:
        agent = storage.get_agent(agent_id)
        if not agent:
            raise Exception("Agent not found")

        # Get agent's current tasks (simplified - in real implementation would query by agent)
        current_tasks = agent.current_tasks or []

        # Calculate workload metrics
        workload_percentage = (len(current_tasks) / agent.max_concurrent_tasks * 100) if agent.max_concurrent_tasks > 0 else 0

        workload_info = {
            "agent_id": agent_id,
            "agent_name": agent.name,
            "status": agent.status.value if agent.status else "unknown",
            "capabilities": agent.capabilities,
            "current_task_count": len(current_tasks),
            "max_concurrent_tasks": agent.max_concurrent_tasks,
            "workload_percentage": round(workload_percentage, 2),
            "is_available": workload_percentage < 100,
            "last_seen": agent.last_seen.isoformat() if agent.last_seen else None,
            "current_tasks": current_tasks
        }

        return {
            "success": True,
            "workload": workload_info
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_system_performance() -> Dict[str, Any]:
    """Get overall system performance metrics."""
    try:
        # Get basic queue metrics
        queue_result = get_queue_metrics()
        if not queue_result["success"]:
            raise Exception("Failed to get queue metrics")

        queue_metrics = queue_result["metrics"]


        # Calculate system-wide metrics
        system_performance = {
            "uptime_status": "operational",  # Simplified
            "queue_health": queue_metrics["system_health"],
            "task_throughput": queue_metrics["queue_stats"],
            "success_metrics": queue_metrics["performance"],
            "recommendations": []
        }

        # Add recommendations based on metrics
        if queue_metrics["performance"]["failure_rate_percent"] > 10:
            system_performance["recommendations"].append("High failure rate detected - review task complexity and agent capabilities")

        if queue_metrics["queue_stats"]["pending"] > 50:
            system_performance["recommendations"].append("Large pending queue - consider adding more agents")


        return {
            "success": True,
            "performance": system_performance,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_real_time_dashboard() -> Dict[str, Any]:
    """Get real-time monitoring dashboard with live system metrics."""
    try:
        current_time = datetime.now()

        # Get all core metrics
        queue_metrics = get_queue_metrics()
        system_performance = get_system_performance()

        # Get all active agents
        active_agents = []
        agent_keys = storage.redis.keys("agent:*")
        for agent_key in agent_keys:
            agent_data = storage.redis.get(agent_key)
            if agent_data:
                agent = json.loads(agent_data)
                if agent.get("status") == "active":
                    workload = get_agent_workload(agent["id"])
                    if workload["success"]:
                        active_agents.append(workload["workload"])

        # Get recent communications (last 24 hours)
        recent_comms = get_all_communications(limit=50)
        communication_summary = {}
        if recent_comms["success"]:
            comms = recent_comms["communications"]
            communication_summary = {
                "total_messages": len(comms),
                "broadcasts": len([c for c in comms if c["type"] == "broadcast"]),
                "private_messages": len([c for c in comms if c["type"] == "private"]),
                "clarifications": len([c for c in comms if c["type"] == "clarification"]),
                "most_recent": comms[0] if comms else None
            }

        # Get active workspaces
        active_workspaces = []
        workspace_keys = storage.redis.smembers("active_workspaces")
        for workspace_id in workspace_keys:
            workspace_data = storage.redis.get(f"workspace:{workspace_id}")
            if workspace_data:
                workspace = json.loads(workspace_data)
                active_workspaces.append({
                    "id": workspace_id,
                    "name": workspace["name"],
                    "members": len(workspace["members"]),
                    "content_items": len(workspace.get("content", []))
                })

        # Calculate system health score
        health_score = 100
        if not queue_metrics["success"]:
            health_score -= 30
        elif queue_metrics["metrics"]["queue_stats"]["failed"] > 5:
            health_score -= 20

        if len(active_agents) == 0:
            health_score -= 40
        elif any(agent["workload_percentage"] > 90 for agent in active_agents):
            health_score -= 15

        # Create dashboard
        dashboard = {
            "timestamp": current_time.isoformat(),
            "system_health": {
                "score": max(0, health_score),
                "status": "healthy" if health_score >= 80 else "warning" if health_score >= 60 else "critical",
                "uptime": "operational"  # Simplified
            },
            "queue_status": queue_metrics["metrics"]["queue_stats"] if queue_metrics["success"] else {},
            "performance_metrics": queue_metrics["metrics"]["performance"] if queue_metrics["success"] else {},
            "agent_overview": {
                "total_active": len(active_agents),
                "average_workload": round(sum(a["workload_percentage"] for a in active_agents) / len(active_agents), 2) if active_agents else 0,
                "available_agents": len([a for a in active_agents if a["is_available"]]),
                "agents": active_agents[:10]  # Limit to top 10 for dashboard
            },
            "communication_activity": communication_summary,
            "collaboration_spaces": {
                "active_workspaces": len(active_workspaces),
                "workspaces": active_workspaces[:5]  # Limit to top 5
            },
            "recent_activity": {
                "last_task_update": current_time.isoformat(),  # Simplified
                "active_sessions": len(active_agents)
            },
            "alerts": []
        }

        # Add alerts based on system state
        if health_score < 60:
            dashboard["alerts"].append({
                "level": "critical",
                "message": "System health is below acceptable levels",
                "timestamp": current_time.isoformat()
            })

        if len(active_agents) == 0:
            dashboard["alerts"].append({
                "level": "warning",
                "message": "No active agents detected",
                "timestamp": current_time.isoformat()
            })

        if queue_metrics["success"] and queue_metrics["metrics"]["queue_stats"]["pending"] > 20:
            dashboard["alerts"].append({
                "level": "info",
                "message": f"High pending task count: {queue_metrics['metrics']['queue_stats']['pending']}",
                "timestamp": current_time.isoformat()
            })

        return {
            "success": True,
            "dashboard": dashboard,
            "refresh_interval_seconds": 30
        }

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
    port = int(os.getenv("MCP_SERVER_PORT", "8001"))

    print(f"🌐 Server starting at http://{host}:{port}")
    print("📋 Available tools: health_check, register_agent, heartbeat, post_task, list_available_tasks")
    print("📋 Task operations: claim_task, complete_task, abandon_task, fail_task")
    print("📋 Agent management: get_agent_status, update_agent_config")
    print("📋 Clarification: request_clarification, provide_clarification, get_clarification_thread")
    print("📋 Claude coordination: require_answer, broadcast_question, private_message, get_messages, respond_to_broadcast, find_agents_by_capability")
    print("📋 Task dependencies: create_dependent_task, handoff_task")
    print("📋 Shared workspaces: create_shared_workspace, join_workspace, add_to_workspace, get_workspace_content")
    print("📋 Context & complexity: calculate_task_complexity, validate_context_limits, optimize_context, calculate_tokens")
    print("📋 Analytics: get_all_communications, analyze_collaboration_patterns, export_communication_log, create_project_template, get_project_status")
    print("📋 Monitoring: get_task_status, get_task_results, get_queue_metrics, get_agent_workload, get_system_performance, get_real_time_dashboard")

    # Run the server using FastMCP's run method
    try:
        # Try uvicorn with http_app first
        uvicorn.run(mcp.http_app, host=host, port=port)
    except Exception as e:
        print(f"Uvicorn failed: {e}")
        print("Trying FastMCP run method...")
        # Fallback to FastMCP's run method
        mcp.run()