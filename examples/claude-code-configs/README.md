# Claude Code Configuration Examples

This directory contains various configuration examples for integrating the AI Agent Task Delegation System with Claude Code CLI.

## Quick Start

1. **Copy the appropriate configuration** to your Claude Code config location:
   ```bash
   # User-level configuration
   cp basic-config.json ~/.claude.json

   # Project-level configuration
   cp project-specific-config.json ./.mcp.json
   ```

2. **Start the delegation system**:
   ```bash
   cd /path/to/mcp/system
   make dev  # or make up-external-ollama
   ```

3. **Restart Claude Code** to load the new configuration

4. **Verify installation**:
   ```bash
   claude mcp list
   claude mcp get ai-agent-delegation
   ```

## Configuration Files

### `basic-config.json`
- **Use Case**: Simple setup for individual developers
- **Features**: Basic task delegation without custom settings
- **Best For**: Getting started, testing the integration

### `advanced-config.json`
- **Use Case**: Power users who want full control
- **Features**: Custom agent capabilities, model preferences, quality monitoring
- **Best For**: Experienced developers, complex workflows

### `external-ollama-config.json`
- **Use Case**: Using external Ollama server (e.g., 192.168.2.188:11434)
- **Features**: External server configuration, model routing
- **Best For**: Team setups with shared GPU resources

### `project-specific-config.json`
- **Use Case**: Team collaboration on specific projects
- **Features**: Project-scoped agents, team coordination, role specialization
- **Best For**: Software teams, collaborative development

### `development-config.json`
- **Use Case**: Local development and debugging
- **Features**: Fast lightweight models, debug logging, quick iteration
- **Best For**: Development phase, rapid prototyping

### `enterprise-config.json`
- **Use Case**: Enterprise deployments with security requirements
- **Features**: Security, compliance, audit logging, governance
- **Best For**: Corporate environments, regulated industries

## Environment Variables

Common environment variables used across configurations:

### Agent Configuration
```bash
export AGENT_ID="your_unique_agent_id"
export AGENT_CAPABILITIES="coding,analysis,writing,research,debugging"
export AGENT_COMPLEXITY_MIN="3.0"
export AGENT_COMPLEXITY_MAX="8.0"
export AGENT_CONTEXT_LIMIT="32000"
```

### Ollama Configuration
```bash
export OLLAMA_URL="http://192.168.2.188:11434"
export OLLAMA_HOST="192.168.2.188"
export OLLAMA_PORT="11434"
export MODEL_PREFERENCES="llama3.1:8b,codellama:7b,mistral:7b"
```

### System Configuration
```bash
export MCP_SERVER_URL="http://localhost:8000/mcp"
export DEBUG_MODE="false"
export LOG_LEVEL="INFO"
export CLARIFICATION_ENABLED="true"
export QUALITY_MONITORING="true"
```

## Customization Guide

### Adding Custom Capabilities
```json
{
  "env": {
    "AGENT_CAPABILITIES": "coding,analysis,writing,research,custom-domain",
    "CUSTOM_SPECIALIZATIONS": {
      "machine-learning": "codellama:7b",
      "data-analysis": "llama3.1:8b",
      "web-development": "codellama:7b"
    }
  }
}
```

### Model Selection Strategies
```json
{
  "env": {
    "MODEL_SELECTION_STRATEGY": "performance|context|capability",
    "FALLBACK_MODELS": "llama3.1:8b,mistral:7b",
    "AUTO_MODEL_SWITCHING": "true"
  }
}
```

### Performance Tuning
```json
{
  "env": {
    "TASK_TIMEOUT": "300",
    "MAX_CONCURRENT_TASKS": "3",
    "CONTEXT_BUFFER": "2000",
    "PERFORMANCE_MODE": "balanced|speed|quality"
  }
}
```

## CLI Commands

### Adding Configuration via CLI
```bash
# Basic setup
claude mcp add ai-agent-delegation --scope user \
  --transport http \
  --url http://localhost:8000/mcp

# With custom environment
claude mcp add ai-agent-delegation --scope project \
  --transport http \
  --url http://localhost:8000/mcp \
  --env AGENT_CAPABILITIES="coding,analysis" \
  --env MODEL_PREFERENCES="codellama:7b"
```

### Management Commands
```bash
# List configured MCP servers
claude mcp list

# Get server details
claude mcp get ai-agent-delegation

# Remove server
claude mcp remove ai-agent-delegation

# Test connection
claude mcp test ai-agent-delegation
```

## Troubleshooting

### Common Issues

1. **Connection Failed**
   ```bash
   # Check server status
   curl http://localhost:8000/health

   # Verify MCP endpoint
   curl http://localhost:8000/mcp/info
   ```

2. **Model Not Found**
   ```bash
   # Check available models
   curl http://192.168.2.188:11434/api/tags

   # Update model preferences
   export MODEL_PREFERENCES="available_model_1,available_model_2"
   ```

3. **Authentication Issues**
   ```bash
   # Check environment variables
   echo $ENTERPRISE_API_TOKEN

   # Re-authenticate
   /mcp ai-agent-delegation --auth
   ```

### Debug Configuration
```json
{
  "env": {
    "DEBUG_MODE": "true",
    "LOG_LEVEL": "DEBUG",
    "VERBOSE_LOGGING": "true"
  }
}
```

## Best Practices

### Security
- Use project-scoped configurations for sensitive work
- Rotate API tokens regularly
- Use environment variables for sensitive data
- Monitor agent activity logs

### Performance
- Choose appropriate model sizes for your tasks
- Set reasonable context limits
- Use complexity ranges to optimize task routing
- Monitor system resource usage

### Collaboration
- Use consistent agent IDs within teams
- Set up shared model preferences
- Configure appropriate specializations
- Use clear task descriptions and context

## Integration Examples

### Git Workflow Integration
```bash
# Pre-commit hooks
"Review this commit for security issues and delegate detailed analysis to security agents"

# Code review automation
"Delegate this PR review to appropriate specialist agents based on file types"
```

### CI/CD Integration
```bash
# Test failure analysis
"Analyze test failures and delegate fixes to appropriate agents"

# Deployment coordination
"Coordinate deployment tasks across infrastructure and application teams"
```

### Development Workflow
```bash
# Feature development
"Break down this feature into subtasks and coordinate implementation across agents"

# Bug triage
"Analyze this bug report and route to appropriate specialist agents"
```

Choose the configuration that best matches your use case and customize as needed!