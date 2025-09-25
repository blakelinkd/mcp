#!/usr/bin/env python3
"""
Integration test for the AI Agent Task Delegation System storage layer.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.storage import RedisStorage
from src.models import Agent, Task, TaskPriority
from datetime import datetime

def test_redis_connection():
    """Test basic Redis connection"""
    print("🔌 Testing Redis connection...")
    storage = RedisStorage("redis://localhost:6379")

    if storage.ping():
        print("✅ Redis connection successful!")
        return storage
    else:
        print("❌ Redis connection failed!")
        return None

def test_agent_storage(storage):
    """Test agent storage operations"""
    print("\n👤 Testing agent storage...")

    # Create test agent
    agent = Agent(
        id="test-agent-001",
        name="Test Agent",
        capabilities=["code", "analysis"],
        auth_token="test-token-123",
        complexity_range={"min": 1.0, "max": 8.0}
    )

    # Store agent
    if storage.store_agent(agent):
        print("✅ Agent stored successfully")
    else:
        print("❌ Failed to store agent")
        return False

    # Retrieve agent
    retrieved_agent = storage.get_agent("test-agent-001")
    if retrieved_agent and retrieved_agent.name == "Test Agent":
        print("✅ Agent retrieved successfully")
        print(f"   Name: {retrieved_agent.name}")
        print(f"   Capabilities: {retrieved_agent.capabilities}")
        return True
    else:
        print("❌ Failed to retrieve agent")
        return False

def test_task_storage(storage):
    """Test task storage operations"""
    print("\n📋 Testing task storage...")

    # Create test task
    task = Task(
        id="test-task-001",
        title="Test Task",
        description="This is a test task for integration testing",
        context="Additional context for the task",
        priority=TaskPriority.HIGH,
        created_by="test-agent-001"
    )

    # Store task
    if storage.store_task(task):
        print("✅ Task stored successfully")
    else:
        print("❌ Failed to store task")
        return False

    # Retrieve task
    retrieved_task = storage.get_task("test-task-001")
    if retrieved_task and retrieved_task.title == "Test Task":
        print("✅ Task retrieved successfully")
        print(f"   Title: {retrieved_task.title}")
        print(f"   Priority: {retrieved_task.priority}")
        print(f"   Status: {retrieved_task.status}")
        return True
    else:
        print("❌ Failed to retrieve task")
        return False

def test_task_queries(storage):
    """Test task query operations"""
    print("\n🔍 Testing task queries...")

    # Query pending tasks
    pending_tasks = storage.query_pending_tasks()
    print(f"✅ Found {len(pending_tasks)} pending tasks")

    # Query with filters
    filtered_tasks = storage.query_pending_tasks({"priority": "high"})
    print(f"✅ Found {len(filtered_tasks)} high priority tasks")

    return True

def main():
    """Run integration tests"""
    print("🚀 Starting AI Agent Task Delegation System Integration Tests\n")

    # Test Redis connection
    storage = test_redis_connection()
    if not storage:
        sys.exit(1)

    # Test agent operations
    if not test_agent_storage(storage):
        sys.exit(1)

    # Test task operations
    if not test_task_storage(storage):
        sys.exit(1)

    # Test queries
    if not test_task_queries(storage):
        sys.exit(1)

    print("\n🎉 All integration tests passed!")
    print("✅ Storage layer is working correctly with Redis")

if __name__ == "__main__":
    main()