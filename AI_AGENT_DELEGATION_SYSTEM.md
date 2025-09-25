# AI Agent Task Delegation System

## Project Overview

An MCP (Model Context Protocol) server that enables AI agents to delegate tasks to each other through a Redis-backed message queue system. Agents can post tasks, claim work, complete assignments, and communicate results while ensuring mutual exclusion and reliable task handling.

## Documentation Structure

This project uses structured TOML files for detailed specifications:

- **User Stories**: See `user_stories.toml` for complete user story definitions with acceptance criteria
- **User Flows**: See `user_flows.toml` for atomic and composed flow specifications
- **Ollama Integration**: See `ollama_integration.toml` for model management and integration details
- **Claude Code Integration**: See `CLAUDE_CODE_INTEGRATION.md` for official Claude CLI setup
- **Configuration Examples**: See `examples/claude-code-configs/` for ready-to-use configurations

## Architecture Overview

### Technology Stack
- **MCP Server Framework**: FastMCP (Python)
- **Message Queue**: Redis with distributed locking
- **Protocol**: Model Context Protocol (MCP)
- **Authentication**: FastMCP OAuth integration
- **AI Models**: Ollama for local model management and inference
- **Containerization**: Docker and Docker Compose

### Core Components

#### Data Structures
```python
# Task Structure
task = {
    "id": "task_uuid",
    "title": "Brief task description",
    "description": "Detailed task explanation",
    "context": "All context needed to complete task",
    "priority": "high|medium|low",
    "created_by": "agent_id",
    "created_at": "timestamp",
    "status": "pending|claimed|completed|failed|waiting",
    "claimed_by": "agent_id",
    "claimed_at": "timestamp",
    "completed_at": "timestamp",
    "result": "completion result/output",
    "lock_expiry": "timestamp",
    "dependencies": ["parent_task_ids"]
}

# Agent Structure
agent = {
    "id": "agent_uuid",
    "name": "Agent Name",
    "capabilities": ["coding", "research", "analysis"],
    "status": "active|busy|offline",
    "last_seen": "timestamp",
    "current_tasks": ["task_ids"],
    "max_concurrent_tasks": 3
}
```

#### MCP Server API
The FastMCP server will expose these tools:

1. **Agent Management**
   - `register_agent(name, capabilities, model_preferences?)` - Register new agent
   - `heartbeat(agent_id)` - Keep agent alive
   - `get_agent_status(agent_id)` - Check agent status
   - `update_agent_config(agent_id, config)` - Update agent configuration

2. **Task Operations**
   - `post_task(title, description, context, priority, dependencies?, complexity?)` - Create task
   - `list_available_tasks(agent_id, filters?)` - Discover tasks
   - `claim_task(task_id, agent_id)` - Claim with locking
   - `complete_task(task_id, result)` - Mark complete
   - `abandon_task(task_id)` - Release task
   - `fail_task(task_id, error_details)` - Mark failed
   - `request_clarification(task_id, questions)` - Request task clarification
   - `provide_clarification(task_id, answers)` - Provide clarification

3. **Ollama Model Management**
   - `discover_models()` - List available Ollama models
   - `get_model_info(model_name)` - Get detailed model information
   - `initialize_model(model_name)` - Load and warm up model
   - `select_optimal_model(task_requirements)` - Auto-select best model
   - `download_model(model_name)` - Download new model
   - `get_model_performance(model_name?)` - Get performance metrics

4. **Context & Complexity Management**
   - `calculate_task_complexity(task_data)` - Calculate complexity scores
   - `validate_context_limits(task_id, agent_id)` - Check context fit
   - `optimize_context(task_data, agent_limits)` - Suggest optimizations
   - `calculate_tokens(content, model_name?)` - Count tokens for content

5. **Monitoring & Status**
   - `get_task_status(task_id)` - Check progress
   - `get_task_results(task_id)` - Retrieve output
   - `get_queue_metrics()` - System health
   - `get_agent_workload(agent_id)` - Load info
   - `get_system_performance()` - Overall system metrics

#### Mutual Exclusion Protocol
- **Redis Distributed Locks**: Each task claim creates a lock with TTL
- **Atomic Operations**: SETNX commands ensure single claimant
- **Auto-Cleanup**: Expired locks automatically release tasks
- **Heartbeat System**: Prevents premature lock expiry for active agents

#### Advanced Features

##### Ollama Integration
- **Model Discovery**: Automatic detection of available models with capabilities
- **Intelligent Selection**: AI-powered model selection based on task requirements
- **Performance Monitoring**: Real-time tracking of model performance and resource usage
- **Auto-scaling**: Dynamic model loading/unloading based on demand
- **Context Optimization**: Model-aware context management and optimization

