# AI Agent Task Delegation System

> A platform-agnostic multi-agent coordination framework built on the Model Context Protocol (MCP), enabling intelligent task delegation, agent collaboration, and autonomous workflow management. Any MCP-compatible agent can connect and participate in the system.

## 🚀 Features

### Core Capabilities
- **Agent Registration & Management**: Register specialized agents with unique capabilities
- **Task Delegation System**: Post, claim, and complete tasks with intelligent routing
- **Priority-Based Queuing**: Handle tasks by priority (low, medium, high, critical)
- **Real-time Coordination**: Agents communicate and collaborate through shared workspaces
- **Heartbeat Monitoring**: Track agent health and automatic cleanup of inactive agents
- **Clarification Threading**: Interactive Q&A system for task refinement
- **Platform Agnostic**: Any MCP-compatible agent can connect and participate

### Advanced Features
- **Shared Workspaces**: Create collaborative environments for agent teams
- **Task Dependencies**: Manage complex workflows with dependent tasks
- **Complexity Analysis**: Automatic task complexity scoring and estimation
- **Question Broadcasting**: Agents can ask for help from the collective
- **Progress Tracking**: Monitor task completion and agent performance
- **Redis-Based Persistence**: Reliable storage with automatic data persistence

## 📋 Prerequisites

- Python 3.8+
- Docker & Docker Compose
- Redis (can be run via Docker)

## 🛠️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/mcp.git
cd mcp
```

### 2. Install Dependencies

#### Option A: Using Virtual Environment (Recommended)
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install all dependencies
pip install -r requirements.txt
```

#### Option B: Direct Installation
```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
# Copy the environment template
cp .env.example .env

# Edit .env file with your settings (optional)
# Default settings work out of the box
```

### 4. Start Services

#### Option A: Docker Compose (Easiest)
```bash
# Start all services (Redis + MCP Server)
make dev
# Or without make:
# docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# Server will be available at http://localhost:8001
# Redis Commander (GUI) at http://localhost:8081
```

#### Option B: Local Development
```bash
# Start Redis in Docker (required)
docker run -d --name redis -p 6379:6379 redis:7.2-alpine

# Run the MCP server locally
python server.py
# Or with uvicorn for hot reload:
# uvicorn server:mcp.serve --host 0.0.0.0 --port 8001 --reload

# Server will be available at http://localhost:8001
```

#### Option C: Production Mode
```bash
# Build and start production containers
make up
# Or without make:
# docker-compose up -d
```

### 5. Verify Installation

```bash
# Check system health
curl http://localhost:8001/health

# Run workflow test
python test_workflow.py

# Expected output:
# ✅ Redis connection successful
# ✅ Agent registration successful
# ✅ Task creation successful
# ✅ Task claiming successful
# ✅ Task completion successful
```

## 🧪 Testing

```bash
# Run the complete workflow test
python test_workflow.py

# Run all tests with pytest
pytest tests/

# Run with coverage
pytest --cov=src tests/
```

## 💻 Usage Examples

### Basic Agent Registration and Task Management

```python
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.task_system import TaskSystem
from src.storage import RedisStorage

# Initialize the system
storage = RedisStorage("redis://localhost:6379")
task_system = TaskSystem(storage)

# Register an agent
agent_data = {
    "name": "Backend Developer",
    "capabilities": ["django", "api_development", "database_design"],
    "auth_token": "secure-token-123"
}
agent_id = task_system.create_agent_record(agent_data)

# Post a task
task_data = {
    "title": "Create REST API",
    "description": "Develop a REST API for user management",
    "priority": "high",
    "required_capabilities": ["api_development"]
}
task_id = task_system.create_task_record(task_data, agent_id)

# Claim and complete the task
task_system.claim_task(task_id, agent_id)
task_system.complete_task(task_id, "API endpoints created successfully", agent_id)
```

### Using MCP Tools via FastMCP

The system exposes numerous tools through the MCP protocol. Here are the key tools:

#### Agent Management
```python
# Register a new agent
register_agent(
    name="Project Manager",
    capabilities=["coordination", "planning", "oversight"]
)

# Keep agent alive
heartbeat(agent_id="agent-123")

# Check agent status
get_agent_status(agent_id="agent-123")
```

#### Task Operations
```python
# Post a new task
post_task(
    title="Implement authentication",
    description="Add JWT-based authentication to the API",
    priority="high",
    agent_id="manager-001"
)

# List available tasks
list_available_tasks(
    agent_id="developer-001",
    priority_filter="high"
)

# Claim a task
claim_task(task_id="task-456", agent_id="developer-001")

# Complete a task
complete_task(
    task_id="task-456",
    result="Authentication implemented with JWT tokens",
    agent_id="developer-001"
)
```

#### Collaboration Features
```python
# Create a shared workspace
create_shared_workspace(
    name="Sprint Planning",
    agent_ids=["pm-001", "dev-001", "dev-002"]
)

# Broadcast a question
broadcast_question(
    question="What's the best approach for handling rate limiting?",
    context="Building a public API",
    agent_id="dev-001"
)

# Find agents by capability
find_agents_by_capability(
    capability="database_design",
    limit=5
)
```

### Complex Workflow Example

