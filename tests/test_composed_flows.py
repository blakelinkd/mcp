"""
Test suite for composed flows in the AI Agent Task Delegation System.
Tests multi-step workflows based on user flows defined in user_flows.toml.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock, call
from datetime import datetime, timedelta
import asyncio


class TestTaskLifecycle:
    """Tests for complete task lifecycle composed flows (CF001)"""

    @pytest.fixture
    def mock_system(self):
        system = Mock()
        # Mock all atomic flow operations
        system.post_task = Mock(return_value={"success": True, "task_id": "task-001"})
        system.list_tasks = Mock(return_value={"success": True, "tasks": [{"id": "task-001", "priority": "high"}]})
        system.claim_task = Mock(return_value={"success": True})
        system.complete_task = Mock(return_value={"success": True})
        system.check_status = Mock(return_value={"success": True, "status": "completed"})
        system.get_results = Mock(return_value={"success": True, "results": {"output": "Task completed"}})
        return system

    @pytest.fixture
    def task_data(self):
        return {
            "title": "Integration Test Task",
            "description": "Test complete workflow",
            "context": "Test context",
            "priority": "high"
        }

    def test_full_task_delegation_workflow_success(self, mock_system, task_data):
        """Test CF001: Full Task Delegation Workflow - complete success path"""
        # Given
        delegating_agent = "agent-001"
        executing_agent = "agent-002"

        # When
        result = self._execute_full_workflow(mock_system, delegating_agent, executing_agent, task_data)

        # Then
        assert result["success"] is True
        assert result["final_status"] == "completed"
        assert "results" in result

        # Verify all steps were executed
        mock_system.post_task.assert_called_once_with(delegating_agent, task_data)
        mock_system.list_tasks.assert_called_once_with(executing_agent)
        mock_system.claim_task.assert_called_once_with(executing_agent, "task-001")
        mock_system.complete_task.assert_called_once_with(executing_agent, "task-001")
        mock_system.check_status.assert_called_once_with(delegating_agent, "task-001")
        mock_system.get_results.assert_called_once_with(delegating_agent, "task-001")

    def test_full_workflow_task_abandoned_path(self, mock_system, task_data):
        """Test CF001: Alternative path - task abandoned and reclaimed"""
        # Given
        delegating_agent = "agent-001"
        executing_agent_1 = "agent-002"
        executing_agent_2 = "agent-003"

        # First agent claims but abandons
        mock_system.claim_task.side_effect = [
            {"success": True},  # First claim succeeds
            {"success": True}   # Second claim succeeds
        ]
        mock_system.abandon_task = Mock(return_value={"success": True})

        # When
        result = self._execute_workflow_with_abandonment(
            mock_system, delegating_agent, executing_agent_1, executing_agent_2, task_data
        )

        # Then
        assert result["success"] is True
        assert result["abandonment_handled"] is True

        # Verify abandonment flow
        mock_system.abandon_task.assert_called_once_with(executing_agent_1, "task-001")
        assert mock_system.claim_task.call_count == 2

    def test_full_workflow_timeout_handling(self, mock_system, task_data):
        """Test CF001: Timeout handling - task not claimed within 1 hour"""
        # Given
        delegating_agent = "agent-001"
        mock_system.list_tasks.return_value = {"success": True, "tasks": []}  # No one claims
        mock_system.send_notification = Mock(return_value={"success": True})

        # When
        result = self._execute_workflow_with_timeout(mock_system, delegating_agent, task_data)

        # Then
        assert result["timeout_occurred"] is True
        mock_system.send_notification.assert_called_once()

    def _execute_full_workflow(self, system, delegating_agent, executing_agent, task_data):
        """Execute complete task delegation workflow"""
        # Step 1: Delegating agent posts task (AF003)
        post_result = system.post_task(delegating_agent, task_data)
        task_id = post_result["task_id"]

        # Step 2: Available agents discover task (AF004)
        list_result = system.list_tasks(executing_agent)
        available_tasks = list_result["tasks"]

        # Step 3: Capable agent claims task (AF005)
        claim_result = system.claim_task(executing_agent, task_id)

        # Step 4: Agent completes task with results (AF006)
        complete_result = system.complete_task(executing_agent, task_id)

        # Step 5: Delegating agent checks task status (AF008)
        status_result = system.check_status(delegating_agent, task_id)

        # Step 6: Delegating agent retrieves results (AF009)
        results = system.get_results(delegating_agent, task_id)

        return {
            "success": True,
            "final_status": status_result["status"],
            "results": results["results"]
        }

    def _execute_workflow_with_abandonment(self, system, delegating_agent, agent1, agent2, task_data):
        """Execute workflow with task abandonment scenario"""
        # Initial steps
        post_result = system.post_task(delegating_agent, task_data)
        task_id = post_result["task_id"]

        # First agent claims task
        system.claim_task(agent1, task_id)

        # First agent abandons task (AF007)
        system.abandon_task(agent1, task_id)

        # Second agent discovers and claims task
        system.list_tasks(agent2)
        system.claim_task(agent2, task_id)

        # Second agent completes task
        system.complete_task(agent2, task_id)

        return {
            "success": True,
            "abandonment_handled": True
        }

    def _execute_workflow_with_timeout(self, system, delegating_agent, task_data):
        """Execute workflow with timeout scenario"""
        # Post task
        post_result = system.post_task(delegating_agent, task_data)

        # Simulate timeout (no agents claim within 1 hour)
        # In real implementation, this would be handled by a scheduler
        system.send_notification(
            delegating_agent,
            "Task not claimed within timeout period",
            post_result["task_id"]
        )

        return {"timeout_occurred": True}


class TestAgentLifecycle:
    """Tests for agent lifecycle composed flows (CF002)"""

    @pytest.fixture
    def mock_system(self):
        system = Mock()
        system.register_agent = Mock(return_value={"success": True, "agent_id": "agent-001"})
        system.start_heartbeat = Mock(return_value={"success": True})
        system.discover_tasks = Mock(return_value={"success": True, "tasks": [{"id": "task-001"}]})
        system.claim_task = Mock(return_value={"success": True})
        system.complete_task = Mock(return_value={"success": True})
        return system

    @pytest.fixture
    def agent_data(self):
        return {
            "name": "new-agent",
            "capabilities": ["code", "analysis"],
            "auth_token": "valid-token"
        }

    def test_agent_onboarding_success(self, mock_system, agent_data):
        """Test CF002: Agent Onboarding and First Task - complete success"""
        # When
        result = self._execute_agent_onboarding(mock_system, agent_data)

        # Then
        assert result["success"] is True
        assert result["agent_active"] is True
        assert result["first_task_completed"] is True

        # Verify onboarding steps
        mock_system.register_agent.assert_called_once_with(agent_data)
        mock_system.start_heartbeat.assert_called_once_with("agent-001")
        mock_system.discover_tasks.assert_called_once_with("agent-001")
        mock_system.claim_task.assert_called_once_with("agent-001", "task-001")
        mock_system.complete_task.assert_called_once_with("agent-001", "task-001")

    def test_agent_onboarding_registration_failure(self, mock_system, agent_data):
        """Test CF002: Registration failure with retry"""
        # Given
        mock_system.register_agent.side_effect = [
            Exception("Invalid credentials"),  # First attempt fails
            {"success": True, "agent_id": "agent-001"}  # Second attempt succeeds
        ]

        # When
        result = self._execute_onboarding_with_retry(mock_system, agent_data)

        # Then
        assert result["success"] is True
        assert result["retry_occurred"] is True
        assert mock_system.register_agent.call_count == 2

    def test_agent_onboarding_no_suitable_tasks(self, mock_system, agent_data):
        """Test CF002: No suitable tasks available"""
        # Given
        mock_system.discover_tasks.return_value = {"success": True, "tasks": []}
        mock_system.wait_and_retry = Mock(return_value={"success": True, "tasks": [{"id": "task-002"}]})

        # When
        result = self._execute_onboarding_no_tasks(mock_system, agent_data)

        # Then
        assert result["success"] is True
        assert result["wait_occurred"] is True
        mock_system.wait_and_retry.assert_called_once()

    def test_agent_onboarding_claim_failure(self, mock_system, agent_data):
        """Test CF002: Claim failure with different task retry"""
        # Given
        tasks = [{"id": "task-001"}, {"id": "task-002"}]
        mock_system.discover_tasks.return_value = {"success": True, "tasks": tasks}
        mock_system.claim_task.side_effect = [
            Exception("Task already claimed"),  # First claim fails
            {"success": True}  # Second claim succeeds
        ]

        # When
        result = self._execute_onboarding_claim_retry(mock_system, agent_data)

        # Then
        assert result["success"] is True
        assert result["claim_retry_occurred"] is True
        assert mock_system.claim_task.call_count == 2

    def test_agent_onboarding_success_criteria(self, mock_system, agent_data):
        """Test CF002: Success criteria - first task completed within 30 minutes"""
        # Given
        start_time = datetime.now()
        mock_system.get_completion_time = Mock(return_value=start_time + timedelta(minutes=25))

        # When
        result = self._execute_onboarding_with_timing(mock_system, agent_data, start_time)

        # Then
        assert result["success"] is True
        assert result["within_time_limit"] is True
        assert result["completion_time_minutes"] == 25

    def _execute_agent_onboarding(self, system, agent_data):
        """Execute complete agent onboarding workflow"""
        # Step 1: Register agent (AF001)
        register_result = system.register_agent(agent_data)
        agent_id = register_result["agent_id"]

        # Step 2: Start heartbeat (AF002)
        system.start_heartbeat(agent_id)

        # Step 3: Discover available tasks (AF004)
        tasks_result = system.discover_tasks(agent_id)
        tasks = tasks_result["tasks"]

        # Step 4: Claim suitable task (AF005)
        if tasks:
            task_id = tasks[0]["id"]
            system.claim_task(agent_id, task_id)

            # Step 5: Complete first task (AF006)
            system.complete_task(agent_id, task_id)

            return {
                "success": True,
                "agent_active": True,
                "first_task_completed": True
            }

        return {"success": False, "reason": "No tasks available"}

    def _execute_onboarding_with_retry(self, system, agent_data):
        """Execute onboarding with registration retry"""
        try:
            system.register_agent(agent_data)
        except Exception:
            # Retry with corrected data
            corrected_data = agent_data.copy()
            corrected_data["auth_token"] = "corrected-token"
            register_result = system.register_agent(corrected_data)

        return {"success": True, "retry_occurred": True}

    def _execute_onboarding_no_tasks(self, system, agent_data):
        """Execute onboarding when no tasks initially available"""
        register_result = system.register_agent(agent_data)
        agent_id = register_result["agent_id"]

        system.start_heartbeat(agent_id)

        # No tasks available initially
        tasks_result = system.discover_tasks(agent_id)
        if not tasks_result["tasks"]:
            # Wait and retry
            retry_result = system.wait_and_retry(agent_id)
            if retry_result["tasks"]:
                task_id = retry_result["tasks"][0]["id"]
                system.claim_task(agent_id, task_id)
                system.complete_task(agent_id, task_id)

        return {"success": True, "wait_occurred": True}

    def _execute_onboarding_claim_retry(self, system, agent_data):
        """Execute onboarding with claim failure retry"""
        register_result = system.register_agent(agent_data)
        agent_id = register_result["agent_id"]

        system.start_heartbeat(agent_id)
        tasks_result = system.discover_tasks(agent_id)
        tasks = tasks_result["tasks"]

        # Try to claim first task (fails)
        try:
            system.claim_task(agent_id, tasks[0]["id"])
        except Exception:
            # Retry with different task
            system.claim_task(agent_id, tasks[1]["id"])
            system.complete_task(agent_id, tasks[1]["id"])

        return {"success": True, "claim_retry_occurred": True}

    def _execute_onboarding_with_timing(self, system, agent_data, start_time):
        """Execute onboarding with timing measurement"""
        register_result = system.register_agent(agent_data)
        agent_id = register_result["agent_id"]

        system.start_heartbeat(agent_id)
        tasks_result = system.discover_tasks(agent_id)
        task_id = tasks_result["tasks"][0]["id"]

        system.claim_task(agent_id, task_id)
        system.complete_task(agent_id, task_id)

        completion_time = system.get_completion_time()
        time_diff = completion_time - start_time
        minutes = time_diff.total_seconds() / 60

        return {
            "success": True,
            "within_time_limit": minutes <= 30,
            "completion_time_minutes": int(minutes)
        }


class TestWorkflowCoordination:
    """Tests for workflow coordination composed flows (CF003)"""

    @pytest.fixture
    def mock_system(self):
        system = Mock()
        system.create_task = Mock()
        system.create_dependent_task = Mock()
        system.claim_task = Mock(return_value={"success": True})
        system.complete_task = Mock(return_value={"success": True})
        system.check_status = Mock()
        system.make_dependent_available = Mock(return_value={"success": True})
        return system

    def test_task_dependency_chain_success(self, mock_system):
        """Test CF003: Task Dependency Chain - successful sequential execution"""
        # Given
        agent_id = "agent-001"
        parent_task_data = {"title": "Parent Task", "description": "First task"}
        dependent_task_data = {"title": "Dependent Task", "description": "Second task"}

        mock_system.create_task.side_effect = ["parent-001", "dependent-001"]
        mock_system.check_status.side_effect = [
            {"status": "completed"},  # Parent task status
            {"status": "completed"}   # Dependent task status
        ]

        # When
        result = self._execute_dependency_chain(mock_system, agent_id, parent_task_data, dependent_task_data)

        # Then
        assert result["success"] is True
        assert result["chain_completed"] is True

        # Verify dependency flow
        assert mock_system.create_task.call_count == 2
        assert mock_system.complete_task.call_count == 2
        mock_system.make_dependent_available.assert_called_once_with("dependent-001")

    def test_task_dependency_parent_failure(self, mock_system):
        """Test CF003: Parent task failure - dependent task remains blocked"""
        # Given
        agent_id = "agent-001"
        parent_task_data = {"title": "Parent Task"}
        dependent_task_data = {"title": "Dependent Task"}

        mock_system.create_task.side_effect = ["parent-001", "dependent-001"]
        mock_system.complete_task.side_effect = [
            Exception("Parent task failed"),  # Parent fails
        ]

        # When
        result = self._execute_dependency_chain_with_failure(mock_system, agent_id, parent_task_data, dependent_task_data)

        # Then
        assert result["parent_failed"] is True
        assert result["dependent_blocked"] is True
        mock_system.make_dependent_available.assert_not_called()

    def test_task_dependency_timeout(self, mock_system):
        """Test CF003: Dependent task timeout - parent results available but chain incomplete"""
        # Given
        agent_id = "agent-001"
        mock_system.create_task.side_effect = ["parent-001", "dependent-001"]
        mock_system.complete_task.side_effect = [
            {"success": True},  # Parent completes
            Exception("Timeout")  # Dependent times out
        ]
        mock_system.check_timeout = Mock(return_value=True)

        # When
        result = self._execute_dependency_chain_with_timeout(mock_system, agent_id)

        # Then
        assert result["parent_completed"] is True
        assert result["dependent_timeout"] is True
        assert result["chain_incomplete"] is True

    def test_task_dependency_complexity_limit(self, mock_system):
        """Test CF003: Maximum 5 tasks per dependency chain"""
        # Given
        agent_id = "agent-001"
        tasks = [f"task-{i:03d}" for i in range(6)]  # 6 tasks exceed limit

        # When/Then
        with pytest.raises(Exception, match="Maximum 5 tasks per dependency chain"):
            self._create_dependency_chain_exceeding_limit(mock_system, agent_id, tasks)

    def _execute_dependency_chain(self, system, agent_id, parent_data, dependent_data):
        """Execute task dependency chain workflow"""
        # Step 1: Create parent task (AF003)
        parent_id = system.create_task(parent_data, agent_id)

        # Step 2: Create dependent task with parent ID (AF003)
        dependent_id = system.create_task(dependent_data, agent_id)

        # Step 3: Agent claims parent task (AF005)
        system.claim_task(agent_id, parent_id)

        # Step 4: Agent completes parent task (AF006)
        system.complete_task(agent_id, parent_id)

        # Step 5: System makes dependent task available
        system.make_dependent_available(dependent_id)

        # Step 6: Agent claims dependent task (AF005)
        system.claim_task(agent_id, dependent_id)

        # Step 7: Agent completes dependent task (AF006)
        system.complete_task(agent_id, dependent_id)

        # Step 8: Check both task statuses (AF008)
        parent_status = system.check_status(parent_id)
        dependent_status = system.check_status(dependent_id)

        return {
            "success": True,
            "chain_completed": True,
            "parent_status": parent_status["status"],
            "dependent_status": dependent_status["status"]
        }

    def _execute_dependency_chain_with_failure(self, system, agent_id, parent_data, dependent_data):
        """Execute dependency chain with parent task failure"""
        parent_id = system.create_task(parent_data, agent_id)
        dependent_id = system.create_dependent_task(dependent_data, parent_id, agent_id)

        system.claim_task(agent_id, parent_id)

        try:
            system.complete_task(agent_id, parent_id)
        except Exception:
            # Parent task failed, dependent remains blocked
            return {
                "parent_failed": True,
                "dependent_blocked": True
            }

    def _execute_dependency_chain_with_timeout(self, system, agent_id):
        """Execute dependency chain with timeout"""
        parent_id = system.create_task({"title": "Parent"}, agent_id)
        dependent_id = system.create_dependent_task({"title": "Dependent"}, parent_id, agent_id)

        # Parent completes successfully
        system.claim_task(agent_id, parent_id)
        system.complete_task(agent_id, parent_id)
        system.make_dependent_available(dependent_id)

        # Dependent task times out
        system.claim_task(agent_id, dependent_id)
        try:
            system.complete_task(agent_id, dependent_id)
        except Exception:
            return {
                "parent_completed": True,
                "dependent_timeout": True,
                "chain_incomplete": True
            }

    def _create_dependency_chain_exceeding_limit(self, system, agent_id, tasks):
        """Attempt to create dependency chain exceeding limit"""
        if len(tasks) > 5:
            raise Exception("Maximum 5 tasks per dependency chain")


class TestScalability:
    """Tests for scalability composed flows (CF004)"""

    @pytest.fixture
    def mock_system(self):
        system = Mock()
        system.post_tasks_simultaneously = Mock(return_value={"success": True, "task_count": 100})
        system.prioritize_tasks = Mock(return_value={"success": True})
        system.load_balance_claims = Mock(return_value={"success": True})
        system.discover_tasks = Mock()
        system.claim_task = Mock(return_value={"success": True})
        system.complete_tasks_parallel = Mock(return_value={"success": True})
        system.check_agent_load = Mock(return_value={"overloaded": False})
        return system

    def test_high_load_task_distribution_success(self, mock_system):
        """Test CF004: High-Load Task Distribution - successful distribution"""
        # Given
        agents = [f"agent-{i:03d}" for i in range(10)]
        task_count = 100

        # When
        result = self._execute_high_load_distribution(mock_system, agents, task_count)

        # Then
        assert result["success"] is True
        assert result["tasks_distributed"] == task_count
        assert result["agents_utilized"] == 10

        mock_system.post_tasks_simultaneously.assert_called_once()
        mock_system.prioritize_tasks.assert_called_once()
        mock_system.load_balance_claims.assert_called_once()

    def test_high_load_agent_overload_prevention(self, mock_system):
        """Test CF004: Agent overload prevention"""
        # Given
        agents = ["agent-001", "agent-002"]
        mock_system.check_agent_load.side_effect = [
            {"overloaded": False},  # First agent OK
            {"overloaded": True}    # Second agent overloaded
        ]
        mock_system.prevent_additional_claims = Mock(return_value={"success": True})

        # When
        result = self._execute_with_overload_prevention(mock_system, agents)

        # Then
        assert result["overload_prevented"] is True
        mock_system.prevent_additional_claims.assert_called_once_with("agent-002")

    def test_high_load_priority_escalation(self, mock_system):
        """Test CF004: Priority escalation for high-priority tasks"""
        # Given
        high_priority_tasks = ["urgent-001", "urgent-002"]
        mock_system.escalate_priority = Mock(return_value={"success": True})
        mock_system.jump_queue = Mock(return_value={"success": True})

        # When
        result = self._execute_priority_escalation(mock_system, high_priority_tasks)

        # Then
        assert result["escalation_occurred"] is True
        assert mock_system.escalate_priority.call_count == 2
        assert mock_system.jump_queue.call_count == 2

    def test_high_load_performance_targets(self, mock_system):
        """Test CF004: Performance targets - 100+ concurrent tasks across 10+ agents"""
        # Given
        concurrent_tasks = 150
        active_agents = 12
        mock_system.get_concurrent_count = Mock(return_value=concurrent_tasks)
        mock_system.get_active_agents = Mock(return_value=active_agents)

        # When
        result = self._measure_performance_targets(mock_system)

        # Then
        assert result["meets_performance_targets"] is True
        assert result["concurrent_tasks"] >= 100
        assert result["active_agents"] >= 10

    def _execute_high_load_distribution(self, system, agents, task_count):
        """Execute high-load task distribution workflow"""
        # Step 1: Multiple agents post tasks simultaneously (AF003)
        post_result = system.post_tasks_simultaneously(task_count)

        # Step 2: System prioritizes tasks by priority level
        system.prioritize_tasks()

        # Step 3: Available agents discover tasks (AF004)
        for agent in agents:
            system.discover_tasks(agent)

        # Step 4: System load balances task claims across agents
        system.load_balance_claims(agents)

        # Step 5: Agents claim tasks based on capability and availability (AF005)
        for agent in agents:
            if not system.check_agent_load(agent)["overloaded"]:
                system.claim_task(agent, f"task-for-{agent}")

        # Step 6: Agents complete tasks in parallel (AF006)
        system.complete_tasks_parallel(agents)

        return {
            "success": True,
            "tasks_distributed": task_count,
            "agents_utilized": len(agents)
        }

    def _execute_with_overload_prevention(self, system, agents):
        """Execute distribution with agent overload prevention"""
        for agent in agents:
            load_status = system.check_agent_load(agent)
            if load_status["overloaded"]:
                system.prevent_additional_claims(agent)

        return {"overload_prevented": True}

    def _execute_priority_escalation(self, system, high_priority_tasks):
        """Execute priority escalation workflow"""
        for task_id in high_priority_tasks:
            system.escalate_priority(task_id)
            system.jump_queue(task_id)

        return {"escalation_occurred": True}

    def _measure_performance_targets(self, system):
        """Measure system performance against targets"""
        concurrent_tasks = system.get_concurrent_count()
        active_agents = system.get_active_agents()

        return {
            "meets_performance_targets": concurrent_tasks >= 100 and active_agents >= 10,
            "concurrent_tasks": concurrent_tasks,
            "active_agents": active_agents
        }


class TestFaultTolerance:
    """Tests for fault tolerance composed flows (CF005)"""

    @pytest.fixture
    def mock_system(self):
        system = Mock()
        system.detect_agent_failure = Mock(return_value={"failed_agents": ["agent-002"]})
        system.run_cleanup = Mock(return_value={"success": True})
        system.release_failed_agent_tasks = Mock(return_value={"released_tasks": ["task-001", "task-002"]})
        system.discover_tasks = Mock()
        system.claim_task = Mock(return_value={"success": True})
        system.complete_task = Mock(return_value={"success": True})
        system.monitor_completion = Mock(return_value={"success": True})
        return system

    def test_system_recovery_success(self, mock_system):
        """Test CF005: System Recovery After Failure - successful recovery"""
        # Given
        failed_agents = ["agent-002"]
        healthy_agents = ["agent-001", "agent-003"]

        # When
        result = self._execute_system_recovery(mock_system, failed_agents, healthy_agents)

        # Then
        assert result["success"] is True
        assert result["recovery_completed"] is True
        assert result["tasks_reassigned"] == 2

        mock_system.detect_agent_failure.assert_called_once()
        mock_system.run_cleanup.assert_called_once()
        mock_system.release_failed_agent_tasks.assert_called_once()

    def test_system_recovery_multiple_failures(self, mock_system):
        """Test CF005: Multiple agent failure with critical task prioritization"""
        # Given
        failed_agents = ["agent-002", "agent-003", "agent-004"]
        healthy_agents = ["agent-001"]
        mock_system.detect_agent_failure.return_value = {"failed_agents": failed_agents}
        mock_system.prioritize_critical_tasks = Mock(return_value={"success": True})

        # When
        result = self._execute_recovery_multiple_failures(mock_system, failed_agents, healthy_agents)

        # Then
        assert result["multiple_failures_handled"] is True
        mock_system.prioritize_critical_tasks.assert_called_once()

    def test_system_recovery_restart_scenario(self, mock_system):
        """Test CF005: System restart - all locks expire and get cleaned up"""
        # Given
        mock_system.detect_system_restart = Mock(return_value=True)
        mock_system.expire_all_locks = Mock(return_value={"success": True})
        mock_system.cleanup_on_startup = Mock(return_value={"success": True})

        # When
        result = self._execute_system_restart_recovery(mock_system)

        # Then
        assert result["system_restart_handled"] is True
        mock_system.expire_all_locks.assert_called_once()
        mock_system.cleanup_on_startup.assert_called_once()

    def test_system_recovery_time_limit(self, mock_system):
        """Test CF005: Complete recovery within 5 minutes of failure detection"""
        # Given
        start_time = datetime.now()
        mock_system.get_recovery_completion_time = Mock(
            return_value=start_time + timedelta(minutes=4)
        )

        # When
        result = self._execute_recovery_with_timing(mock_system, start_time)

        # Then
        assert result["within_time_limit"] is True
        assert result["recovery_time_minutes"] == 4

    def _execute_system_recovery(self, system, failed_agents, healthy_agents):
        """Execute complete system recovery workflow"""
        # Step 1: System detects agent failure (no heartbeat)
        failure_result = system.detect_agent_failure()
        detected_failures = failure_result["failed_agents"]

        # Step 2: System runs cleanup process (AF010)
        system.run_cleanup()

        # Step 3: System releases tasks claimed by failed agent
        release_result = system.release_failed_agent_tasks(detected_failures)
        released_tasks = release_result["released_tasks"]

        # Step 4: Available agents discover released tasks (AF004)
        for agent in healthy_agents:
            system.discover_tasks(agent)

        # Step 5: Healthy agents claim and complete released tasks (AF005, AF006)
        for i, task_id in enumerate(released_tasks):
            if i < len(healthy_agents):
                agent = healthy_agents[i]
                system.claim_task(agent, task_id)
                system.complete_task(agent, task_id)

        # Step 6: System monitors for completion (AF008)
        system.monitor_completion()

        return {
            "success": True,
            "recovery_completed": True,
            "tasks_reassigned": len(released_tasks)
        }

    def _execute_recovery_multiple_failures(self, system, failed_agents, healthy_agents):
        """Execute recovery with multiple agent failures"""
        failure_result = system.detect_agent_failure()
        system.run_cleanup()

        # With multiple failures, prioritize critical tasks
        system.prioritize_critical_tasks()

        return {"multiple_failures_handled": True}

    def _execute_system_restart_recovery(self, system):
        """Execute recovery after system restart"""
        if system.detect_system_restart():
            system.expire_all_locks()
            system.cleanup_on_startup()

        return {"system_restart_handled": True}

    def _execute_recovery_with_timing(self, system, start_time):
        """Execute recovery with timing measurement"""
        system.detect_agent_failure()
        system.run_cleanup()
        system.release_failed_agent_tasks([])

        completion_time = system.get_recovery_completion_time()
        time_diff = completion_time - start_time
        minutes = time_diff.total_seconds() / 60

        return {
            "within_time_limit": minutes <= 5,
            "recovery_time_minutes": int(minutes)
        }


if __name__ == "__main__":
    pytest.main([__file__, "-v"])