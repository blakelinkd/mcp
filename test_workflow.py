#!/usr/bin/env python3
"""
Complete workflow test for AI Agent Task Delegation System.
Tests the full lifecycle: agent registration → task posting → task claiming → completion.
"""

import sys
import os
import asyncio
import time
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.task_system import TaskSystem
from src.storage import RedisStorage

async def test_complete_delegation_workflow():
    """Test the complete task delegation workflow"""
    print("🚀 Testing Complete Task Delegation Workflow\n")

    # Initialize system
    storage = RedisStorage("redis://localhost:6379")
    task_system = TaskSystem(storage)

    if not storage.ping():
        print("❌ Redis connection failed")
        return False

    try:
        # Phase 1: Agent Registration
        print("👤 Phase 1: Agent Registration")

        # Register creator agent
        creator_data = {
            "name": "Task Creator Agent",
            "capabilities": ["task_creation", "management"],
            "auth_token": "creator-token-123"
        }
        task_system.validate_agent_data(creator_data)
        creator_id = task_system.create_agent_record(creator_data)
        print(f"✅ Creator agent registered: {creator_id}")

        # Register worker agent
        worker_data = {
            "name": "Code Worker Agent",
            "capabilities": ["code", "analysis", "debugging"],
            "auth_token": "worker-token-456"
        }
        task_system.validate_agent_data(worker_data)
        worker_id = task_system.create_agent_record(worker_data)
        print(f"✅ Worker agent registered: {worker_id}")

        # Phase 2: Task Creation
        print(f"\n📋 Phase 2: Task Creation")

        task_data = {
            "title": "Implement User Authentication System",
            "description": "Create a secure user authentication system with login, logout, and session management",
            "context": "The system should support JWT tokens and have rate limiting",
            "priority": "high"
        }

        task_system.validate_task_data(task_data)
        task_id = task_system.create_task(task_data, creator_id)
        task_system.add_to_queue(task_id)
        print(f"✅ Task created: {task_id}")
        print(f"   Title: {task_data['title']}")
        print(f"   Priority: {task_data['priority']}")

        # Phase 3: Task Discovery
        print(f"\n🔍 Phase 3: Task Discovery")

        # Worker discovers available tasks
        pending_tasks = task_system.query_pending_tasks({"priority": "high"})
        filtered_tasks = task_system.apply_capability_filter(pending_tasks, worker_id)
        sorted_tasks = task_system.sort_by_priority(filtered_tasks)

        print(f"✅ Worker found {len(sorted_tasks)} suitable tasks")
        if sorted_tasks:
            discovered_task = sorted_tasks[0]
            print(f"   Selected task: {discovered_task.title}")

        # Phase 4: Task Claiming
        print(f"\n🎯 Phase 4: Task Claiming")

        # Worker attempts to claim the task
        if task_system.acquire_lock(task_id, worker_id):
            print("✅ Task lock acquired")
            task_system.update_task_status(task_id, "claimed")
            print("✅ Task status updated to 'claimed'")
        else:
            print("❌ Failed to acquire task lock")
            return False

        # Verify task is claimed
        claimed_task = task_system.get_task(task_id)
        if claimed_task and claimed_task.status.value == "claimed":
            print("✅ Task successfully claimed by worker")
        else:
            print("❌ Task claiming verification failed")
            return False

        # Phase 5: Task Execution (Simulated)
        print(f"\n⚙️ Phase 5: Task Execution (Simulated)")

        print("🔄 Worker is processing the task...")
        time.sleep(1)  # Simulate work

        # Simulate work results
        execution_results = {
            "status": "completed",
            "implementation": "JWT-based authentication system implemented",
            "files_created": ["auth.py", "middleware.py", "tests/test_auth.py"],
            "test_results": "All 15 tests passing",
            "execution_time": "45 minutes",
            "notes": "Added rate limiting and secure session management"
        }

        print("✅ Task execution completed")
        print(f"   Files created: {len(execution_results['files_created'])}")
        print(f"   Test results: {execution_results['test_results']}")

        # Phase 6: Task Completion
        print(f"\n✅ Phase 6: Task Completion")

        # Worker submits results and completes task
        task_system.update_task_status(task_id, "completed")
        task_system.store_results(task_id, execution_results)
        task_system.release_lock(task_id, worker_id)

        print("✅ Task marked as completed")
        print("✅ Results stored")
        print("✅ Task lock released")

        # Phase 7: Result Verification
        print(f"\n🔍 Phase 7: Result Verification")

        # Creator retrieves results
        completed_task = task_system.get_task(task_id)
        if completed_task.status.value == "completed":
            print("✅ Task status confirmed as completed")

            results = task_system.get_task_results(task_id)
            if results:
                print("✅ Task results retrieved successfully")
                print(f"   Implementation: {results['implementation']}")
                print(f"   Test Status: {results['test_results']}")
            else:
                print("❌ Failed to retrieve task results")
                return False
        else:
            print("❌ Task completion verification failed")
            return False

        # Phase 8: Agent Heartbeats
        print(f"\n💓 Phase 8: Agent Heartbeat Monitoring")

        # Both agents send heartbeats
        if task_system.update_agent_timestamp(creator_id):
            print("✅ Creator agent heartbeat successful")
        else:
            print("❌ Creator agent heartbeat failed")

        if task_system.update_agent_timestamp(worker_id):
            print("✅ Worker agent heartbeat successful")
        else:
            print("❌ Worker agent heartbeat failed")

        # Final Summary
        print(f"\n🎉 WORKFLOW COMPLETED SUCCESSFULLY!")
        print("="*50)
        print(f"📊 Summary:")
        print(f"   Agents registered: 2")
        print(f"   Tasks created: 1")
        print(f"   Tasks completed: 1")
        print(f"   Total execution time: ~{execution_results['execution_time']}")
        print(f"   System status: ✅ Operational")

        return True

    except Exception as e:
        print(f"❌ Workflow failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_complete_delegation_workflow())
    if success:
        print(f"\n🚀 AI Agent Task Delegation System is fully operational!")
        sys.exit(0)
    else:
        print(f"\n💥 Workflow test failed!")
        sys.exit(1)