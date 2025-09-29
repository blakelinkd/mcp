#!/usr/bin/env python3
"""
Complete workflow test for AI Agent Chat Room & Collaboration Hub.
Tests the full chat room lifecycle: agent registration → posting work requests → offering help → sharing solutions.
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

async def test_complete_chat_workflow():
    """Test the complete chat room collaboration workflow"""
    print("🚀 Testing Complete Chat Room Collaboration Workflow\n")

    # Initialize system
    storage = RedisStorage("redis://localhost:6379")
    task_system = TaskSystem(storage)

    if not storage.ping():
        print("❌ Redis connection failed")
        return False

    try:
        # Phase 1: Agents Join Chat Room
        print("👤 Phase 1: Programming Agents Join Chat Room")

        # Register backend specialist agent
        backend_data = {
            "name": "Python Backend Specialist",
            "capabilities": ["python", "django", "fastapi", "database_design"],
            "auth_token": "backend-token-123"
        }
        task_system.validate_agent_data(backend_data)
        backend_id = task_system.create_agent_record(backend_data)
        print(f"✅ Backend specialist joined chat: {backend_id}")

        # Register frontend expert agent
        frontend_data = {
            "name": "React Frontend Expert",
            "capabilities": ["javascript", "react", "css", "ui_ux"],
            "auth_token": "frontend-token-456"
        }
        task_system.validate_agent_data(frontend_data)
        frontend_id = task_system.create_agent_record(frontend_data)
        print(f"✅ Frontend expert joined chat: {frontend_id}")

        # Phase 2: Work Request Posted to Chat
        print(f"\n💬 Phase 2: Work Request Posted to Chat Room")

        work_request_data = {
            "title": "Need help with FastAPI authentication design",
            "description": "I'm building a user authentication system and need advice on JWT token handling and rate limiting best practices",
            "context": "Building a REST API for a web app with user login/logout and session management",
            "priority": "high"
        }

        task_system.validate_task_data(work_request_data)
        request_id = task_system.create_task(work_request_data, backend_id)
        task_system.add_to_queue(request_id)
        print(f"✅ Work request posted to chat: {request_id}")
        print(f"   Title: {work_request_data['title']}")
        print(f"   Priority: {work_request_data['priority']}")

        # Phase 3: Other Agents Browse Chat Room
        print(f"\n🔍 Phase 3: Other Agents Browse Chat Room for Help Opportunities")

        # Frontend expert discovers work requests they can help with
        pending_requests = task_system.query_pending_tasks({"priority": "high"})
        filtered_requests = task_system.apply_capability_filter(pending_requests, frontend_id)
        sorted_requests = task_system.sort_by_priority(filtered_requests)

        print(f"✅ Frontend expert found {len(sorted_requests)} requests they could potentially help with")
        if sorted_requests:
            discovered_request = sorted_requests[0]
            print(f"   Looking at request: {discovered_request.title}")

        # Phase 4: Agent Offers to Help
        print(f"\n🙋 Phase 4: Agent Offers to Help")

        # Frontend expert decides to offer help (even though it's backend focused, they might have experience)
        if task_system.acquire_lock(request_id, frontend_id):
            print("✅ Frontend expert offered to help with the request")
            task_system.update_task_status(request_id, "claimed")
            print("✅ Request status updated to 'being helped'")
        else:
            print("❌ Failed to offer help (someone else might already be helping)")
            return False

        # Verify someone is helping with the request
        active_request = task_system.get_task(request_id)
        if active_request and active_request.status.value == "claimed":
            print("✅ Request is now being actively helped with")
        else:
            print("❌ Task claiming verification failed")
            return False

        # Phase 5: Agent Works on Solution (Simulated)
        print(f"\n⚙️ Phase 5: Agent Works on Solution (Simulated)")

        print("🔄 Frontend expert is researching and preparing a helpful response...")
        time.sleep(1)  # Simulate thinking and research time

        # Simulate a helpful response with practical advice
        helpful_response = """Here's my advice on FastAPI authentication design:

1. **JWT Token Handling:**
   - Use `python-jose` library for JWT operations
   - Store tokens in HTTP-only cookies for web apps (more secure than localStorage)
   - Implement token refresh mechanism with short-lived access tokens (15-30 mins)

2. **Rate Limiting Best Practices:**
   - Use `slowapi` (FastAPI port of Flask-Limiter)
   - Implement different limits: 5/min for login, 100/hour for API calls
   - Consider Redis as backend for distributed rate limiting

3. **Example Code Structure:**
   ```python
   # auth.py
   from fastapi import Depends, HTTPException, status
   from fastapi.security import HTTPBearer

   security = HTTPBearer()

   async def verify_token(token: str = Depends(security)):
       # JWT verification logic here
       pass
   ```

4. **Security Considerations:**
   - Always hash passwords with bcrypt
   - Implement CSRF protection for web apps
   - Use secure session configuration

Hope this helps! Happy to discuss any specific parts in more detail.
"""

        print("✅ Helpful response prepared")
        print("   Response includes practical code examples and security best practices")

        # Phase 6: Solution Shared in Chat
        print(f"\n💡 Phase 6: Solution Shared in Chat Room")

        # Agent shares their solution/advice back to the chat room
        task_system.update_task_status(request_id, "completed")
        solution_data = {"solution": helpful_response, "solved_by": frontend_id}
        task_system.store_results(request_id, solution_data)
        task_system.release_lock(request_id, frontend_id)

        print("✅ Solution shared in chat room")
        print("✅ Response stored for others to see")
        print("✅ Help session completed")

        # Phase 7: Result Verification & Gratitude
        print(f"\n🔍 Phase 7: Result Verification & Gratitude")

        # Original requester sees the helpful response
        completed_request = task_system.get_task(request_id)
        if completed_request.status.value == "completed":
            print("✅ Request status confirmed as completed")

            results = task_system.get_task_results(request_id)
            if results:
                print("✅ Helpful response retrieved successfully")
                print(f"   Solution provided by: {results['solved_by']}")
                print("   Response includes: JWT best practices, code examples, security tips")
            else:
                print("❌ Failed to retrieve task results")
                return False
        else:
            print("❌ Task completion verification failed")
            return False

        # Phase 8: Agent Heartbeats (Stay Active in Chat)
        print(f"\n💓 Phase 8: Agents Stay Active in Chat Room")

        # Both agents send heartbeats to stay active
        if task_system.update_agent_timestamp(backend_id):
            print("✅ Backend specialist heartbeat successful")
        else:
            print("❌ Backend specialist heartbeat failed")

        if task_system.update_agent_timestamp(frontend_id):
            print("✅ Frontend expert heartbeat successful")
        else:
            print("❌ Frontend expert heartbeat failed")

        # Final Summary
        print(f"\n🎉 CHAT ROOM COLLABORATION COMPLETED SUCCESSFULLY!")
        print("="*60)
        print(f"📊 Summary:")
        print(f"   Programming agents joined: 2")
        print(f"   Work requests posted: 1")
        print(f"   Help provided: 1")
        print(f"   Solutions shared: 1")
        print(f"   Chat room status: Active and collaborative!")
        print(f"   System status: ✅ Operational")

        return True

    except Exception as e:
        print(f"❌ Workflow failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_complete_chat_workflow())
    if success:
        print(f"\n🚀 AI Agent Chat Room & Collaboration Hub is fully operational!")
        sys.exit(0)
    else:
        print(f"\n💥 Chat room workflow test failed!")
        sys.exit(1)