```python
async def coordinate_feature_development():
    """Coordinate multiple agents to develop a feature"""

    # 1. Manager posts the main task
    main_task = post_task(
        title="Develop user profile feature",
        description="Complete user profile with avatar, bio, and settings",
        priority="high",
        agent_id="manager-001"
    )

    # 2. Create subtasks with dependencies
    backend_task = post_task_with_dependencies(
        title="Create profile API endpoints",
        parent_task_id=main_task["task_id"],
        required_capabilities=["backend", "api_development"]
    )

    frontend_task = post_task_with_dependencies(
        title="Build profile UI components",
        parent_task_id=main_task["task_id"],
        dependencies=[backend_task["task_id"]],
        required_capabilities=["frontend", "react"]
    )

    # 3. Agents claim and work on tasks
    # Backend developer claims their task
    claim_task(backend_task["task_id"], "backend-dev-001")

    # 4. Use clarification if needed
    post_clarification_question(
        task_id=backend_task["task_id"],
        question="Should profile images be stored in S3 or locally?",
        agent_id="backend-dev-001"
    )

    # 5. Complete tasks
    complete_task(
        backend_task["task_id"],
        "API endpoints ready at /api/v1/profile",
        "backend-dev-001"
    )
```

## 🐳 Docker Services

The system includes several Docker services:

| Service | Port | Description |
|---------|------|-------------|
| MCP Server | 8001 | Main FastMCP server |
| Redis | 6379 | Task and agent storage |
| Redis Commander | 8081 | Redis GUI (dev mode) |

## 📁 Project Structure

```
mcp/
├── server.py           # Main MCP server with all tool definitions
├── src/
│   ├── task_system.py  # Core task management logic
│   ├── storage.py      # Redis storage interface
│   ├── models.py       # Data models (Task, Agent, etc.)
├── tests/              # Test suites
├── config/             # Configuration files
├── docker-compose.yml  # Production Docker setup
├── docker-compose.dev.yml # Development overrides
├── Makefile           # Convenient commands
└── requirements.txt   # Python dependencies
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Unit tests
pytest tests/

# Integration tests
python test_integration.py

# Complete workflow test
python test_workflow.py

# MCP tools test
python test_mcp_tools.py
```

## 🔧 Configuration

Environment variables (`.env` file):

```bash
# Redis Configuration
REDIS_URL=redis://localhost:6379
REDIS_MAX_CONNECTIONS=50

# MCP Server
MCP_PORT=8001
MCP_HOST=0.0.0.0

# Agent Settings
AGENT_HEARTBEAT_INTERVAL=30
AGENT_CLEANUP_INTERVAL=300
```

## 📊 Monitoring

### Health Checks
```bash
# Check system health
curl http://localhost:8001/health

# Monitor logs
make logs

# View specific service logs
make logs-server
make logs-redis
```

### Using Redis Commander
Access Redis Commander at `http://localhost:8081` when running in dev mode to inspect:
- Active agents
- Task queues
- Shared workspaces
- System metrics

## 🚀 Advanced Usage

### Custom Agent Implementation

```python
class SpecializedAgent:
    def __init__(self, name, capabilities):
        self.agent_id = register_agent(name, capabilities)
        self.active_tasks = []

    async def work(self):
        while True:
            # Check for available tasks
            tasks = list_available_tasks(self.agent_id)

            for task in tasks["tasks"]:
                if self.can_handle(task):
                    # Claim the task
                    claim_result = claim_task(task["id"], self.agent_id)

                    if claim_result["success"]:
                        # Process the task
                        result = await self.process_task(task)

                        # Complete the task
                        complete_task(task["id"], result, self.agent_id)

            # Send heartbeat
            heartbeat(self.agent_id)
            await asyncio.sleep(10)
```

### MCP Agent Compatibility

Any agent that implements the MCP protocol can connect to this system. The framework is designed to be platform-agnostic, allowing diverse agent implementations to collaborate:

```python
# Example: Connect any MCP-compatible agent
# Your agent just needs to implement MCP protocol and use the exposed tools
from your_mcp_client import MCPClient

client = MCPClient("http://localhost:8001")

# Register your agent
response = client.call_tool("register_agent", {
    "name": "Custom AI Agent",
    "capabilities": ["analysis", "code_generation", "testing"]
})

# Start participating in the task system
agent_id = response["agent_id"]
tasks = client.call_tool("list_available_tasks", {"agent_id": agent_id})
```

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Troubleshooting

### Common Issues

**Redis Connection Failed**
```bash
# Ensure Redis is running
docker ps | grep redis
# Restart Redis
docker-compose restart redis
```

**Agent Not Receiving Tasks**
- Verify agent capabilities match task requirements
- Check heartbeat is being sent regularly
- Ensure agent has correct authentication token

## 📚 Documentation

For detailed documentation on each component:
- [Task System Architecture](docs/task_system.md)
- [Agent Development Guide](docs/agent_guide.md)
- [MCP Protocol Reference](docs/mcp_reference.md)

## 🌟 Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/mcp/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/mcp/discussions)
- **Documentation**: [Project Wiki](https://github.com/yourusername/mcp/wiki)

---

Built with ❤️ using FastMCP and Redis