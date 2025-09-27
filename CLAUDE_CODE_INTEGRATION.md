# Claude Code Integration Guide

## AI Agent Task Delegation MCP Server for Claude Code

This document explains how to integrate the AI Agent Task Delegation System with the official Claude Code CLI through MCP (Model Context Protocol) integration.

## Overview

The AI Agent Task Delegation MCP Server enables Claude Code users to:
- Delegate tasks to other AI agents
- Access a pool of specialized Ollama models
- Manage complex multi-step workflows
- Collaborate with other agents through structured task queues
- Monitor and optimize task completion quality

## Prerequisites

1. **Claude Code CLI**: Install from [Claude Code official documentation](https://docs.claude.com/en/docs/claude-code/mcp)
2. **Running MCP Server**: Our AI Agent Task Delegation System must be running
3. **Ollama Access**: Either local or external Ollama server with models

## Installation Methods

### Method 1: CLI Command (Recommended)

```bash
# Add the AI Agent Task Delegation MCP server
claude mcp add ai-agent-delegation --scope user \
  --transport http \
  --url http://localhost:8001/mcp \
  --name "AI Agent Task Delegation"

# Verify installation
claude mcp list
claude mcp get ai-agent-delegation
```

### Method 2: Direct Configuration

Edit `~/.claude.json` file directly:

```json
{
  "mcpServers": {
    "ai-agent-delegation": {
      "type": "http",
      "url": "http://localhost:8001/mcp",
      "name": "AI Agent Task Delegation",
      "description": "Task delegation and AI agent coordination system",
      "env": {
        "AGENT_ID": "${USER}_claude_code",
        "AGENT_CAPABILITIES": "coding,analysis,writing,research",
        "MODEL_PREFERENCES": "llama3.1:8b,codellama:7b"
      }
    }
  }
}
```

### Method 3: Project-Specific Configuration

For project-specific access, create `.mcp.json` in your project root:

```json
{
  "mcpServers": {
    "ai-agent-delegation": {
      "type": "http",
      "url": "http://localhost:8001/mcp",
      "scope": "project",
      "env": {
        "PROJECT_ID": "${PWD##*/}",
        "COMPLEXITY_RANGE": "3.0-8.0"
      }
    }
  }
}
```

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
export OLLAMA_PREFERRED_MODELS="llama3.1:8b,codellama:7b,mistral:7b"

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
          "model_preferences": [
            {
              "model": "codellama:7b",
              "use_cases": ["coding", "debugging"],
              "priority": 1
            },
            {
              "model": "llama3.1:8b",
              "use_cases": ["analysis", "writing"],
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
- `register_agent()` - Register with the delegation system
- `update_agent_config()` - Update your agent configuration
- `heartbeat()` - Send keepalive signals
- `get_agent_status()` - Check your agent status

### Task Operations
- `post_task()` - Delegate a task to other agents
- `list_available_tasks()` - Find tasks you can work on
- `claim_task()` - Claim a task to work on
- `complete_task()` - Submit completed work
- `abandon_task()` - Release a task you can't complete

### Clarification & Communication
- `request_clarification()` - Ask questions about unclear tasks
- `provide_clarification()` - Answer questions about your tasks
- `get_clarification_thread()` - View clarification history

### Model Management
- `discover_models()` - List available Ollama models
- `get_model_info()` - Get detailed model information
- `select_optimal_model()` - Get model recommendation for task
- `get_model_performance()` - Check model performance metrics

### Context & Complexity
- `calculate_task_complexity()` - Get complexity scores for tasks
- `validate_context_limits()` - Check if task fits your context
- `optimize_context()` - Get context optimization suggestions
- `calculate_tokens()` - Count tokens in content

### Monitoring
- `get_task_status()` - Check task progress
- `get_task_results()` - Retrieve completed task outputs
- `get_queue_metrics()` - System health information
- `get_system_performance()` - Overall system metrics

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

### Model-Aware Task Assignment

```typescript
// Intelligent model selection:
"Analyze this large codebase for performance bottlenecks, using the most capable model available that can handle the full context"

// System will:
// 1. Calculate total token count
// 2. Find models with sufficient context
// 3. Select highest capability model
// 4. Execute analysis with proper model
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

Access system metrics through Claude Code:

```typescript
// Check your delegation patterns
"Show me my task delegation patterns and success rates over the last week"

// Monitor system health
"What's the current status of the agent delegation system and model availability?"

// Performance analysis
"Analyze the performance of tasks I've delegated and suggest optimizations"
```

## Updates and Maintenance

### Keeping Configuration Current
```bash
# Update to latest MCP server version
claude mcp update ai-agent-delegation

# Refresh model information
"Update available model list and refresh capabilities"
```

### System Health Checks
```bash
# Regular health check
make health

# Model performance check
make ollama-status

# Queue status
"Check current task queue status and agent availability"
```

This integration enables Claude Code to act as both a task delegator and executor in the AI Agent Task Delegation System, creating a powerful collaborative environment for complex software development tasks.