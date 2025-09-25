"""
Test suite for atomic flows in the AI Agent Task Delegation System.
Tests are based on user flows defined in user_flows.toml.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta
import json
import asyncio


class TestAgentManagement:
    """Tests for agent management atomic flows (AF001, AF002)"""

    @pytest.fixture
    def mock_agent_data(self):
        return {
            "name": "test-agent",
            "capabilities": ["code", "analysis"],
            "auth_token": "valid-token-123"
        }

    @pytest.fixture
    def mock_system(self):
        system = Mock()
        system.validate_agent_data = Mock(return_value=True)
        system.create_agent_record = Mock(return_value="agent-001")
        system.agent_exists = Mock(return_value=True)
        system.update_agent_timestamp = Mock(return_value=True)
        return system

    def test_register_agent_success(self, mock_system, mock_agent_data):
        """Test AF001: Register Agent - successful registration"""
        # Given
        mock_system.validate_agent_data.return_value = True
        mock_system.create_agent_record.return_value = "agent-001"

        # When
        result = self._register_agent(mock_system, mock_agent_data)

        # Then
        assert result["success"] is True
        assert result["agent_id"] == "agent-001"
        mock_system.validate_agent_data.assert_called_once_with(mock_agent_data)
        mock_system.create_agent_record.assert_called_once()

    def test_register_agent_invalid_auth(self, mock_system, mock_agent_data):
        """Test AF001: Register Agent - invalid authentication"""
        # Given
        mock_agent_data["auth_token"] = "invalid-token"
        mock_system.validate_agent_data.side_effect = Exception("Invalid authentication")

        # When/Then
        with pytest.raises(Exception, match="Invalid authentication"):
            self._register_agent(mock_system, mock_agent_data)

    def test_register_agent_duplicate_name(self, mock_system, mock_agent_data):
        """Test AF001: Register Agent - duplicate agent name"""
        # Given
        mock_system.validate_agent_data.side_effect = Exception("Duplicate agent name")

        # When/Then
        with pytest.raises(Exception, match="Duplicate agent name"):
            self._register_agent(mock_system, mock_agent_data)

    def test_register_agent_invalid_capabilities(self, mock_system, mock_agent_data):
        """Test AF001: Register Agent - invalid capabilities format"""
        # Given
        mock_agent_data["capabilities"] = "invalid-format"
        mock_system.validate_agent_data.side_effect = Exception("Invalid capabilities format")

        # When/Then
        with pytest.raises(Exception, match="Invalid capabilities format"):
            self._register_agent(mock_system, mock_agent_data)

    def test_send_heartbeat_success(self, mock_system):
        """Test AF002: Send Heartbeat - successful heartbeat"""
        # Given
        agent_id = "agent-001"
        mock_system.agent_exists.return_value = True
        mock_system.update_agent_timestamp.return_value = True

        # When
        result = self._send_heartbeat(mock_system, agent_id)

        # Then
        assert result["success"] is True
        mock_system.agent_exists.assert_called_once_with(agent_id)
        mock_system.update_agent_timestamp.assert_called_once_with(agent_id)

    def test_send_heartbeat_agent_not_found(self, mock_system):
        """Test AF002: Send Heartbeat - agent not found"""
        # Given
        agent_id = "non-existent-agent"
        mock_system.agent_exists.return_value = False

        # When/Then
        with pytest.raises(Exception, match="Agent not found"):
            self._send_heartbeat(mock_system, agent_id)

    def test_send_heartbeat_invalid_agent_id(self, mock_system):
        """Test AF002: Send Heartbeat - invalid agent ID"""
        # Given
        agent_id = ""

        # When/Then
        with pytest.raises(Exception, match="Invalid agent ID"):
            self._send_heartbeat(mock_system, agent_id)

    def _register_agent(self, system, agent_data):
        """Helper method to simulate agent registration"""
        if not agent_data.get("auth_token") or agent_data["auth_token"] == "invalid-token":
            raise Exception("Invalid authentication")

        system.validate_agent_data(agent_data)
        agent_id = system.create_agent_record(agent_data)

        return {"success": True, "agent_id": agent_id}

    def _send_heartbeat(self, system, agent_id):
        """Helper method to simulate heartbeat sending"""
        if not agent_id:
            raise Exception("Invalid agent ID")

        if not system.agent_exists(agent_id):
            raise Exception("Agent not found")

        system.update_agent_timestamp(agent_id)
        return {"success": True}


class TestTaskManagement:
    """Tests for task management atomic flows (AF003, AF005, AF006, AF007)"""

    @pytest.fixture
    def mock_task_data(self):
        return {
            "title": "Test Task",
            "description": "Test task description",
            "context": "Test context",
            "priority": "high"
        }

    @pytest.fixture
    def mock_system(self):
        system = Mock()
        system.validate_task_data = Mock(return_value=True)
        system.create_task = Mock(return_value="task-001")
        system.add_to_queue = Mock(return_value=True)
        system.get_task = Mock()
        system.acquire_lock = Mock(return_value=True)
        system.update_task_status = Mock(return_value=True)
        system.release_lock = Mock(return_value=True)
        system.store_results = Mock(return_value=True)
        return system

    def test_post_task_success(self, mock_system, mock_task_data):
        """Test AF003: Post Task - successful task creation"""
        # Given
        mock_system.validate_task_data.return_value = True
        mock_system.create_task.return_value = "task-001"

        # When
        result = self._post_task(mock_system, "agent-001", mock_task_data)

        # Then
        assert result["success"] is True
        assert result["task_id"] == "task-001"
        mock_system.validate_task_data.assert_called_once_with(mock_task_data)
        mock_system.create_task.assert_called_once()
        mock_system.add_to_queue.assert_called_once_with("task-001")

    def test_post_task_too_large(self, mock_system, mock_task_data):
        """Test AF003: Post Task - task too large"""
        # Given
        mock_task_data["description"] = "x" * 100000  # Simulate large task
        mock_system.validate_task_data.side_effect = Exception("Task too large")

        # When/Then
        with pytest.raises(Exception, match="Task too large"):
            self._post_task(mock_system, "agent-001", mock_task_data)

    def test_post_task_invalid_priority(self, mock_system, mock_task_data):
        """Test AF003: Post Task - invalid priority"""
        # Given
        mock_task_data["priority"] = "invalid"
        mock_system.validate_task_data.side_effect = Exception("Invalid priority")

        # When/Then
        with pytest.raises(Exception, match="Invalid priority"):
            self._post_task(mock_system, "agent-001", mock_task_data)

    def test_post_task_missing_required_fields(self, mock_system):
        """Test AF003: Post Task - missing required fields"""
        # Given
        incomplete_task = {"title": "Test"}  # Missing description
        mock_system.validate_task_data.side_effect = Exception("Missing required fields")

        # When/Then
        with pytest.raises(Exception, match="Missing required fields"):
            self._post_task(mock_system, "agent-001", incomplete_task)

    def test_claim_task_success(self, mock_system):
        """Test AF005: Claim Task - successful task claim"""
        # Given
        task_id = "task-001"
        agent_id = "agent-001"
        mock_task = {"id": task_id, "status": "pending"}
        mock_system.get_task.return_value = mock_task
        mock_system.acquire_lock.return_value = True

        # When
        result = self._claim_task(mock_system, agent_id, task_id)

        # Then
        assert result["success"] is True
        mock_system.get_task.assert_called_once_with(task_id)
        mock_system.acquire_lock.assert_called_once_with(task_id, agent_id)
        mock_system.update_task_status.assert_called_once_with(task_id, "claimed")

    def test_claim_task_already_claimed(self, mock_system):
        """Test AF005: Claim Task - task already claimed"""
        # Given
        task_id = "task-001"
        agent_id = "agent-001"
        mock_task = {"id": task_id, "status": "claimed"}
        mock_system.get_task.return_value = mock_task

        # When/Then
        with pytest.raises(Exception, match="Task already claimed"):
            self._claim_task(mock_system, agent_id, task_id)

    def test_claim_task_not_found(self, mock_system):
        """Test AF005: Claim Task - task not found"""
        # Given
        task_id = "non-existent-task"
        agent_id = "agent-001"
        mock_system.get_task.return_value = None

        # When/Then
        with pytest.raises(Exception, match="Task not found"):
            self._claim_task(mock_system, agent_id, task_id)

    def test_claim_task_lock_failure(self, mock_system):
        """Test AF005: Claim Task - lock acquisition failure"""
        # Given
        task_id = "task-001"
        agent_id = "agent-001"
        mock_task = {"id": task_id, "status": "pending"}
        mock_system.get_task.return_value = mock_task
        mock_system.acquire_lock.return_value = False

        # When/Then
        with pytest.raises(Exception, match="Lock acquisition failure"):
            self._claim_task(mock_system, agent_id, task_id)

    def test_complete_task_success(self, mock_system):
        """Test AF006: Complete Task - successful completion"""
        # Given
        task_id = "task-001"
        agent_id = "agent-001"
        results = {"output": "Task completed successfully"}
        mock_task = {"id": task_id, "status": "claimed", "claimed_by": agent_id}
        mock_system.get_task.return_value = mock_task

        # When
        result = self._complete_task(mock_system, agent_id, task_id, results)

        # Then
        assert result["success"] is True
        mock_system.update_task_status.assert_called_once_with(task_id, "completed")
        mock_system.store_results.assert_called_once_with(task_id, results)
        mock_system.release_lock.assert_called_once_with(task_id)

    def test_complete_task_not_owner(self, mock_system):
        """Test AF006: Complete Task - agent doesn't own task"""
        # Given
        task_id = "task-001"
        agent_id = "agent-002"
        results = {"output": "Task completed"}
        mock_task = {"id": task_id, "status": "claimed", "claimed_by": "agent-001"}
        mock_system.get_task.return_value = mock_task

        # When/Then
        with pytest.raises(Exception, match="Agent doesn't own task"):
            self._complete_task(mock_system, agent_id, task_id, results)

    def test_complete_task_already_completed(self, mock_system):
        """Test AF006: Complete Task - task already completed"""
        # Given
        task_id = "task-001"
        agent_id = "agent-001"
        results = {"output": "Task completed"}
        mock_task = {"id": task_id, "status": "completed", "claimed_by": agent_id}
        mock_system.get_task.return_value = mock_task

        # When/Then
        with pytest.raises(Exception, match="Task already completed"):
            self._complete_task(mock_system, agent_id, task_id, results)

    def test_complete_task_results_too_large(self, mock_system):
        """Test AF006: Complete Task - results too large"""
        # Given
        task_id = "task-001"
        agent_id = "agent-001"
        results = {"output": "x" * 100000}  # Large results
        mock_task = {"id": task_id, "status": "claimed", "claimed_by": agent_id}
        mock_system.get_task.return_value = mock_task
        mock_system.store_results.side_effect = Exception("Results too large")

        # When/Then
        with pytest.raises(Exception, match="Results too large"):
            self._complete_task(mock_system, agent_id, task_id, results)

    def test_abandon_task_success(self, mock_system):
        """Test AF007: Abandon Task - successful abandonment"""
        # Given
        task_id = "task-001"
        agent_id = "agent-001"
        mock_task = {"id": task_id, "status": "claimed", "claimed_by": agent_id}
        mock_system.get_task.return_value = mock_task

        # When
        result = self._abandon_task(mock_system, agent_id, task_id)

        # Then
        assert result["success"] is True
        mock_system.update_task_status.assert_called_once_with(task_id, "pending")
        mock_system.release_lock.assert_called_once_with(task_id)

    def test_abandon_task_not_owner(self, mock_system):
        """Test AF007: Abandon Task - agent doesn't own task"""
        # Given
        task_id = "task-001"
        agent_id = "agent-002"
        mock_task = {"id": task_id, "status": "claimed", "claimed_by": "agent-001"}
        mock_system.get_task.return_value = mock_task

        # When/Then
        with pytest.raises(Exception, match="Agent doesn't own task"):
            self._abandon_task(mock_system, agent_id, task_id)

    def test_abandon_task_not_found(self, mock_system):
        """Test AF007: Abandon Task - task not found"""
        # Given
        task_id = "non-existent-task"
        agent_id = "agent-001"
        mock_system.get_task.return_value = None

        # When/Then
        with pytest.raises(Exception, match="Task not found"):
            self._abandon_task(mock_system, agent_id, task_id)

    def _post_task(self, system, agent_id, task_data):
        """Helper method to simulate task posting"""
        system.validate_task_data(task_data)
        task_id = system.create_task(task_data, agent_id)
        system.add_to_queue(task_id)
        return {"success": True, "task_id": task_id}

    def _claim_task(self, system, agent_id, task_id):
        """Helper method to simulate task claiming"""
        task = system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if task["status"] != "pending":
            raise Exception("Task already claimed")

        if not system.acquire_lock(task_id, agent_id):
            raise Exception("Lock acquisition failure")

        system.update_task_status(task_id, "claimed")
        return {"success": True}

    def _complete_task(self, system, agent_id, task_id, results):
        """Helper method to simulate task completion"""
        task = system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if task["status"] == "completed":
            raise Exception("Task already completed")

        if task.get("claimed_by") != agent_id:
            raise Exception("Agent doesn't own task")

        system.update_task_status(task_id, "completed")
        system.store_results(task_id, results)
        system.release_lock(task_id)
        return {"success": True}

    def _abandon_task(self, system, agent_id, task_id):
        """Helper method to simulate task abandonment"""
        task = system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if task.get("claimed_by") != agent_id:
            raise Exception("Agent doesn't own task")

        system.update_task_status(task_id, "pending")
        system.release_lock(task_id)
        return {"success": True}


