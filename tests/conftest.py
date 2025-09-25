"""
Pytest configuration and shared fixtures for the AI Agent Task Delegation System tests.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from datetime import datetime, timedelta
import json
import asyncio


@pytest.fixture
def sample_agent():
    """Sample agent data for testing"""
    return {
        "id": "agent-001",
        "name": "test-agent",
        "capabilities": ["code", "analysis", "text"],
        "auth_token": "valid-token-123",
        "status": "active",
        "complexity_range": {"min": 1.0, "max": 9.0},
        "context_limits": {"max_context": 4096, "buffer": 500}
    }


@pytest.fixture
def sample_task():
    """Sample task data for testing"""
    return {
        "id": "task-001",
        "title": "Sample Task",
        "description": "This is a sample task for testing",
        "context": "Additional context information",
        "priority": "medium",
        "status": "pending",
        "created_by": "agent-001",
        "created_at": datetime.now(),
        "complexity": {
            "cognitive": 6.5,
            "technical": 7.0,
            "context": 5.5,
            "time": 6.0,
            "overall": 6.25
        },
        "token_count": 1500
    }


@pytest.fixture
def sample_clarification():
    """Sample clarification data for testing"""
    return {
        "thread_id": "thread-001",
        "task_id": "task-001",
        "requesting_agent": "agent-002",
        "questions": [
            "What is the expected output format?",
            "Are there any specific requirements?",
            "What is the deadline for this task?"
        ],
        "responses": [
            "Output should be in JSON format",
            "Please follow the coding standards",
            "Task should be completed within 24 hours"
        ],
        "status": "resolved",
        "created_at": datetime.now()
    }


@pytest.fixture
def sample_ollama_model():
    """Sample Ollama model data for testing"""
    return {
        "name": "llama3.1:8b",
        "size": "4.7GB",
        "context_window": 128000,
        "actual_context": 120000,  # After system prompts
        "capabilities": ["text", "code", "reasoning"],
        "performance_metrics": {
            "load_time": 5.2,
            "first_response_time": 1.8,
            "throughput": 15.3,
            "efficiency": 0.87
        },
        "status": "ready"
    }


@pytest.fixture
def sample_docker_config():
    """Sample Docker configuration for testing"""
    return {
        "services": {
            "redis": {
                "image": "redis:7-alpine",
                "ports": ["6379:6379"],
                "volumes": ["redis_data:/data"],
                "command": "redis-server --appendonly yes"
            },
            "mcp_server": {
                "build": ".",
                "ports": ["8000:8000"],
                "depends_on": ["redis"],
                "environment": {
                    "REDIS_URL": "redis://redis:6379",
                    "LOG_LEVEL": "INFO"
                }
            }
        },
        "volumes": {
            "redis_data": {}
        },
        "networks": {
            "mcp_network": {
                "driver": "bridge"
            }
        }
    }


@pytest.fixture
def mock_redis():
    """Mock Redis client for testing"""
    redis_mock = Mock()
    redis_mock.ping.return_value = True
    redis_mock.get.return_value = None
    redis_mock.set.return_value = True
    redis_mock.delete.return_value = 1
    redis_mock.exists.return_value = False
    redis_mock.expire.return_value = True
    redis_mock.keys.return_value = []
    redis_mock.hget.return_value = None
    redis_mock.hset.return_value = 1
    redis_mock.hdel.return_value = 1
    redis_mock.hgetall.return_value = {}
    return redis_mock


@pytest.fixture
def mock_ollama_client():
    """Mock Ollama client for testing"""
    ollama_mock = Mock()
    ollama_mock.list.return_value = {
        "models": [
            {"name": "llama3.1:8b", "size": 4700000000},
            {"name": "codellama:13b", "size": 7300000000}
        ]
    }
    ollama_mock.show.return_value = {
        "details": {
            "format": "gguf",
            "family": "llama",
            "parameter_size": "8B",
            "quantization_level": "Q4_0"
        }
    }
    ollama_mock.pull.return_value = {"status": "success"}
    ollama_mock.generate.return_value = {
        "response": "Test response",
        "done": True,
        "total_duration": 2500000000,
        "prompt_eval_count": 100,
        "eval_count": 50
    }
    return ollama_mock


@pytest.fixture
def mock_docker_client():
    """Mock Docker client for testing"""
    docker_mock = Mock()

    # Mock containers
    container_mock = Mock()
    container_mock.id = "container-001"
    container_mock.name = "test_container"
    container_mock.status = "running"
    container_mock.attrs = {
        "State": {"Running": True, "Health": {"Status": "healthy"}}
    }

    docker_mock.containers.list.return_value = [container_mock]
    docker_mock.containers.get.return_value = container_mock
    docker_mock.containers.run.return_value = container_mock

    # Mock images
    image_mock = Mock()
    image_mock.id = "image-001"
    image_mock.tags = ["test:latest"]

    docker_mock.images.build.return_value = (image_mock, [])
    docker_mock.images.pull.return_value = image_mock
    docker_mock.images.get.return_value = image_mock

    # Mock networks
    network_mock = Mock()
    network_mock.id = "network-001"
    network_mock.name = "test_network"

    docker_mock.networks.create.return_value = network_mock
    docker_mock.networks.get.return_value = network_mock

    return docker_mock


@pytest.fixture
def mock_system_metrics():
    """Mock system metrics for testing"""
    return {
        "cpu_usage": 45.2,
        "memory_usage": 62.1,
        "disk_usage": 78.5,
        "network_io": {
            "bytes_sent": 1024000,
            "bytes_recv": 2048000
        },
        "active_connections": 25,
        "request_queue_size": 12,
        "response_times": {
            "avg": 250,
            "p95": 500,
            "p99": 750
        }
    }


@pytest.fixture
def mock_performance_metrics():
    """Mock performance metrics for testing"""
    return {
        "task_completion_rate": 0.95,
        "average_task_time": 180.5,
        "agent_efficiency": 0.87,
        "system_uptime": 99.8,
        "error_rate": 0.02,
        "throughput_per_hour": 450,
        "resource_utilization": {
            "cpu": 0.65,
            "memory": 0.72,
            "disk": 0.45
        }
    }


@pytest.fixture
def event_loop():
    """Create an event loop for async tests"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def async_mock_system():
    """Async mock system for testing async flows"""
    system = Mock()

    # Make all methods async
    system.register_agent = AsyncMock(return_value={"success": True, "agent_id": "agent-001"})
    system.post_task = AsyncMock(return_value={"success": True, "task_id": "task-001"})
    system.claim_task = AsyncMock(return_value={"success": True})
    system.complete_task = AsyncMock(return_value={"success": True})
    system.send_heartbeat = AsyncMock(return_value={"success": True})
    system.discover_tasks = AsyncMock(return_value={"success": True, "tasks": []})

    return system