##### Complexity Model
- **Multi-dimensional Scoring**: Cognitive, technical, context, and time complexity
- **Agent Matching**: Prevents overpowered agents from taking simple tasks
- **Learning System**: Improves complexity calculations based on outcomes
- **Buffer Management**: Configurable complexity ranges for optimal matching

##### Clarification System
- **Ordered Communication**: Structured threads for agent-to-agent clarification
- **Timeout Management**: Automatic escalation of unresolved clarifications
- **Context Preservation**: Complete communication history maintained
- **Smart Routing**: Clarifications routed to appropriate agents

##### Context Management
- **Token Counting**: Accurate token calculation using tiktoken
- **Limit Validation**: Pre-execution context limit checking
- **Optimization**: Intelligent context compression and chunking
- **Model Awareness**: Context limits adjusted per model capabilities

##### Quality Logging
- **Structured Logging**: JSON logs with correlation IDs
- **Performance Metrics**: Real-time dashboards and trend analysis
- **Error Detection**: Automated pattern recognition and alerting
- **Quality Assurance**: Comprehensive task outcome tracking

#### Priority & Load Balancing
- **Priority Queues**: High-priority tasks surface first
- **Capability Matching**: Tasks routed to capable agents with appropriate models
- **Load Distribution**: Prevents agent overload with intelligent task distribution
- **Dependency Management**: Task chains execute in order with model coordination
- **Resource Management**: Efficient model resource allocation across agents

## Deployment Options

### External Ollama Server (Recommended)
For production deployments where Ollama runs on a dedicated GPU server:

```bash
# Configure external Ollama server
export OLLAMA_URL=http://192.168.2.188:11434
export OLLAMA_HOST=192.168.2.188
export OLLAMA_PORT=11434

# Start system with external Ollama
make up-external-ollama

# Development with external Ollama
make dev
```

### Local Ollama Server
For development or testing with local Ollama instance:

```bash
# Start with local Ollama container
make up-local-ollama

# Development with local Ollama
make dev-local-ollama
```

### Configuration
Set Ollama connection details in `.env` file:
```env
OLLAMA_URL=http://192.168.2.188:11434
OLLAMA_HOST=192.168.2.188
OLLAMA_PORT=11434
OLLAMA_INTEGRATION_ENABLED=true
```

## Claude Code Integration

This system integrates seamlessly with the official Claude Code CLI through MCP (Model Context Protocol). Once configured, Claude Code users can:

- **Delegate Tasks**: Send complex tasks to specialized AI agents
- **Access Models**: Use any available Ollama model through intelligent selection
- **Collaborate**: Work with other agents on multi-step workflows
- **Monitor Quality**: Track task completion and performance metrics

### Quick Setup for Claude Code

1. **Configure Claude Code**:
   ```bash
   # Copy configuration
   cp examples/claude-code-configs/basic-config.json ~/.claude.json

   # Or use CLI
   claude mcp add ai-agent-delegation --transport http --url http://localhost:8000/mcp
   ```

2. **Start the System**:
   ```bash
   # With external Ollama (recommended)
   make dev

   # With local Ollama
   make dev-local-ollama
   ```

3. **Verify Integration**:
   ```bash
   claude mcp list
   claude mcp get ai-agent-delegation
   ```

### Available Configurations
- **Basic**: Simple setup for individual developers
- **Advanced**: Full features with custom model preferences
- **External Ollama**: For shared GPU servers (192.168.2.188:11434)
- **Project-Specific**: Team collaboration configurations
- **Development**: Lightweight models for fast iteration
- **Enterprise**: Security, compliance, and governance features

See `CLAUDE_CODE_INTEGRATION.md` for complete setup instructions.

## Model Management

### Available Commands
```bash
# Test external Ollama connectivity
make test-external-ollama

# Check Ollama status and models
make ollama-status

# Pull specific models (when using local Ollama)
make pull-model MODEL=llama3.1:8b
make pull-model MODEL=codellama:7b

# List available models
make list-models
```

### Recommended Models by Use Case
- **General Tasks**: `llama3.1:8b`, `mistral:7b`
- **Code Tasks**: `codellama:7b`, `deepseek-coder:6.7b`
- **Analysis**: `llama3.1:70b`, `mixtral:8x7b`
- **Lightweight**: `llama3.2:1b`, `phi3:3.8b`

## Success Criteria

- Multiple AI agents can work simultaneously without task conflicts
- Tasks are reliably distributed and completed with appropriate model selection
- System automatically recovers from agent and model failures
- Complete audit trail of all task operations and model usage
- Sub-second response times for task operations
- Zero task loss even with system restarts
- Intelligent model selection based on task complexity and requirements
- Efficient resource utilization across available models
- Real-time performance monitoring and optimization