class TestTaskDiscovery:
    """Tests for task discovery atomic flows (AF004)"""

    @pytest.fixture
    def mock_system(self):
        system = Mock()
        system.query_pending_tasks = Mock()
        system.apply_capability_filter = Mock()
        system.sort_by_priority = Mock()
        return system

    @pytest.fixture
    def sample_tasks(self):
        return [
            {"id": "task-001", "title": "High Priority Task", "priority": "high"},
            {"id": "task-002", "title": "Medium Priority Task", "priority": "medium"},
            {"id": "task-003", "title": "Low Priority Task", "priority": "low"}
        ]

    def test_list_available_tasks_success(self, mock_system, sample_tasks):
        """Test AF004: List Available Tasks - successful retrieval"""
        # Given
        agent_id = "agent-001"
        filters = {"priority": "high"}
        mock_system.query_pending_tasks.return_value = sample_tasks
        mock_system.apply_capability_filter.return_value = sample_tasks[:1]  # Only high priority
        mock_system.sort_by_priority.return_value = sample_tasks[:1]

        # When
        result = self._list_available_tasks(mock_system, agent_id, filters)

        # Then
        assert result["success"] is True
        assert len(result["tasks"]) == 1
        assert result["tasks"][0]["priority"] == "high"
        mock_system.query_pending_tasks.assert_called_once_with(filters)
        mock_system.apply_capability_filter.assert_called_once()
        mock_system.sort_by_priority.assert_called_once()

    def test_list_available_tasks_no_filters(self, mock_system, sample_tasks):
        """Test AF004: List Available Tasks - no filters applied"""
        # Given
        agent_id = "agent-001"
        filters = {}
        mock_system.query_pending_tasks.return_value = sample_tasks
        mock_system.sort_by_priority.return_value = sample_tasks

        # When
        result = self._list_available_tasks(mock_system, agent_id, filters)

        # Then
        assert result["success"] is True
        assert len(result["tasks"]) == 3
        mock_system.query_pending_tasks.assert_called_once_with(filters)
        mock_system.sort_by_priority.assert_called_once()

    def test_list_available_tasks_invalid_filter(self, mock_system):
        """Test AF004: List Available Tasks - invalid filter criteria"""
        # Given
        agent_id = "agent-001"
        filters = {"invalid_field": "value"}
        mock_system.query_pending_tasks.side_effect = Exception("Invalid filter criteria")

        # When/Then
        with pytest.raises(Exception, match="Invalid filter criteria"):
            self._list_available_tasks(mock_system, agent_id, filters)

    def test_list_available_tasks_database_error(self, mock_system):
        """Test AF004: List Available Tasks - database query error"""
        # Given
        agent_id = "agent-001"
        filters = {}
        mock_system.query_pending_tasks.side_effect = Exception("Database query error")

        # When/Then
        with pytest.raises(Exception, match="Database query error"):
            self._list_available_tasks(mock_system, agent_id, filters)

    def _list_available_tasks(self, system, agent_id, filters):
        """Helper method to simulate task listing"""
        tasks = system.query_pending_tasks(filters)

        # Always apply capability filtering for the agent
        tasks = system.apply_capability_filter(tasks, agent_id)

        tasks = system.sort_by_priority(tasks)
        return {"success": True, "tasks": tasks}


