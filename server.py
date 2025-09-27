#!/usr/bin/env python3
"""
Simple server entry point for AI Agent Task Delegation System.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from fastmcp import FastMCP
from typing import Dict, Any, List, Optional
from src.task_system import TaskSystem
from src.storage import RedisStorage
from src.models import Task, Agent, TaskPriority, ClarificationThread, OllamaModel, ComplexityScores
import uvicorn
import requests
import json
import tiktoken
from datetime import datetime

# Initialize storage and core systems
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
storage = RedisStorage(redis_url)
task_system = TaskSystem(storage)

# Initialize FastMCP server
mcp = FastMCP("AI Agent Task Delegation System")

# Test connection
@mcp.tool()
def health_check() -> Dict[str, Any]:
    """Check system health."""
    try:
        redis_health = storage.ping()
        return {
            "success": True,
            "redis": redis_health,
            "system": "operational"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

# Agent Management Tools
@mcp.tool()
def register_agent(
    name: str,
    capabilities: List[str],
    auth_token: str = "default-token"
) -> Dict[str, Any]:
    """Register a new agent with the system."""
    try:
        agent_data = {
            "name": name,
            "capabilities": capabilities,
            "auth_token": auth_token
        }

        task_system.validate_agent_data(agent_data)
        agent_id = task_system.create_agent_record(agent_data)

        return {"success": True, "agent_id": agent_id}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def heartbeat(agent_id: str) -> Dict[str, Any]:
    """Send heartbeat to keep agent alive."""
    try:
        if not task_system.agent_exists(agent_id):
            raise Exception("Agent not found")

        task_system.update_agent_timestamp(agent_id)
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}

# Task Management Tools
@mcp.tool()
def post_task(
    title: str,
    description: str,
    context: str = "",
    priority: str = "medium",
    agent_id: str = "system"
) -> Dict[str, Any]:
    """Post a new task to the system."""
    try:
        task_data = {
            "title": title,
            "description": description,
            "context": context,
            "priority": priority
        }

        task_system.validate_task_data(task_data)
        task_id = task_system.create_task(task_data, agent_id)
        task_system.add_to_queue(task_id)

        return {"success": True, "task_id": task_id}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def list_available_tasks(
    agent_id: str,
    priority_filter: Optional[str] = None
) -> Dict[str, Any]:
    """List available tasks for an agent."""
    try:
        filters = {}
        if priority_filter:
            filters["priority"] = priority_filter

        # Query pending tasks
        tasks = task_system.query_pending_tasks(filters)

        # Apply capability filtering for the agent
        tasks = task_system.apply_capability_filter(tasks, agent_id)

        # Sort by priority
        tasks = task_system.sort_by_priority(tasks)

        # Convert to dict format for JSON serialization
        task_dicts = [
            {
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "priority": task.priority,
                "created_by": task.created_by,
                "created_at": task.created_at.isoformat() if task.created_at else None
            }
            for task in tasks
        ]

        return {"success": True, "tasks": task_dicts}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def claim_task(task_id: str, agent_id: str) -> Dict[str, Any]:
    """Claim a task for processing."""
    try:
        # Check if agent exists
        if not task_system.agent_exists(agent_id):
            raise Exception("Agent not found")

        # Get task to verify it exists and is pending
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        if task.status.value != "pending":
            raise Exception(f"Task is not available (status: {task.status.value})")

        # Attempt to acquire lock
        if not task_system.acquire_lock(task_id, agent_id):
            raise Exception("Failed to claim task (may already be claimed)")

        # Update task status to claimed
        if not task_system.update_task_status(task_id, "claimed"):
            # Release lock if status update fails
            task_system.release_lock(task_id, agent_id)
            raise Exception("Failed to update task status")

        return {"success": True, "message": "Task claimed successfully"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def complete_task(task_id: str, result: str, agent_id: str = "system") -> Dict[str, Any]:
    """Mark a task as completed with results."""
    try:
        # Get task to verify ownership and status
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Check if agent has permission to complete this task
        if not task_system.validate_access(agent_id, task):
            raise Exception("No permission to complete this task")

        if task.status.value not in ["claimed", "in_progress"]:
            raise Exception(f"Task cannot be completed (status: {task.status.value})")

        # Store results
        results_data = {"result": result, "completed_by": agent_id}
        if not task_system.store_results(task_id, results_data):
            raise Exception("Failed to store task results")

        # Update task status to completed
        if not task_system.update_task_status(task_id, "completed"):
            raise Exception("Failed to update task status")

        # Release lock
        task_system.release_lock(task_id, agent_id)

        return {"success": True, "message": "Task completed successfully"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def abandon_task(task_id: str, agent_id: str) -> Dict[str, Any]:
    """Abandon a claimed task and return it to pending status."""
    try:
        # Get task to verify ownership and status
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Check if agent has permission to abandon this task
        if not task_system.validate_access(agent_id, task):
            raise Exception("No permission to abandon this task")

        if task.status.value not in ["claimed", "in_progress"]:
            raise Exception(f"Task cannot be abandoned (status: {task.status.value})")

        # Update task status back to pending
        if not task_system.update_task_status(task_id, "pending"):
            raise Exception("Failed to update task status")

        # Release lock
        if not task_system.release_lock(task_id, agent_id):
            raise Exception("Failed to release task lock")

        return {"success": True, "message": "Task abandoned and returned to queue"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def fail_task(task_id: str, error_details: str, agent_id: str = "system") -> Dict[str, Any]:
    """Mark a task as failed with error details."""
    try:
        # Get task to verify ownership and status
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Check if agent has permission to fail this task
        if not task_system.validate_access(agent_id, task):
            raise Exception("No permission to fail this task")

        if task.status.value not in ["claimed", "in_progress"]:
            raise Exception(f"Task cannot be failed (status: {task.status.value})")

        # Store error details
        error_data = {"error": error_details, "failed_by": agent_id}
        if not task_system.store_results(task_id, error_data):
            raise Exception("Failed to store error details")

        # Update task status to failed
        if not task_system.update_task_status(task_id, "failed"):
            raise Exception("Failed to update task status")

        # Release lock
        task_system.release_lock(task_id, agent_id)

        return {"success": True, "message": "Task marked as failed"}
    except Exception as e:
        return {"success": False, "error": str(e)}

# Agent Management Tools (additional)
@mcp.tool()
def get_agent_status(agent_id: str) -> Dict[str, Any]:
    """Get agent status information."""
    try:
        agent = storage.get_agent(agent_id)
        if not agent:
            raise Exception("Agent not found")

        # Get agent's current tasks (simplified)
        current_tasks = []  # In a real implementation, this would query tasks by agent

        return {
            "success": True,
            "agent": {
                "id": agent.id,
                "name": agent.name,
                "capabilities": agent.capabilities,
                "status": agent.status.value if agent.status else "unknown",
                "last_seen": agent.last_seen.isoformat() if agent.last_seen else None,
                "current_tasks": current_tasks
            }
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def update_agent_config(agent_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Update agent configuration."""
    try:
        if not task_system.agent_exists(agent_id):
            raise Exception("Agent not found")

        # In a real implementation, this would update the agent's configuration
        # For now, just validate the config structure
        if "capabilities" in config and not isinstance(config["capabilities"], list):
            raise Exception("Invalid capabilities format")

        # Update agent heartbeat as part of config update
        task_system.update_agent_timestamp(agent_id)

        return {"success": True, "message": "Agent configuration updated"}
    except Exception as e:
        return {"success": False, "error": str(e)}