@pytest.fixture
def sample_complexity_config():
    """Sample complexity configuration for testing"""
    return {
        "cognitive_weights": {
            "reasoning_depth": 0.3,
            "problem_solving": 0.25,
            "creativity": 0.2,
            "knowledge_breadth": 0.25
        },
        "technical_weights": {
            "domain_expertise": 0.4,
            "tool_proficiency": 0.3,
            "implementation_complexity": 0.3
        },
        "context_weights": {
            "information_density": 0.5,
            "background_knowledge": 0.3,
            "interdependencies": 0.2
        },
        "time_weights": {
            "research_time": 0.3,
            "execution_time": 0.4,
            "verification_time": 0.3
        },
        "complexity_ranges": {
            "trivial": {"min": 0.0, "max": 2.0},
            "simple": {"min": 2.0, "max": 4.0},
            "moderate": {"min": 4.0, "max": 6.0},
            "complex": {"min": 6.0, "max": 8.0},
            "expert": {"min": 8.0, "max": 10.0}
        }
    }


@pytest.fixture
def sample_context_optimization_config():
    """Sample context optimization configuration for testing"""
    return {
        "compression_strategies": [
            "remove_redundant_information",
            "summarize_background_context",
            "prioritize_essential_details"
        ],
        "chunking_strategies": [
            "semantic_chunking",
            "size_based_chunking",
            "dependency_aware_chunking"
        ],
        "context_buffers": {
            "system_prompt": 500,
            "task_overhead": 300,
            "response_buffer": 1000,
            "safety_margin": 200
        },
        "optimization_thresholds": {
            "warning_threshold": 0.8,
            "critical_threshold": 0.95,
            "max_utilization": 0.9
        }
    }


