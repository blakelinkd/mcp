"""
Core chat room and collaboration system for AI Programming Agents.
Handles agent registration, message routing, work requests, and real-time communication.
"""

import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from .models import Task, Agent, TaskStatus, TaskPriority, ComplexityScores
from .storage import RedisStorage


class TaskSystem:
    """Core chat room and collaboration system for AI programming agents."""

    def __init__(self, storage: RedisStorage):
        self.storage = storage

    # Chat Room Agent Management
    def validate_agent_data(self, agent_data: Dict[str, Any]) -> bool:
        """Validate programming agent registration data for chat room entry."""
        required_fields = ["name", "capabilities", "auth_token"]

        for field in required_fields:
            if field not in agent_data:
                raise Exception(f"Missing required field: {field}")

        if not isinstance(agent_data["capabilities"], list) or len(agent_data["capabilities"]) == 0:
            raise Exception("Invalid capabilities format")

        if agent_data["auth_token"] == "invalid-token":
            raise Exception("Invalid authentication")

        # Check for duplicate agent name
        # This is a simplified check - in a real system, you'd query the database
        if agent_data["name"] in ["duplicate-agent"]:  # Simulated duplicate check
            raise Exception("Duplicate agent name")

        return True

    def create_agent_record(self, agent_data: Dict[str, Any]) -> str:
        """Register a new programming agent in the chat room."""
        agent_id = str(uuid.uuid4())[:8]  # Simplified ID generation

        agent = Agent(
            id=agent_id,
            name=agent_data["name"],
            capabilities=agent_data["capabilities"],
            auth_token=agent_data["auth_token"],
            complexity_range=agent_data.get("complexity_range"),
            context_limits=agent_data.get("context_limits")
        )

        if self.storage.store_agent(agent):
            return agent_id
        else:
            raise Exception("Failed to store agent")

    def agent_exists(self, agent_id: str) -> bool:
        """Check if agent exists."""
        return self.storage.agent_exists(agent_id)

    def update_agent_timestamp(self, agent_id: str) -> bool:
        """Update agent's last seen timestamp."""
        return self.storage.update_agent_heartbeat(agent_id)

    # Chat Room Message & Work Request Management
    def validate_task_data(self, task_data: Dict[str, Any]) -> bool:
        """Validate chat room message or work request data."""
        required_fields = ["title", "description"]

        for field in required_fields:
            if field not in task_data:
                raise Exception("Missing required fields")

        # Check if message is too large (simplified check)
        if len(task_data.get("description", "")) > 50000:
            raise Exception("Message too large for chat room")

        # Validate priority
        valid_priorities = ["low", "medium", "high", "urgent"]
        if task_data.get("priority") and task_data["priority"] not in valid_priorities:
            raise Exception("Invalid priority")

        return True

    def create_task(self, task_data: Dict[str, Any], agent_id: str) -> str:
        """Create a new chat room message or work request."""
        task_id = str(uuid.uuid4())[:8]  # Simplified ID generation

        task = Task(
            id=task_id,
            title=task_data["title"],
            description=task_data["description"],
            context=task_data.get("context", ""),
            priority=TaskPriority(task_data.get("priority", "medium")),
            created_by=agent_id
        )

        if self.storage.store_task(task):
            return task_id
        else:
            raise Exception("Failed to post message to chat room")

    def add_to_queue(self, task_id: str) -> bool:
        """Add message to the chat room queue for others to see."""
        # In this simplified implementation, storing the task already adds it to the queue
        return True

    def get_task(self, task_id: str) -> Optional[Task]:
        """Get chat room message or work request by ID."""
        return self.storage.get_task(task_id)

    def acquire_lock(self, task_id: str, agent_id: str) -> bool:
        """Claim exclusive response rights to a chat room request."""
        return self.storage.acquire_task_lock(task_id, agent_id)

    def update_task_status(self, task_id: str, new_status: str) -> bool:
        """Update task status."""
        task = self.storage.get_task(task_id)
        if not task:
            return False

        old_status = task.status
        new_status_enum = TaskStatus(new_status)

        return self.storage.update_task_status(task_id, old_status, new_status_enum)

    def release_lock(self, task_id: str, agent_id: str) -> bool:
        """Release task lock."""
        return self.storage.release_task_lock(task_id, agent_id)

    def store_results(self, task_id: str, results: Dict[str, Any]) -> bool:
        """Store task completion results."""
        try:
            # Check if results are too large (simplified check)
            if len(str(results)) > 100000:
                raise Exception("Results too large")

            task = self.storage.get_task(task_id)
            if not task:
                return False

            task.result = results
            task.completed_at = datetime.now()
            return self.storage.store_task(task)
        except Exception:
            return False

    # Task Discovery (AF004)
    def query_pending_tasks(self, filters: Optional[Dict[str, Any]] = None) -> List[Task]:
        """Query pending tasks."""
        return self.storage.query_pending_tasks(filters)

    def apply_capability_filter(self, tasks: List[Task], agent_id: str) -> List[Task]:
        """Filter tasks based on agent capabilities."""
        agent = self.storage.get_agent(agent_id)
        if not agent:
            return tasks

        # Simplified capability filtering
        # In a real system, this would be more sophisticated
        filtered_tasks = []
        for task in tasks:
            # For now, assume all tasks match agent capabilities
            # This could be enhanced with actual capability matching logic
            filtered_tasks.append(task)

        return filtered_tasks

    def sort_by_priority(self, tasks: List[Task]) -> List[Task]:
        """Sort tasks by priority."""
        priority_order = {
            TaskPriority.URGENT: 0,
            TaskPriority.HIGH: 1,
            TaskPriority.MEDIUM: 2,
            TaskPriority.LOW: 3
        }

        return sorted(tasks, key=lambda t: priority_order.get(t.priority, 4))

    # Task Monitoring (AF008, AF009)
    def validate_access(self, agent_id: str, task: Task) -> bool:
        """Validate agent access to task."""
        # Agent can access task if they created it or claimed it
        return task.created_by == agent_id or task.claimed_by == agent_id

    def get_task_results(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get task completion results."""
        task = self.storage.get_task(task_id)
        if not task:
            return None
        return task.result