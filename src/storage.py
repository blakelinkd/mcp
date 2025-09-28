"""
Redis storage layer for the AI Agent Task Delegation System.
"""

import json
import redis
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from .models import Task, Agent, TaskStatus, AgentStatus


class RedisStorage:
    """Redis storage backend for the task delegation system."""

    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis = redis.from_url(redis_url, decode_responses=True)

    def ping(self) -> bool:
        """Test Redis connection."""
        try:
            return self.redis.ping()
        except Exception:
            return False

    # Agent operations
    def store_agent(self, agent: Agent) -> bool:
        """Store agent data."""
        try:
            agent_data = agent.model_dump()
            agent_data["last_seen"] = agent_data["last_seen"].isoformat()

            # Convert complex data to JSON strings and handle None values
            for key, value in list(agent_data.items()):
                if value is None:
                    del agent_data[key]  # Remove None values
                elif isinstance(value, (list, dict)):
                    agent_data[key] = json.dumps(value)
                elif hasattr(value, 'value'):  # Handle enums
                    agent_data[key] = value.value

            self.redis.hset(f"agent:{agent.id}", mapping=agent_data)
            self.redis.sadd("agents:active", agent.id)
            return True
        except Exception as e:
            print(f"Error storing agent: {e}")
            return False

    def get_agent(self, agent_id: str) -> Optional[Agent]:
        """Retrieve agent data."""
        try:
            data = self.redis.hgetall(f"agent:{agent_id}")
            if not data:
                return None

            data["last_seen"] = datetime.fromisoformat(data["last_seen"])
            data["capabilities"] = json.loads(data["capabilities"]) if isinstance(data["capabilities"], str) else data["capabilities"]
            data["current_tasks"] = json.loads(data["current_tasks"]) if isinstance(data["current_tasks"], str) else data["current_tasks"]

            if data.get("complexity_range"):
                data["complexity_range"] = json.loads(data["complexity_range"]) if isinstance(data["complexity_range"], str) else data["complexity_range"]
            if data.get("context_limits"):
                data["context_limits"] = json.loads(data["context_limits"]) if isinstance(data["context_limits"], str) else data["context_limits"]

            return Agent(**data)
        except Exception:
            return None

    def agent_exists(self, agent_id: str) -> bool:
        """Check if agent exists."""
        return self.redis.exists(f"agent:{agent_id}") > 0

    def update_agent_heartbeat(self, agent_id: str) -> bool:
        """Update agent's last seen timestamp."""
        try:
            self.redis.hset(f"agent:{agent_id}", "last_seen", datetime.now().isoformat())
            return True
        except Exception:
            return False

    # Task operations
    def store_task(self, task: Task) -> bool:
        """Store task data."""
        try:
            task_data = task.model_dump()
            # Convert datetime fields to ISO format
            for field in ["created_at", "claimed_at", "completed_at", "lock_expiry"]:
                if task_data.get(field):
                    task_data[field] = task_data[field].isoformat()

            # Convert complex data and handle None values
            for key, value in list(task_data.items()):
                if value is None:
                    del task_data[key]  # Remove None values
                elif isinstance(value, (list, dict)):
                    task_data[key] = json.dumps(value)
                elif hasattr(value, 'value'):  # Handle enums
                    task_data[key] = value.value

            self.redis.hset(f"task:{task.id}", mapping=task_data)

            # Add to status-specific sets
            self.redis.sadd(f"tasks:{task.status.value}", task.id)
            self.redis.sadd("tasks:all", task.id)

            return True
        except Exception as e:
            print(f"Error storing task: {e}")
            return False

    def get_task(self, task_id: str) -> Optional[Task]:
        """Retrieve task data."""
        try:
            data = self.redis.hgetall(f"task:{task_id}")
            if not data:
                return None

            # Convert ISO strings back to datetime
            for field in ["created_at", "claimed_at", "completed_at", "lock_expiry"]:
                if data.get(field):
                    data[field] = datetime.fromisoformat(data[field])

            # Parse JSON fields
            if data.get("complexity"):
                data["complexity"] = json.loads(data["complexity"])
            if data.get("result"):
                data["result"] = json.loads(data["result"])
            if data.get("dependencies"):
                data["dependencies"] = json.loads(data["dependencies"])

            return Task(**data)
        except Exception as e:
            print(f"Error retrieving task: {e}")
            return None

    def query_tasks_by_status(self, status: TaskStatus) -> List[str]:
        """Get task IDs by status."""
        try:
            return list(self.redis.smembers(f"tasks:{status.value}"))
        except Exception:
            return []

    def update_task_status(self, task_id: str, old_status: TaskStatus, new_status: TaskStatus) -> bool:
        """Update task status and move between sets."""
        try:
            self.redis.hset(f"task:{task_id}", "status", new_status.value)
            self.redis.smove(f"tasks:{old_status.value}", f"tasks:{new_status.value}", task_id)
            return True
        except Exception:
            return False

    # Query operations
    def query_pending_tasks(self, filters: Optional[Dict[str, Any]] = None) -> List[Task]:
        """Query pending tasks with optional filters."""
        try:
            task_ids = self.query_tasks_by_status(TaskStatus.PENDING)
            tasks = []

            for task_id in task_ids:
                task = self.get_task(task_id)
                if task and self._matches_filters(task, filters):
                    tasks.append(task)

            return tasks
        except Exception:
            return []

    def _matches_filters(self, task: Task, filters: Optional[Dict[str, Any]]) -> bool:
        """Check if task matches given filters."""
        if not filters:
            return True

        for key, value in filters.items():
            if key == "priority" and task.priority != value:
                return False
            elif key == "created_by" and task.created_by != value:
                return False
            # Add more filter criteria as needed

        return True

    # Lock operations
    def acquire_task_lock(self, task_id: str, agent_id: str, ttl_seconds: int = 1800) -> bool:
        """Acquire distributed lock on a task."""
        try:
            lock_key = f"lock:task:{task_id}"
            success = self.redis.set(lock_key, agent_id, nx=True, ex=ttl_seconds)
            return bool(success)
        except Exception:
            return False

    def release_task_lock(self, task_id: str, agent_id: str) -> bool:
        """Release distributed lock on a task."""
        try:
            lock_key = f"lock:task:{task_id}"
            # Use Lua script for atomic check and delete
            lua_script = """
            if redis.call("get", KEYS[1]) == ARGV[1] then
                return redis.call("del", KEYS[1])
            else
                return 0
            end
            """
            result = self.redis.eval(lua_script, 1, lock_key, agent_id)
            return bool(result)
        except Exception:
            return False

    def check_lock_owner(self, task_id: str) -> Optional[str]:
        """Check who owns the lock on a task."""
        try:
            lock_key = f"lock:task:{task_id}"
            return self.redis.get(lock_key)
        except Exception:
            return None