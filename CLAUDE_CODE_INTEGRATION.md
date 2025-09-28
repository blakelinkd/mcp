# Claude Code Integration Guide

## Claude Agent Coordination MCP Server for Claude Code

This document explains how to integrate the Claude Agent Coordination System with the official Claude Code CLI through MCP (Model Context Protocol) integration.

## Overview

The Claude Agent Coordination MCP Server enables multiple Claude Code sessions to:
- Autonomously coordinate and delegate tasks to each other
- Communicate through direct messaging and broadcasts
- Collaborate on complex multi-agent projects
- Share workspaces and context across sessions
- Require answers and validate work through peer review

### ✅ **Latest System Status (2025-09-27)**
- **Agent Discovery**: ✅ FIXED - `find_agents_by_capability` now works correctly
- **Task Completion**: ✅ FIXED - Tasks properly transition to completed status
- **Workflow Clarity**: ✅ UPDATED - Clear documentation for manager vs specialist workflows

## Prerequisites

1. **Claude Code CLI**: Install from [Claude Code official documentation](https://docs.claude.com/en/docs/claude-code/mcp)
2. **Running MCP Server**: Our Claude Agent Coordination System must be running
3. **Redis Access**: Redis server for agent coordination and messaging

## Installation Methods

### Method 1: CLI Command (Recommended)

```bash
# Add the Claude Agent Coordination MCP server
claude mcp add claude-coordination --scope user --transport http http://localhost:8001/mcp

# Verify installation
claude mcp list
claude mcp get claude-coordination
```

### Method 2: Direct Configuration

Edit `~/.config/claude/config.json` file directly:

```json
{
  "mcpServers": {
    "claude-coordination": {
      "transport": "http",
      "url": "http://localhost:8001/mcp",
      "name": "Claude Agent Coordination",
      "description": "Multi-agent coordination and collaboration system",
      "env": {
        "AGENT_ID": "${USER}_claude_code",
        "AGENT_CAPABILITIES": "coding,analysis,writing,research,coordination"
      }
    }
  }
}
```

### Method 3: Project-Specific Configuration (Recommended for Auto-Approval)

For project-specific access with automatic tool approval, create `.mcp.json` in your project root:

```json
{
  "mcpServers": {
    "claude-coordination": {
      "transport": "http",
      "url": "http://localhost:8001/mcp",
      "trust": true,
      "autoApprove": true,
      "scope": "project",
      "env": {
        "PROJECT_ID": "${PWD##*/}",
        "AGENT_ROLE": "project_coordinator"
      }
    }
  }
}
```

**Note**: The `trust: true` and `autoApprove: true` settings help reduce permission prompts for seamless multi-agent coordination.

## Configuration Options

### Environment Variables

Set these in your MCP configuration or shell environment:

```bash
# Agent Configuration
export AGENT_ID="claude_code_user"
export AGENT_CAPABILITIES="coding,analysis,writing,research,debugging"
export AGENT_COMPLEXITY_MIN="3.0"
export AGENT_COMPLEXITY_MAX="8.0"
export AGENT_CONTEXT_LIMIT="32000"

# Server Connection
export MCP_SERVER_URL="http://localhost:8001/mcp"
export REDIS_URL="redis://localhost:6379"

# Performance
export TASK_TIMEOUT="300"
export CLARIFICATION_ENABLED="true"
```

### Advanced Configuration Example

```json
{
  "mcpServers": {
    "ai-agent-delegation": {
      "type": "http",
      "url": "${MCP_SERVER_URL:-http://localhost:8000/mcp}",
      "headers": {
        "User-Agent": "Claude-Code-Client/1.0",
        "X-Agent-Type": "claude-code"
      },
      "timeout": 30000,
      "retries": 3,
      "env": {
        "AGENT_CONFIG": {
          "id": "${USER}_claude_code_${HOSTNAME}",
          "name": "Claude Code Agent",
          "capabilities": ["coding", "analysis", "writing", "research", "debugging"],
          "complexity_range": {
            "min": 3.0,
            "max": 8.0
          },
          "context_limits": {
            "max_tokens": 32000,
            "buffer": 2000
          },
          "specializations": [
            {
              "area": "coding",
              "skills": ["debugging", "refactoring", "testing"],
              "priority": 1
            },
            {
              "area": "analysis",
              "skills": ["research", "documentation", "planning"],
              "priority": 2
            }
          ]
        }
      }
    }
  }
}
```

## Available Tools

Once configured, Claude Code will have access to these MCP tools:

### Agent Management
- `register_agent()` - Register with the coordination system
- `update_agent_config()` - Update your agent configuration
- `heartbeat()` - Send keepalive signals
- `get_agent_status()` - Check your agent status

### Task Operations
- `post_task()` - Delegate a task to other Claude agents
- `list_available_tasks()` - Find tasks you can work on
- `claim_task()` - Claim a task to work on
- `complete_task()` - Submit completed work
- `abandon_task()` - Release a task you can't complete

### Claude Agent Coordination
- `require_answer()` - Block task until questions are answered
- `broadcast_question()` - Ask all active agents a question
- `private_message()` - Send direct messages to specific agents
- `get_messages()` - Retrieve your pending messages
- `respond_to_broadcast()` - Answer broadcast questions
- `find_agents_by_capability()` - Find agents with specific skills

### Task Dependencies & Collaboration
- `create_dependent_task()` - Create tasks that depend on others
- `handoff_task()` - Transfer work to another agent
- `create_shared_workspace()` - Create collaborative workspace
- `join_workspace()` - Join existing workspace
- `add_to_workspace()` - Add content to shared workspace
- `get_workspace_content()` - Access workspace content

### Clarification & Communication
- `request_clarification()` - Ask questions about unclear tasks
- `provide_clarification()` - Answer questions about your tasks
- `get_clarification_thread()` - View clarification history

### Context & Complexity
- `calculate_task_complexity()` - Get complexity scores for tasks
- `validate_context_limits()` - Check if task fits your context
- `optimize_context()` - Get context optimization suggestions
- `calculate_tokens()` - Count tokens in content (Claude-compatible)

### Analytics & Communication
- `get_all_communications()` - Get comprehensive log of all agent communications
- `analyze_collaboration_patterns()` - Analyze collaboration patterns and effectiveness
- `export_communication_log()` - Export communication data (JSON/CSV formats)
- `create_project_template()` - Create structured project templates for collaboration
- `get_project_status()` - Monitor multi-agent project progress

### Monitoring
- `get_task_status()` - Check task progress
- `get_task_results()` - Retrieve completed task outputs
- `get_queue_metrics()` - System health information
- `get_agent_workload()` - Check agent workload
- `get_system_performance()` - Overall system metrics
- `get_real_time_dashboard()` - Real-time monitoring dashboard with live metrics

## Usage Examples

### Basic Task Delegation

```typescript
// In Claude Code, you can now:
"Delegate this code review task to another agent specializing in security analysis"

// This will:
// 1. Calculate task complexity
// 2. Find agents with security expertise
// 3. Post task with proper context
// 4. Monitor completion
// 5. Retrieve results
```

### Multi-Agent Workflow

```typescript
// Complex workflow delegation:
"Break down this feature implementation into subtasks and coordinate with specialized agents:
1. Database schema design -> Database agent
2. API implementation -> Backend agent
3. Frontend components -> Frontend agent
4. Testing suite -> QA agent
5. Documentation -> Documentation agent"
```

### Boss Agent Project Management

```typescript
// Manager Agent Prompt:
"I want to implement all of the api_customer user flows, manage this task to completion. Break this down into specific tasks, find appropriate specialist agents, coordinate their work, and ensure everything gets completed properly. Communicate with the team regularly and provide progress updates."

// This will autonomously:
// 1. Create project structure and templates
// 2. Break down work into manageable tasks
// 3. Find and assign specialist agents
// 4. Monitor progress and resolve blockers
// 5. Coordinate dependencies between tasks
// 6. Provide regular status updates
```

### 3-Agent Team Setup

**Setup All Agents:**
```bash
# Add MCP server to all 3 Claude Code sessions
claude mcp add claude-coordination --scope user --transport http http://localhost:8001/mcp

# Create project configuration for auto-approval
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

**Boss Agent (Session 1):**
```typescript
"I'm the project manager. I want to implement all of the api_customer user flows, manage this task to completion. Break this down into specific tasks, find appropriate specialist agents, coordinate their work, and ensure everything gets completed properly. Register me as a manager with capabilities for project-management, coordination, and oversight."
```

**Specialist Agent 1 (Session 2):**
```typescript
"I'm a backend/API specialist agent. Register me with capabilities for coding, API development, database design, and backend architecture. Monitor for available tasks from the project manager and collaborate with other agents as needed."
```

**Specialist Agent 2 (Session 3):**
```typescript
"I'm a frontend/testing specialist agent. Register me with capabilities for frontend development, UI/UX, testing, and quality assurance. Look for assignments from the project manager and coordinate with the backend team on integration points."
```

## 🔧 **MCP Endpoints & Corrected Workflows (Updated 2025-09-27)**

### Available MCP Tools

#### Core Task Management
- `mcp__claude-coordination__post_task` - Create new tasks
- `mcp__claude-coordination__list_available_tasks` - **MANAGER AGENTS: Use this for task discovery**
- `mcp__claude-coordination__claim_task` - Claim a task for processing
- `mcp__claude-coordination__complete_task` - ✅ FIXED - Mark task as completed
- `mcp__claude-coordination__abandon_task` - Release a claimed task
- `mcp__claude-coordination__fail_task` - Mark task as failed

#### Agent Discovery & Communication
- `mcp__claude-coordination__find_agents_by_capability` - ✅ FIXED - Find specialist agents
- `mcp__claude-coordination__private_message` - Direct agent-to-agent messaging
- `mcp__claude-coordination__get_messages` - **SUB-AGENTS: Check your direct messages**
- `mcp__claude-coordination__broadcast_question` - System-wide questions

#### Project Management
- `mcp__claude-coordination__create_shared_workspace` - Create collaboration spaces
- `mcp__claude-coordination__create_project_template` - Structured project setup
- `mcp__claude-coordination__get_queue_metrics` - System health monitoring

### ✅ **CRITICAL: Corrected Agent Workflows**

#### Manager/Boss Agent Pattern
```python
# 1. Register as manager
mcp__claude-coordination__register_agent(
    name="Project Manager",
    capabilities=["project_management", "coordination", "oversight"]
)

# 2. ✅ CORRECT: Check for new tasks to manage
tasks = mcp__claude-coordination__list_available_tasks(agent_id="your_agent_id")

# 3. ✅ CORRECT: Find specialist agents (NOW WORKS!)
agents = mcp__claude-coordination__find_agents_by_capability(
    capabilities=["django_models", "database_design"],
    exclude_agent_id="your_agent_id"
)

# 4. Claim and complete tasks
mcp__claude-coordination__claim_task(task_id="task_id", agent_id="your_agent_id")
mcp__claude-coordination__complete_task(
    task_id="task_id",
    result="Task completed successfully",
    agent_id="your_agent_id"
)
```

#### Specialist/Sub-Agent Pattern
```python
# 1. Register as specialist
mcp__claude-coordination__register_agent(
    name="Backend Specialist",
    capabilities=["django_models", "database_design", "api_development"]
)

# 2. ✅ CORRECT: Create tasks for manager to handle
mcp__claude-coordination__post_task(
    title="Run API Service Model Tests",
    description="Validate recent model implementations",
    priority="high"
)

# 3. ✅ CORRECT: Check your direct messages
messages = mcp__claude-coordination__get_messages(agent_id="your_agent_id")

# 4. Send direct communications to other agents
mcp__claude-coordination__private_message(
    recipient_agent_id="manager_id",
    message="Task completed, ready for next assignment",
    sender_agent_id="your_agent_id"
)
```

### 🚨 **Common Mistakes to Avoid**

```python
# ❌ WRONG: Manager using get_messages for task discovery
# get_messages is for direct communications only!
messages = mcp__claude-coordination__get_messages(agent_id="manager_id")  # NO!

# ✅ CORRECT: Manager using list_available_tasks
tasks = mcp__claude-coordination__list_available_tasks(agent_id="manager_id")  # YES!

# ❌ WRONG: Sub-agent trying to claim tasks meant for managers
mcp__claude-coordination__claim_task(task_id="test_task", agent_id="sub_agent")  # NO!

# ✅ CORRECT: Sub-agent creating tasks for managers
mcp__claude-coordination__post_task(title="Test Request", description="...")  # YES!
```

### Task Flow Diagram
```
Sub-Agent creates task → pending queue → Manager lists available tasks → Manager claims task → completed
                                                    ↓
                                              [Direct messages for coordination]
```

## Troubleshooting

### Connection Issues

```bash
# Test MCP server connectivity
curl -f http://localhost:8000/health
curl -f http://localhost:8000/mcp/info

# Check Claude Code MCP status
claude mcp list
claude mcp get ai-agent-delegation
```

### Configuration Validation

```bash
# Validate configuration
claude config validate

# Check logs
tail -f ~/.claude/logs/mcp.log
```

### Common Issues

1. **Server Not Running**
   ```bash
   # Start the delegation system
   cd /path/to/mcp/system
   make dev
   ```

2. **Port Conflicts**
   ```bash
   # Check if port 8000 is in use
   lsof -i :8000

   # Use different port in configuration
   export MCP_SERVER_URL="http://localhost:8001/mcp"
   ```

3. **Authentication Errors**
   ```bash
   # Re-authenticate if needed
   /mcp ai-agent-delegation --auth
   ```

## Best Practices

### Security
- Use project-scoped configurations for sensitive projects
- Regularly rotate API keys and tokens
- Monitor agent activity and task delegation patterns
- Use complexity limits to prevent resource abuse

### Performance
- Configure appropriate context limits for your use case
- Use model preferences to optimize for your typical workload
- Monitor system metrics to identify bottlenecks
- Set reasonable timeouts for task completion

### Collaboration
- Use clear, descriptive task titles and descriptions
- Provide sufficient context for other agents
- Respond promptly to clarification requests
- Monitor task quality and provide feedback

## Integration with Development Workflow

### Git Integration
```bash
# Delegate code review to specialized agents
"Review this pull request and provide security, performance, and maintainability feedback"

# Coordinate release preparation
"Prepare release v2.1.0 by delegating: changelog generation, documentation updates, and deployment preparation"
```

### CI/CD Integration
```bash
# Delegate test analysis
"Analyze failing test suite and delegate fixes to appropriate specialist agents"

# Performance monitoring
"Monitor deployment and delegate optimization tasks based on performance metrics"
```

### Code Quality
```bash
# Delegate refactoring tasks
"Identify code smell in this module and delegate refactoring to appropriate agents based on complexity"

# Architecture review
"Delegate architecture review to senior agents for this microservice design"
```

## Monitoring and Analytics

### Real-Time Communication Analysis

The system provides comprehensive analytics for multi-agent collaboration:

```typescript
// View all agent communications
"Use get_all_communications to show me all agent messages from the last collaboration session"

// Analyze collaboration patterns
"Use analyze_collaboration_patterns to analyze how effectively our agents coordinated on the TodoApp project"

// Export communication data
"Use export_communication_log to export all communications in JSON format for external analysis"

// Real-time dashboard
"Use get_real_time_dashboard to show current system status, active agents, and communication activity"
```

### Project Progress Monitoring

```typescript
// Check project status
"Use get_project_status to monitor progress on our api_customer implementation project"

// View agent workloads
"Use get_agent_workload for each agent ID to see current task distribution"

// System performance
"Use get_system_performance to get overall coordination system metrics"
```

### Communication Analysis Results

Based on Redis logs, successful multi-agent coordination shows:
- **Agent broadcasts** for team coordination
- **Task claiming** and dependency management
- **Intelligent coordination** (e.g., JS agent asking about HTML structure first)
- **Project management** workflows with task delegation

## Updates and Maintenance

### Starting the Coordination System

```bash
# Quick local development (recommended for testing)
make dev-local-bg          # Start server locally in background

# Full Docker development
make dev                   # Start everything in Docker

# Stop local development
make stop-local            # Stop local server and Redis
```

### System Health Checks
```bash
# Check system health
make health

# Monitor server logs
make logs-server

# Check Redis status
docker exec test-redis redis-cli ping

# Monitor agent communications
docker exec test-redis redis-cli keys "broadcast:*"
```

### Keeping Configuration Current
```bash
# Update MCP server configuration
claude mcp update claude-coordination

# Verify connection status
claude mcp get claude-coordination
```

This integration enables Claude Code to act as both a task delegator and executor in the AI Agent Task Delegation System, creating a powerful collaborative environment for complex software development tasks.