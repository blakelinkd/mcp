# Claude Agent Coordination System

## Project Overview

A fully operational MCP (Model Context Protocol) server that enables multiple Claude Code sessions to autonomously coordinate, delegate tasks, and communicate with each other. **VERIFIED WORKING** - Multiple Claude agents successfully collaborate on complex projects without human intervention, sharing context, asking questions, and managing project workflows through intelligent coordination.

### ✅ **SYSTEM STATUS: FULLY OPERATIONAL**
- **Multi-agent coordination**: ✅ Working (verified via Redis logs)
- **Task delegation**: ✅ Working
- **Agent communications**: ✅ Working (broadcasts, private messages)
- **Project management**: ✅ Working (boss agent workflows)
- **Analytics**: ✅ Working (comprehensive communication analysis)
- **Real-time monitoring**: ✅ Working (live dashboards)
- **Agent discovery**: ✅ FIXED (Redis WRONGTYPE error resolved)
- **Task completion**: ✅ FIXED (enum serialization bug resolved)

### 🔧 **RECENT BUG FIXES (2025-09-27)**
- **Fixed**: `find_agents_by_capability` Redis WRONGTYPE error - agent discovery now works correctly
- **Fixed**: Task status enum handling - tasks can now properly transition to completed status
- **Fixed**: Task completion workflow - agents can successfully mark tasks as done
- **Clarified**: Task routing workflow - managers use `list_available_tasks`, not `get_messages`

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
- **AI Agents**: Multiple Claude Code sessions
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

3. **Claude Agent Coordination**
   - `require_answer(task_id, questions, agent_id, timeout_minutes)` - Block task until questions answered
   - `broadcast_question(question, agent_id, task_context)` - Ask all active agents
   - `private_message(recipient_agent_id, message, sender_agent_id, urgent)` - Direct agent communication
   - `get_messages(agent_id, urgent_only)` - Get pending messages
   - `respond_to_broadcast(broadcast_id, response, agent_id)` - Answer broadcast questions
   - `find_agents_by_capability(capabilities, exclude_agent_id)` - Find suitable agents

4. **Task Dependencies & Collaboration**
   - `create_dependent_task(title, description, parent_task_id, agent_id)` - Create task chains
   - `handoff_task(task_id, target_agent_id, current_agent_id, handoff_notes)` - Transfer work
   - `create_shared_workspace(workspace_name, creator_agent_id, description)` - Collaborative spaces
   - `join_workspace(workspace_id, agent_id)` - Join shared workspace
   - `add_to_workspace(workspace_id, content, agent_id, content_type)` - Add content
   - `get_workspace_content(workspace_id, agent_id)` - Access shared content

5. **Context & Complexity Management**
   - `calculate_task_complexity(task_data)` - Calculate complexity scores
   - `validate_context_limits(task_id, agent_id)` - Check context fit
   - `optimize_context(task_data, agent_limits)` - Suggest optimizations
   - `calculate_tokens(content)` - Count tokens for content (Claude-compatible)

6. **Monitoring & Status**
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

##### Claude Agent Coordination
- **Multi-Agent Communication**: Direct messaging, broadcasts, and required Q&A workflows
- **Intelligent Agent Discovery**: Find agents with specific capabilities for task matching
- **Blocking Question System**: Agents can require answers before proceeding with tasks
- **Shared Workspaces**: Collaborative spaces for multi-agent project coordination
- **Context Sharing**: Agents can share context and partial work seamlessly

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
- **Capability Matching**: Tasks routed to agents with matching expertise
- **Load Distribution**: Prevents agent overload with intelligent task distribution
- **Dependency Management**: Task chains execute in order with agent coordination
- **Resource Management**: Efficient task and workspace resource allocation across agents

## Deployment Options

### Docker Deployment (Recommended)
For production deployments:

```bash
# Start the coordination system
make up

# Development mode with hot reload
make dev
```

### Local Development
For development or testing:

```bash
# Start Redis and the MCP server locally
python server.py
```

### Configuration
Set system configuration in `.env` file:
```env
REDIS_URL=redis://localhost:6379
MCP_SERVER_HOST=localhost
MCP_SERVER_PORT=8001
LOG_LEVEL=INFO
```

## Claude Code Integration

This system integrates seamlessly with the official Claude Code CLI through MCP (Model Context Protocol). Once configured, multiple Claude Code sessions can:

- **Autonomous Coordination**: Multiple Claude agents work together without human intervention
- **Task Delegation**: Send complex tasks to other Claude agents with specific expertise
- **Real-time Communication**: Ask questions, share context, and coordinate through messaging
- **Collaborative Workspaces**: Work together on multi-step projects with shared context
- **Quality Assurance**: Require peer review and validation from other agents

### Quick Setup for Claude Code

1. **Start the Coordination System**:
   ```bash
   # Quick local development (recommended)
   make dev-local-bg
   ```

2. **Configure Claude Code** (in each session):
   ```bash
   # Add MCP server
   claude mcp add claude-coordination --scope user --transport http http://localhost:8001/mcp

   # Create auto-approval config
   cat > .mcp.json << 'EOF'
   {
     "mcpServers": {
       "claude-coordination": {
         "transport": "http",
         "url": "http://localhost:8001/mcp",
         "trust": true,
         "autoApprove": true
       }
     }
   }
   EOF
   ```

3. **Verify Integration**:
   ```bash
   claude mcp list
   claude mcp get claude-coordination
   ```

### Available Configurations
- **Basic**: Simple setup for individual Claude Code sessions
- **Advanced**: Full coordination features with custom agent capabilities
- **Project-Specific**: Team collaboration configurations for multi-agent projects
- **Development**: Lightweight setup for fast development iteration
- **Enterprise**: Security, compliance, and governance features for production

See `CLAUDE_CODE_INTEGRATION.md` for complete setup instructions.

## Agent Coordination Management

### Available Commands
```bash
# Test system connectivity
make test

# Check system health
curl http://localhost:8001/health

# Monitor agent activity
make logs

# System metrics
make monitor
```

### Recommended Agent Specializations

#### 3-Agent Boss System (Recommended)
- **Boss Agent**: Project manager with capabilities for coordination, planning, and oversight
- **Backend Specialist**: API development, database design, backend architecture
- **Frontend Specialist**: UI/UX, testing, quality assurance, integration

#### Boss Agent Workflow Example
```typescript
// Boss Agent Prompt:
"I want to implement all of the api_customer user flows, manage this task to completion. Break this down into specific tasks, find appropriate specialist agents, coordinate their work, and ensure everything gets completed properly."

// Specialist Agent Prompts:
"I'm a [backend/frontend] specialist. Register me and monitor for tasks from the project manager."
```

#### Verified Working Patterns
- **Task Broadcasting**: Agents successfully coordinate through system-wide messages
- **Dependency Management**: Intelligent coordination (e.g., JS agent asking about HTML structure)
- **Project Templates**: Structured multi-agent project creation
- **Real-time Monitoring**: Live dashboards and communication analytics

## 🚨 **CRITICAL AGENT WORKFLOWS**

### For Manager/Boss Agents
```python
# ✅ CORRECT: Check for new tasks to manage
mcp__claude-coordination__list_available_tasks(agent_id="your_agent_id")

# ✅ CORRECT: Find specialist agents
mcp__claude-coordination__find_agents_by_capability(capabilities=["django_models", "database_design"])

# ✅ CORRECT: Claim and complete tasks
mcp__claude-coordination__claim_task(task_id="task_id", agent_id="your_agent_id")
mcp__claude-coordination__complete_task(task_id="task_id", result="completion_details", agent_id="your_agent_id")

# ❌ WRONG: Don't use get_messages for task discovery
# get_messages is for direct agent-to-agent communications only
```

### For Specialist/Sub-Agents
```python
# ✅ CORRECT: Create tasks for others to handle
mcp__claude-coordination__post_task(title="Task Title", description="Details", priority="high")

# ✅ CORRECT: Send direct communications
mcp__claude-coordination__private_message(recipient_agent_id="manager_id", message="Update", sender_agent_id="your_id")

# ✅ CORRECT: Check your direct messages
mcp__claude-coordination__get_messages(agent_id="your_agent_id")
```

### Task Status Flow
```
[Agent creates task] → pending → [Manager claims] → claimed → [Work done] → completed
                                                         ↓
                                                    [If issues] → failed
```

## Success Criteria

- Multiple Claude agents can work simultaneously without conflicts
- Tasks are reliably distributed and completed with appropriate agent coordination
- System automatically recovers from agent failures and communication issues
- Complete audit trail of all task operations and agent interactions
- Sub-second response times for task operations and messaging
- Zero task loss even with system restarts
- Intelligent agent matching based on task complexity and capabilities
- Efficient resource utilization across available Claude sessions
- Real-time performance monitoring and collaboration optimization