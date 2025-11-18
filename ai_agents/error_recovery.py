import asyncio
import json
import traceback
from typing import Dict, Any, Optional
from datetime import datetime
from agents import Agent, function_tool, Runner

class ErrorRecoveryAgent:
    """
    Handles errors and implements recovery strategies.
    Provides resilience and fault tolerance for the agent system.
    """
    
    def __init__(self, max_retries: int = 3, backoff_factor: float = 2.0):
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.error_log = []
        
        self.agent = Agent(
            name="Error Recovery Agent",
            instructions=(
                "You are an error recovery agent that handles failures and implements recovery strategies. "
                "Your capabilities:"
                "- Detect and classify errors"
                "- Implement retry logic with exponential backoff"
                "- Provide fallback strategies"
                "- Log errors for analysis"
                "- Escalate to human when necessary"
                "Always attempt recovery before giving up."
            ),
            model="gpt-4o",
            tools=[
                self._classify_error,
                self._implement_fallback,
                self._log_error,
                self._escalate_to_human
            ]
        )
    
    @function_tool
    def _classify_error(self, error_message: str) -> str:
        """Classify error type and determine recovery strategy."""
        error_lower = error_message.lower()
        
        error_types = {
            "database": ["database", "sql", "connection", "query"],
            "network": ["network", "connection", "timeout", "unreachable"],
            "validation": ["validation", "invalid", "missing", "required"],
            "permission": ["permission", "unauthorized", "forbidden", "access"],
            "resource": ["resource", "memory", "disk", "limit"],
            "unknown": []
        }
        
        error_type = "unknown"
        for err_type, keywords in error_types.items():
            if any(keyword in error_lower for keyword in keywords):
                error_type = err_type
                break
        
        recovery_strategies = {
            "database": "Retry with connection pooling, use backup database",
            "network": "Retry with exponential backoff, check network connectivity",
            "validation": "Validate input data, provide clear error messages",
            "permission": "Check credentials, request proper permissions",
            "resource": "Free up resources, scale up capacity",
            "unknown": "Log error, implement generic retry, escalate if needed"
        }
        
        return json.dumps({
            "error_type": error_type,
            "recovery_strategy": recovery_strategies[error_type],
            "severity": "high" if error_type in ["database", "network"] else "medium"
        }, indent=2)
    
    @function_tool
    def _implement_fallback(self, primary_task: str, fallback_task: str) -> str:
        """Implement a fallback strategy when primary task fails."""
        return json.dumps({
            "primary_task": primary_task,
            "fallback_task": fallback_task,
            "status": "fallback_ready",
            "message": f"If {primary_task} fails, will execute {fallback_task}"
        }, indent=2)
    
    @function_tool
    def _log_error(self, error_message: str, context: str = "") -> str:
        """Log error information for analysis."""
        error_log_entry = {
            "timestamp": datetime.now().isoformat(),
            "message": error_message,
            "context": context or None,
        }
        
        self.error_log.append(error_log_entry)
        
        return json.dumps({
            "status": "logged",
            "error_id": len(self.error_log),
            "message": "Error logged successfully"
        }, indent=2)
    
    @function_tool
    def _escalate_to_human(self, error_description: str, context_summary: str = "") -> str:
        """Escalate error to human operator when automated recovery fails."""
        escalation = {
            "timestamp": datetime.now().isoformat(),
            "error_description": error_description,
            "context": context_summary or "No additional context provided",
            "status": "escalated",
            "message": "Error escalated to human operator for manual intervention"
        }
        
        print(f"Escalation requested: {error_description}")
        
        return json.dumps(escalation, indent=2)
    
    async def execute_with_recovery(self, task_function, *args, **kwargs) -> Any:
        """Execute a task with automatic error recovery."""
        try:
            if asyncio.iscoroutinefunction(task_function):
                return await task_function(*args, **kwargs)
            else:
                return task_function(*args, **kwargs)
        
        except Exception as e:
            # Classify error
            error_classification = json.loads(self._classify_error(str(e)))
            
            # Retry with backoff
            retry_result = await self._retry_with_backoff_internal(task_function, *args, **kwargs)
            
            retry_data = json.loads(retry_result)
            
            if retry_data["status"] == "failed":
                # Escalate to human
                escalation = self._escalate_to_human(
                    str(e),
                    f"Error type: {error_classification['error_type']}. Retries attempted: {self.max_retries}."
                )
                return json.loads(escalation)
            
            return retry_data

    async def _retry_with_backoff_internal(self, task_function, *args, **kwargs) -> str:
        """
        Internal helper that retries a callable. Not exposed as a tool because callables
        cannot be represented in the strict schema used by the agents framework.
        """
        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                if asyncio.iscoroutinefunction(task_function):
                    result = await task_function(*args, **kwargs)
                else:
                    result = task_function(*args, **kwargs)
                return json.dumps({"status": "success", "attempt": attempt, "result": result})
            except Exception as exc:
                last_error = exc
                wait_time = self.backoff_factor ** attempt
                self._log_error(str(exc), f"attempt={attempt}, wait_time={wait_time}")
                if attempt < self.max_retries:
                    await asyncio.sleep(wait_time)
                else:
                    break

        return json.dumps(
            {
                "status": "failed",
                "attempts": self.max_retries,
                "error": str(last_error) if last_error else "Unknown error",
            }
        )
    
    async def run_task(self, message: str) -> str:
        """Execute an error recovery task."""
        result = await Runner.run(self.agent, message)
        return result.final_output