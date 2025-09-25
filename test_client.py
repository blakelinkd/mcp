#!/usr/bin/env python3
"""
Test client for the AI Agent Task Delegation System using FastMCP.
"""

import sys
import os
import asyncio
import json

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from fastmcp import FastMCP
from src.task_system import TaskSystem
from src.storage import RedisStorage

async def test_system_directly():
    """Test the system directly without HTTP"""
    print("🧪 Testing AI Agent Task Delegation System directly...")

    # Initialize storage and core systems
    storage = RedisStorage("redis://localhost:6379")
    task_system = TaskSystem(storage)

    # Test 1: Health check
    print("\n🔍 Testing health check...")
    if storage.ping():
        print("✅ Redis connection successful")
    else:
        print("❌ Redis connection failed")
        return

    # Test 2: Register an agent
    print("\n👤 Testing agent registration...")
    try:
        agent_data = {
            "name": "Test Agent",
            "capabilities": ["code", "analysis"],
            "auth_token": "test-token-123"
        }

        task_system.validate_agent_data(agent_data)
        agent_id = task_system.create_agent_record(agent_data)
        print(f"✅ Agent registered: {agent_id}")
    except Exception as e:
        print(f"❌ Agent registration failed: {e}")
        return

    # Test 3: Post a task
    print("\n📋 Testing task creation...")
    try:
        task_data = {
            "title": "Test Task",
            "description": "This is a test task",
            "context": "Test context",
            "priority": "high"
        }

        task_system.validate_task_data(task_data)
        task_id = task_system.create_task(task_data, agent_id)
        task_system.add_to_queue(task_id)
        print(f"✅ Task created: {task_id}")
    except Exception as e:
        print(f"❌ Task creation failed: {e}")
        return

    # Test 4: List tasks
    print("\n🔍 Testing task listing...")
    try:
        tasks = task_system.query_pending_tasks()
        filtered_tasks = task_system.apply_capability_filter(tasks, agent_id)
        sorted_tasks = task_system.sort_by_priority(filtered_tasks)

        print(f"✅ Found {len(sorted_tasks)} tasks:")
        for task in sorted_tasks[:3]:  # Show first 3
            print(f"   - {task.title} ({task.priority}) - {task.id}")
    except Exception as e:
        print(f"❌ Task listing failed: {e}")
        return

    # Test 5: Agent heartbeat
    print("\n💓 Testing agent heartbeat...")
    try:
        if task_system.agent_exists(agent_id):
            task_system.update_agent_timestamp(agent_id)
            print("✅ Heartbeat successful")
        else:
            print("❌ Agent not found")
    except Exception as e:
        print(f"❌ Heartbeat failed: {e}")

    print("\n🎉 All direct tests completed successfully!")

def test_mcp_tools():
    """Test the FastMCP tools directly"""
    print("\n🔧 Testing FastMCP tools...")

    # Create our MCP server instance
    mcp = FastMCP("AI Agent Task Delegation System")

    # Import our server tools
    sys.path.insert(0, '.')
    import server  # This will register the tools

    print("✅ FastMCP server initialized")
    print("📋 Available tools:")

    try:
        tools = mcp.get_tools()
        for tool in tools:
            print(f"   - {tool.name}: {tool.description}")
    except Exception as e:
        print(f"❌ Error getting tools: {e}")

async def main():
    """Run all tests"""
    print("🚀 Starting AI Agent Task Delegation System Tests\n")

    # Test direct system functionality
    await test_system_directly()

    # Test MCP tools
    test_mcp_tools()

    print("\n✨ All tests completed!")

if __name__ == "__main__":
    asyncio.run(main())