# Custom pytest markers
def pytest_configure(config):
    """Configure custom pytest markers"""
    config.addinivalue_line(
        "markers", "atomic_flow: mark test as testing atomic flow functionality"
    )
    config.addinivalue_line(
        "markers", "composed_flow: mark test as testing composed flow functionality"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "docker: mark test as Docker-related test"
    )
    config.addinivalue_line(
        "markers", "ollama: mark test as Ollama-related test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers", "unit: mark test as unit test"
    )


# Test data generators
def generate_test_agents(count=5):
    """Generate test agent data"""
    agents = []
    for i in range(count):
        agents.append({
            "id": f"agent-{i:03d}",
            "name": f"test-agent-{i}",
            "capabilities": ["code", "analysis"] if i % 2 == 0 else ["text", "reasoning"],
            "auth_token": f"token-{i:03d}",
            "status": "active",
            "complexity_range": {"min": float(i), "max": float(i + 5)}
        })
    return agents


def generate_test_tasks(count=10):
    """Generate test task data"""
    tasks = []
    priorities = ["low", "medium", "high", "urgent"]

    for i in range(count):
        tasks.append({
            "id": f"task-{i:03d}",
            "title": f"Test Task {i}",
            "description": f"Description for test task {i}",
            "priority": priorities[i % len(priorities)],
            "status": "pending",
            "created_by": f"agent-{(i % 3):03d}",
            "complexity": {"overall": float(i % 10)},
            "token_count": 1000 + (i * 100)
        })
    return tasks


# Helper functions for test assertions
def assert_valid_agent_data(agent_data):
    """Assert that agent data is valid"""
    required_fields = ["id", "name", "capabilities", "auth_token", "status"]
    for field in required_fields:
        assert field in agent_data, f"Missing required field: {field}"

    assert isinstance(agent_data["capabilities"], list), "Capabilities must be a list"
    assert len(agent_data["capabilities"]) > 0, "Agent must have at least one capability"
    assert agent_data["status"] in ["active", "inactive", "offline"], "Invalid agent status"


def assert_valid_task_data(task_data):
    """Assert that task data is valid"""
    required_fields = ["id", "title", "description", "status", "created_by"]
    for field in required_fields:
        assert field in task_data, f"Missing required field: {field}"

    assert task_data["status"] in ["pending", "claimed", "completed", "failed"], "Invalid task status"
    assert task_data.get("priority") in ["low", "medium", "high", "urgent"], "Invalid task priority"


def assert_valid_complexity_scores(complexity_data):
    """Assert that complexity scores are valid"""
    required_scores = ["cognitive", "technical", "context", "time", "overall"]
    for score_type in required_scores:
        assert score_type in complexity_data, f"Missing complexity score: {score_type}"
        score = complexity_data[score_type]
        assert 0.0 <= score <= 10.0, f"Invalid complexity score range: {score_type}={score}"


def assert_valid_performance_metrics(metrics):
    """Assert that performance metrics are valid"""
    required_metrics = ["efficiency", "throughput", "error_rate"]
    for metric in required_metrics:
        assert metric in metrics, f"Missing performance metric: {metric}"

    if "efficiency" in metrics:
        assert 0.0 <= metrics["efficiency"] <= 1.0, "Efficiency must be between 0 and 1"

    if "error_rate" in metrics:
        assert 0.0 <= metrics["error_rate"] <= 1.0, "Error rate must be between 0 and 1"