class TestTaskMonitoring:
    """Tests for task monitoring atomic flows (AF008, AF009)"""

    @pytest.fixture
    def mock_system(self):
        system = Mock()
        system.get_task = Mock()
        system.validate_access = Mock(return_value=True)
        system.get_task_results = Mock()
        return system

    def test_check_task_status_success(self, mock_system):
        """Test AF008: Check Task Status - successful status check"""
        # Given
        task_id = "task-001"
        agent_id = "agent-001"
        mock_task = {"id": task_id, "status": "completed", "created_by": agent_id}
        mock_system.get_task.return_value = mock_task
        mock_system.validate_access.return_value = True

        # When
        result = self._check_task_status(mock_system, agent_id, task_id)

        # Then
        assert result["success"] is True
        assert result["status"] == "completed"
        mock_system.get_task.assert_called_once_with(task_id)
        mock_system.validate_access.assert_called_once_with(agent_id, mock_task)

    def test_check_task_status_not_found(self, mock_system):
        """Test AF008: Check Task Status - task not found"""
        # Given
        task_id = "non-existent-task"
        agent_id = "agent-001"
        mock_system.get_task.return_value = None

        # When/Then
        with pytest.raises(Exception, match="Task not found"):
            self._check_task_status(mock_system, agent_id, task_id)

    def test_check_task_status_access_denied(self, mock_system):
        """Test AF008: Check Task Status - access denied"""
        # Given
        task_id = "task-001"
        agent_id = "agent-002"
        mock_task = {"id": task_id, "status": "completed", "created_by": "agent-001"}
        mock_system.get_task.return_value = mock_task
        mock_system.validate_access.return_value = False

        # When/Then
        with pytest.raises(Exception, match="Access denied"):
            self._check_task_status(mock_system, agent_id, task_id)

    def test_retrieve_task_results_success(self, mock_system):
        """Test AF009: Retrieve Task Results - successful retrieval"""
        # Given
        task_id = "task-001"
        agent_id = "agent-001"
        mock_task = {"id": task_id, "status": "completed", "created_by": agent_id}
        mock_results = {"output": "Task completed successfully"}
        mock_system.get_task.return_value = mock_task
        mock_system.validate_access.return_value = True
        mock_system.get_task_results.return_value = mock_results

        # When
        result = self._retrieve_task_results(mock_system, agent_id, task_id)

        # Then
        assert result["success"] is True
        assert result["results"] == mock_results
        mock_system.get_task.assert_called_once_with(task_id)
        mock_system.validate_access.assert_called_once_with(agent_id, mock_task)
        mock_system.get_task_results.assert_called_once_with(task_id)

    def test_retrieve_task_results_not_completed(self, mock_system):
        """Test AF009: Retrieve Task Results - task not completed"""
        # Given
        task_id = "task-001"
        agent_id = "agent-001"
        mock_task = {"id": task_id, "status": "pending", "created_by": agent_id}
        mock_system.get_task.return_value = mock_task
        mock_system.validate_access.return_value = True

        # When/Then
        with pytest.raises(Exception, match="Task not completed"):
            self._retrieve_task_results(mock_system, agent_id, task_id)

    def test_retrieve_task_results_access_denied(self, mock_system):
        """Test AF009: Retrieve Task Results - access denied"""
        # Given
        task_id = "task-001"
        agent_id = "agent-002"
        mock_task = {"id": task_id, "status": "completed", "created_by": "agent-001"}
        mock_system.get_task.return_value = mock_task
        mock_system.validate_access.return_value = False

        # When/Then
        with pytest.raises(Exception, match="Access denied"):
            self._retrieve_task_results(mock_system, agent_id, task_id)

    def test_retrieve_task_results_not_found(self, mock_system):
        """Test AF009: Retrieve Task Results - results not found"""
        # Given
        task_id = "task-001"
        agent_id = "agent-001"
        mock_task = {"id": task_id, "status": "completed", "created_by": agent_id}
        mock_system.get_task.return_value = mock_task
        mock_system.validate_access.return_value = True
        mock_system.get_task_results.return_value = None

        # When/Then
        with pytest.raises(Exception, match="Results not found"):
            self._retrieve_task_results(mock_system, agent_id, task_id)

    def _check_task_status(self, system, agent_id, task_id):
        """Helper method to simulate task status checking"""
        task = system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if not system.validate_access(agent_id, task):
            raise Exception("Access denied")

        return {"success": True, "status": task["status"]}

    def _retrieve_task_results(self, system, agent_id, task_id):
        """Helper method to simulate task results retrieval"""
        task = system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if task["status"] != "completed":
            raise Exception("Task not completed")

        if not system.validate_access(agent_id, task):
            raise Exception("Access denied")

        results = system.get_task_results(task_id)
        if not results:
            raise Exception("Results not found")

        return {"success": True, "results": results}