# Clarification System Tools
@mcp.tool()
def request_clarification(task_id: str, questions: List[str], agent_id: str) -> Dict[str, Any]:
    """Request clarification about a task."""
    try:
        # Check if task exists
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Check if agent has permission to request clarification
        if not task_system.validate_access(agent_id, task):
            raise Exception("No permission to request clarification for this task")

        if not questions or len(questions) == 0:
            raise Exception("At least one question is required")

        # Create clarification thread
        import uuid
        thread_id = str(uuid.uuid4())[:8]

        clarification = ClarificationThread(
            thread_id=thread_id,
            task_id=task_id,
            requesting_agent=agent_id,
            questions=questions
        )

        # Store clarification thread (simplified storage)
        clarification_key = f"clarification:{thread_id}"
        clarification_data = clarification.model_dump_json()

        if not storage.redis.set(clarification_key, clarification_data):
            raise Exception("Failed to store clarification request")

        # Update task status to pending clarification
        if not task_system.update_task_status(task_id, "pending_clarification"):
            raise Exception("Failed to update task status")

        return {
            "success": True,
            "thread_id": thread_id,
            "message": "Clarification request created"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def provide_clarification(thread_id: str, answers: List[str], agent_id: str) -> Dict[str, Any]:
    """Provide answers to clarification questions."""
    try:
        # Get clarification thread
        clarification_key = f"clarification:{thread_id}"
        clarification_data = storage.redis.get(clarification_key)

        if not clarification_data:
            raise Exception("Clarification thread not found")

        import json
        clarification_dict = json.loads(clarification_data)
        clarification = ClarificationThread(**clarification_dict)

        # Check if task still exists
        task = task_system.get_task(clarification.task_id)
        if not task:
            raise Exception("Associated task not found")

        # Validate answers
        if not answers or len(answers) != len(clarification.questions):
            raise Exception(f"Must provide {len(clarification.questions)} answers")

        # Update clarification thread with responses
        clarification.responses = answers
        clarification.status = "resolved"

        # Store updated clarification
        updated_data = clarification.model_dump_json()
        if not storage.redis.set(clarification_key, updated_data):
            raise Exception("Failed to update clarification thread")

        # Update task status back to claimed (or pending if not claimed)
        new_status = "claimed" if task.claimed_by else "pending"
        if not task_system.update_task_status(clarification.task_id, new_status):
            raise Exception("Failed to update task status")

        return {
            "success": True,
            "message": "Clarification provided successfully"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_clarification_thread(thread_id: str) -> Dict[str, Any]:
    """Get clarification thread details."""
    try:
        clarification_key = f"clarification:{thread_id}"
        clarification_data = storage.redis.get(clarification_key)

        if not clarification_data:
            raise Exception("Clarification thread not found")

        import json
        clarification_dict = json.loads(clarification_data)

        return {
            "success": True,
            "clarification": clarification_dict
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

# Ollama Model Management Tools
@mcp.tool()
def discover_models() -> Dict[str, Any]:
    """Discover available Ollama models."""
    try:
        ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")

        # Get list of local models
        response = requests.get(f"{ollama_url}/api/tags", timeout=10)
        response.raise_for_status()

        ollama_data = response.json()
        models = []

        for model_data in ollama_data.get("models", []):
            model_info = {
                "name": model_data.get("name", "unknown"),
                "size": model_data.get("size", 0),
                "modified_at": model_data.get("modified_at", ""),
                "status": "available"
            }
            models.append(model_info)

        return {
            "success": True,
            "models": models,
            "ollama_url": ollama_url
        }
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Ollama connection failed: {str(e)}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_model_info(model_name: str) -> Dict[str, Any]:
    """Get detailed information about a specific model."""
    try:
        ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")

        # Get model information
        payload = {"name": model_name}
        response = requests.post(f"{ollama_url}/api/show", json=payload, timeout=15)
        response.raise_for_status()

        model_data = response.json()

        # Extract useful information
        model_info = {
            "name": model_name,
            "family": model_data.get("details", {}).get("family", "unknown"),
            "parameter_size": model_data.get("details", {}).get("parameter_size", "unknown"),
            "quantization": model_data.get("details", {}).get("quantization_level", "unknown"),
            "context_length": model_data.get("details", {}).get("context_length", 2048),
            "license": model_data.get("license", "unknown"),
            "modelfile": model_data.get("modelfile", ""),
            "template": model_data.get("template", ""),
            "system": model_data.get("system", "")
        }

        return {
            "success": True,
            "model": model_info
        }
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Ollama connection failed: {str(e)}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def initialize_model(model_name: str) -> Dict[str, Any]:
    """Initialize and warm up a model."""
    try:
        ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")

        # Send a simple prompt to warm up the model
        payload = {
            "model": model_name,
            "prompt": "Hello",
            "stream": False,
            "options": {
                "num_predict": 1
            }
        }

        response = requests.post(f"{ollama_url}/api/generate", json=payload, timeout=30)
        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "message": f"Model {model_name} initialized successfully",
            "load_duration": result.get("load_duration", 0),
            "prompt_eval_duration": result.get("prompt_eval_duration", 0),
            "eval_duration": result.get("eval_duration", 0)
        }
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Ollama connection failed: {str(e)}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def select_optimal_model(task_requirements: Dict[str, Any]) -> Dict[str, Any]:
    """Select the optimal model based on task requirements."""
    try:
        # Get all available models
        models_result = discover_models()
        if not models_result["success"]:
            return models_result

        models = models_result["models"]
        if not models:
            return {"success": False, "error": "No models available"}

        # Simple model selection logic based on task requirements
        task_type = task_requirements.get("type", "general")
        complexity = task_requirements.get("complexity", 5.0)
        context_needed = task_requirements.get("context_tokens", 2048)

        # Model preference mapping
        model_preferences = {
            "coding": ["codellama", "deepseek-coder", "llama"],
            "analysis": ["llama", "mistral", "mixtral"],
            "general": ["llama", "mistral", "phi"],
            "lightweight": ["phi", "llama3.2", "tinyllama"]
        }

        preferred_families = model_preferences.get(task_type, ["llama"])

        # Score models based on preferences and requirements
        scored_models = []
        for model in models:
            score = 0
            model_name = model["name"].lower()

            # Prefer models that match task type
            for family in preferred_families:
                if family in model_name:
                    score += 10
                    break

            # Prefer larger models for complex tasks
            if complexity > 7.0:
                if any(size in model_name for size in ["70b", "34b", "13b"]):
                    score += 5
            elif complexity < 3.0:
                if any(size in model_name for size in ["1b", "3b", "7b"]):
                    score += 5

            scored_models.append((model, score))

        # Sort by score and return the best model
        scored_models.sort(key=lambda x: x[1], reverse=True)
        best_model = scored_models[0][0] if scored_models else models[0]

        return {
            "success": True,
            "selected_model": best_model,
            "reasoning": f"Selected based on task type '{task_type}' and complexity {complexity}"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def download_model(model_name: str) -> Dict[str, Any]:
    """Download a new model from Ollama registry."""
    try:
        ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")

        # Initiate model pull
        payload = {"name": model_name}
        response = requests.post(f"{ollama_url}/api/pull", json=payload, timeout=5)
        response.raise_for_status()

        return {
            "success": True,
            "message": f"Model download initiated for {model_name}",
            "note": "Download is running in background. Use get_model_info to check status."
        }
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Ollama connection failed: {str(e)}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_model_performance(model_name: Optional[str] = None) -> Dict[str, Any]:
    """Get performance metrics for models."""
    try:
        ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")

        if model_name:
            # Test specific model performance
            payload = {
                "model": model_name,
                "prompt": "Calculate 2+2 and explain briefly.",
                "stream": False
            }

            import time
            start_time = time.time()
            response = requests.post(f"{ollama_url}/api/generate", json=payload, timeout=30)
            response.raise_for_status()
            end_time = time.time()

            result = response.json()

            performance = {
                "model_name": model_name,
                "response_time_seconds": end_time - start_time,
                "load_duration_ms": result.get("load_duration", 0) / 1000000,
                "prompt_eval_duration_ms": result.get("prompt_eval_duration", 0) / 1000000,
                "eval_duration_ms": result.get("eval_duration", 0) / 1000000,
                "total_duration_ms": result.get("total_duration", 0) / 1000000,
                "prompt_eval_count": result.get("prompt_eval_count", 0),
                "eval_count": result.get("eval_count", 0),
                "tokens_per_second": result.get("eval_count", 0) / max(result.get("eval_duration", 1) / 1000000000, 0.001)
            }

            return {
                "success": True,
                "performance": performance
            }
        else:
            # Return cached performance data for all models
            return {
                "success": True,
                "message": "Specify model_name for live performance testing",
                "available_models": discover_models().get("models", [])
            }
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Ollama connection failed: {str(e)}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

# Context & Complexity Management Tools
@mcp.tool()
def calculate_task_complexity(task_data: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate complexity scores for a task."""
    try:
        title = task_data.get("title", "")
        description = task_data.get("description", "")
        context = task_data.get("context", "")

        # Simple complexity calculation based on content analysis
        # Cognitive complexity (thinking/reasoning required)
        cognitive_indicators = ["analyze", "design", "architect", "strategy", "complex", "algorithm", "solve"]
        cognitive_score = min(10.0, sum(2.0 for word in cognitive_indicators if word.lower() in (title + " " + description).lower()))

        # Technical complexity (technical skills required)
        technical_indicators = ["code", "implement", "debug", "deploy", "database", "api", "system", "performance"]
        technical_score = min(10.0, sum(1.5 for word in technical_indicators if word.lower() in (title + " " + description).lower()))

        # Context complexity (amount of information to process)
        total_text = title + " " + description + " " + context
        word_count = len(total_text.split())
        context_score = min(10.0, word_count / 100)  # 1000 words = 10 complexity

        # Time complexity (estimated effort)
        time_indicators = {
            "quick": 1.0, "simple": 1.5, "basic": 2.0,
            "medium": 5.0, "complex": 7.0, "advanced": 8.0,
            "comprehensive": 9.0, "complete": 9.5
        }
        time_score = 5.0  # default
        for indicator, score in time_indicators.items():
            if indicator in (title + " " + description).lower():
                time_score = score
                break

        # Overall complexity (weighted average)
        overall_score = (cognitive_score * 0.3 + technical_score * 0.3 +
                        context_score * 0.2 + time_score * 0.2)

        complexity = ComplexityScores(
            cognitive=cognitive_score,
            technical=technical_score,
            context=context_score,
            time=time_score,
            overall=overall_score
        )

        return {
            "success": True,
            "complexity": complexity.model_dump(),
            "analysis": {
                "cognitive_indicators_found": [word for word in cognitive_indicators if word.lower() in (title + " " + description).lower()],
                "technical_indicators_found": [word for word in technical_indicators if word.lower() in (title + " " + description).lower()],
                "word_count": word_count
            }
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def validate_context_limits(task_id: str, agent_id: str) -> Dict[str, Any]:
    """Check if task context fits within agent's limits."""
    try:
        # Get task
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Get agent
        agent = storage.get_agent(agent_id)
        if not agent:
            raise Exception("Agent not found")

        # Calculate total context size
        total_context = task.title + " " + task.description + " " + task.context

        # Get token count
        token_count_result = calculate_tokens(total_context)
        if not token_count_result["success"]:
            raise Exception("Failed to calculate tokens")

        token_count = token_count_result["token_count"]

        # Get agent's context limits
        context_limits = agent.context_limits or {"max_tokens": 4096, "buffer": 512}
        max_tokens = context_limits.get("max_tokens", 4096)
        buffer = context_limits.get("buffer", 512)

        available_tokens = max_tokens - buffer
        fits = token_count <= available_tokens

        return {
            "success": True,
            "fits": fits,
            "analysis": {
                "token_count": token_count,
                "max_tokens": max_tokens,
                "buffer": buffer,
                "available_tokens": available_tokens,
                "usage_percentage": (token_count / available_tokens) * 100 if available_tokens > 0 else 100
            }
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def optimize_context(task_data: Dict[str, Any], agent_limits: Dict[str, Any]) -> Dict[str, Any]:
    """Suggest context optimizations for better fit."""
    try:
        title = task_data.get("title", "")
        description = task_data.get("description", "")
        context = task_data.get("context", "")

        max_tokens = agent_limits.get("max_tokens", 4096)
        buffer = agent_limits.get("buffer", 512)
        target_tokens = max_tokens - buffer

        # Calculate current token usage
        total_text = title + " " + description + " " + context
        current_tokens_result = calculate_tokens(total_text)
        if not current_tokens_result["success"]:
            raise Exception("Failed to calculate current tokens")

        current_tokens = current_tokens_result["token_count"]

        suggestions = []

        if current_tokens > target_tokens:
            # Suggest optimizations
            excess_tokens = current_tokens - target_tokens

            # Context trimming suggestions
            context_tokens = calculate_tokens(context)["token_count"] if context else 0
            if context_tokens > excess_tokens:
                suggestions.append({
                    "type": "trim_context",
                    "description": f"Reduce context by ~{excess_tokens} tokens",
                    "current_context_tokens": context_tokens,
                    "suggested_max_tokens": context_tokens - excess_tokens
                })

            # Chunking suggestion
            if excess_tokens > target_tokens * 0.5:
                suggestions.append({
                    "type": "chunk_task",
                    "description": "Split task into smaller chunks",
                    "suggested_chunks": max(2, int(current_tokens / target_tokens) + 1)
                })

            # Summary suggestion
            if len(description) > 500:
                suggestions.append({
                    "type": "summarize_description",
                    "description": "Summarize the task description",
                    "current_length": len(description)
                })

        return {
            "success": True,
            "needs_optimization": current_tokens > target_tokens,
            "current_tokens": current_tokens,
            "target_tokens": target_tokens,
            "excess_tokens": max(0, current_tokens - target_tokens),
            "suggestions": suggestions
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def calculate_tokens(content: str, model_name: Optional[str] = None) -> Dict[str, Any]:
    """Count tokens in content using tiktoken."""
    try:
        # Default to GPT-4 encoding if no model specified
        if model_name and "gpt" in model_name.lower():
            encoding = tiktoken.encoding_for_model(model_name)
        else:
            # Use cl100k_base for general text (similar to GPT-4)
            encoding = tiktoken.get_encoding("cl100k_base")

        tokens = encoding.encode(content)
        token_count = len(tokens)

        # Estimate for different model types if specified
        estimates = {}
        if model_name:
            if "llama" in model_name.lower():
                # LLaMA typically has slightly different tokenization
                estimates["llama_estimate"] = int(token_count * 1.1)
            elif "mistral" in model_name.lower():
                estimates["mistral_estimate"] = int(token_count * 1.05)

        return {
            "success": True,
            "token_count": token_count,
            "character_count": len(content),
            "word_count": len(content.split()),
            "encoding_used": encoding.name,
            "model_estimates": estimates
        }
    except Exception as e:
        # Fallback to simple estimation
        word_count = len(content.split())
        estimated_tokens = int(word_count * 1.3)  # Rough estimate: 1.3 tokens per word

        return {
            "success": True,
            "token_count": estimated_tokens,
            "character_count": len(content),
            "word_count": word_count,
            "encoding_used": "estimated",
            "note": "Used fallback estimation method"
        }

# Monitoring & Status Tools
@mcp.tool()
def get_task_status(task_id: str) -> Dict[str, Any]:
    """Get detailed task status and progress."""
    try:
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Get additional status information
        lock_owner = storage.check_lock_owner(task_id) if task.status.value in ["claimed", "in_progress"] else None

        task_info = {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status.value,
            "priority": task.priority.value,
            "created_by": task.created_by,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "claimed_by": task.claimed_by,
            "claimed_at": task.claimed_at.isoformat() if task.claimed_at else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "lock_owner": lock_owner,
            "has_result": task.result is not None,
            "complexity": task.complexity.model_dump() if task.complexity else None,
            "token_count": task.token_count
        }

        return {
            "success": True,
            "task": task_info
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_task_results(task_id: str, agent_id: str = "system") -> Dict[str, Any]:
    """Retrieve task completion results."""
    try:
        task = task_system.get_task(task_id)
        if not task:
            raise Exception("Task not found")

        # Check if agent has permission to view results
        if not task_system.validate_access(agent_id, task) and agent_id != "system":
            raise Exception("No permission to view task results")

        if task.status.value != "completed":
            return {
                "success": False,
                "error": f"Task is not completed (status: {task.status.value})"
            }

        results = task_system.get_task_results(task_id)
        if results is None:
            raise Exception("No results found for completed task")

        return {
            "success": True,
            "task_id": task_id,
            "results": results,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_queue_metrics() -> Dict[str, Any]:
    """Get system health and queue metrics."""
    try:
        # Get tasks by status
        from src.models import TaskStatus
        pending_tasks = storage.query_tasks_by_status(TaskStatus.PENDING)
        claimed_tasks = storage.query_tasks_by_status(TaskStatus.CLAIMED)
        completed_tasks = storage.query_tasks_by_status(TaskStatus.COMPLETED)
        failed_tasks = storage.query_tasks_by_status(TaskStatus.FAILED)
        clarification_tasks = storage.query_tasks_by_status(TaskStatus.PENDING_CLARIFICATION)

        # Calculate basic metrics
        total_tasks = len(pending_tasks) + len(claimed_tasks) + len(completed_tasks) + len(failed_tasks) + len(clarification_tasks)
        completion_rate = (len(completed_tasks) / total_tasks * 100) if total_tasks > 0 else 0
        failure_rate = (len(failed_tasks) / total_tasks * 100) if total_tasks > 0 else 0

        # Check Redis health
        redis_healthy = storage.ping()

        # Check Ollama health (if configured)
        ollama_healthy = False
        try:
            ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
            response = requests.get(f"{ollama_url}/api/version", timeout=5)
            ollama_healthy = response.status_code == 200
        except:
            ollama_healthy = False

        metrics = {
            "system_health": {
                "redis": redis_healthy,
                "ollama": ollama_healthy,
                "overall": redis_healthy  # Basic health check
            },
            "queue_stats": {
                "pending": len(pending_tasks),
                "claimed": len(claimed_tasks),
                "completed": len(completed_tasks),
                "failed": len(failed_tasks),
                "pending_clarification": len(clarification_tasks),
                "total": total_tasks
            },
            "performance": {
                "completion_rate_percent": round(completion_rate, 2),
                "failure_rate_percent": round(failure_rate, 2),
                "success_rate_percent": round(completion_rate / (completion_rate + failure_rate) * 100, 2) if (completion_rate + failure_rate) > 0 else 0
            }
        }

        return {
            "success": True,
            "metrics": metrics,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_agent_workload(agent_id: str) -> Dict[str, Any]:
    """Get agent workload and task information."""
    try:
        agent = storage.get_agent(agent_id)
        if not agent:
            raise Exception("Agent not found")

        # Get agent's current tasks (simplified - in real implementation would query by agent)
        current_tasks = agent.current_tasks or []

        # Calculate workload metrics
        workload_percentage = (len(current_tasks) / agent.max_concurrent_tasks * 100) if agent.max_concurrent_tasks > 0 else 0

        workload_info = {
            "agent_id": agent_id,
            "agent_name": agent.name,
            "status": agent.status.value if agent.status else "unknown",
            "capabilities": agent.capabilities,
            "current_task_count": len(current_tasks),
            "max_concurrent_tasks": agent.max_concurrent_tasks,
            "workload_percentage": round(workload_percentage, 2),
            "is_available": workload_percentage < 100,
            "last_seen": agent.last_seen.isoformat() if agent.last_seen else None,
            "current_tasks": current_tasks
        }

        return {
            "success": True,
            "workload": workload_info
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_system_performance() -> Dict[str, Any]:
    """Get overall system performance metrics."""
    try:
        # Get basic queue metrics
        queue_result = get_queue_metrics()
        if not queue_result["success"]:
            raise Exception("Failed to get queue metrics")

        queue_metrics = queue_result["metrics"]

        # Get Ollama performance if available
        ollama_performance = {}
        try:
            models_result = discover_models()
            if models_result["success"]:
                ollama_performance = {
                    "available": True,
                    "model_count": len(models_result["models"]),
                    "url": models_result["ollama_url"]
                }
        except:
            ollama_performance = {"available": False}

        # Calculate system-wide metrics
        system_performance = {
            "uptime_status": "operational",  # Simplified
            "queue_health": queue_metrics["system_health"],
            "task_throughput": queue_metrics["queue_stats"],
            "success_metrics": queue_metrics["performance"],
            "ollama_integration": ollama_performance,
            "recommendations": []
        }

        # Add recommendations based on metrics
        if queue_metrics["performance"]["failure_rate_percent"] > 10:
            system_performance["recommendations"].append("High failure rate detected - review task complexity and agent capabilities")

        if queue_metrics["queue_stats"]["pending"] > 50:
            system_performance["recommendations"].append("Large pending queue - consider adding more agents")

        if not ollama_performance.get("available", False):
            system_performance["recommendations"].append("Ollama integration not available - check connection")

        return {
            "success": True,
            "performance": system_performance,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    print("🚀 Starting AI Agent Task Delegation System...")
    print(f"🔗 Redis: {redis_url}")

    # Test Redis connection
    if storage.ping():
        print("✅ Redis connection successful")
    else:
        print("❌ Redis connection failed")
        sys.exit(1)

    # Get configuration
    host = os.getenv("MCP_SERVER_HOST", "localhost")
    port = int(os.getenv("MCP_SERVER_PORT", "8001"))

    print(f"🌐 Server starting at http://{host}:{port}")
    print("📋 Available tools: health_check, register_agent, heartbeat, post_task, list_available_tasks")
    print("📋 Task operations: claim_task, complete_task, abandon_task, fail_task")
    print("📋 Agent management: get_agent_status, update_agent_config")
    print("📋 Clarification: request_clarification, provide_clarification, get_clarification_thread")
    print("📋 Ollama models: discover_models, get_model_info, initialize_model, select_optimal_model, download_model, get_model_performance")
    print("📋 Context & complexity: calculate_task_complexity, validate_context_limits, optimize_context, calculate_tokens")
    print("📋 Monitoring: get_task_status, get_task_results, get_queue_metrics, get_agent_workload, get_system_performance")

    # Run the server using FastMCP's run method
    try:
        # Try uvicorn with http_app first
        uvicorn.run(mcp.http_app, host=host, port=port)
    except Exception as e:
        print(f"Uvicorn failed: {e}")
        print("Trying FastMCP run method...")
        # Fallback to FastMCP's run method
        mcp.run()