class TestSystemMaintenance:
    """Tests for system maintenance atomic flows (AF010)"""

    @pytest.fixture
    def mock_system(self):
        system = Mock()
        system.scan_expired_locks = Mock()
        system.scan_inactive_agents = Mock()
        system.release_expired_locks = Mock()
        system.mark_agents_offline = Mock()
        system.log_cleanup_actions = Mock()
        return system

    def test_system_cleanup_success(self, mock_system):
        """Test AF010: System Cleanup - successful cleanup"""
        # Given
        expired_locks = ["task-001", "task-002"]
        inactive_agents = ["agent-003"]
        mock_system.scan_expired_locks.return_value = expired_locks
        mock_system.scan_inactive_agents.return_value = inactive_agents

        # When
        result = self._system_cleanup(mock_system)

        # Then
        assert result["success"] is True
        assert result["expired_locks_released"] == 2
        assert result["inactive_agents_marked"] == 1
        mock_system.scan_expired_locks.assert_called_once()
        mock_system.scan_inactive_agents.assert_called_once()
        mock_system.release_expired_locks.assert_called_once_with(expired_locks)
        mock_system.mark_agents_offline.assert_called_once_with(inactive_agents)
        mock_system.log_cleanup_actions.assert_called_once()

    def test_system_cleanup_database_error(self, mock_system):
        """Test AF010: System Cleanup - database error during scan"""
        # Given
        mock_system.scan_expired_locks.side_effect = Exception("Database error")

        # When/Then
        with pytest.raises(Exception, match="Database error"):
            self._system_cleanup(mock_system)

    def test_system_cleanup_lock_release_failure(self, mock_system):
        """Test AF010: System Cleanup - lock release failure"""
        # Given
        expired_locks = ["task-001"]
        inactive_agents = []
        mock_system.scan_expired_locks.return_value = expired_locks
        mock_system.scan_inactive_agents.return_value = inactive_agents
        mock_system.release_expired_locks.side_effect = Exception("Lock release failure")

        # When/Then
        with pytest.raises(Exception, match="Lock release failure"):
            self._system_cleanup(mock_system)

    def _system_cleanup(self, system):
        """Helper method to simulate system cleanup"""
        expired_locks = system.scan_expired_locks()
        inactive_agents = system.scan_inactive_agents()

        system.release_expired_locks(expired_locks)
        system.mark_agents_offline(inactive_agents)
        system.log_cleanup_actions()

        return {
            "success": True,
            "expired_locks_released": len(expired_locks),
            "inactive_agents_marked": len(inactive_agents)
        }


if __name__ == "__main__":
    pytest.main([__file__, "-v"])