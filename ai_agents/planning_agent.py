import asyncio
import json
from pyexpat import model
from typing import List, Dict, Any
from agents import Agent, function_tool, Runner

class PlanningAgent:
    """
    Create multi-step plans for complext tasks.
    Uses ReAct (Reasoning + Acting) pattern for planning.
    """

    def __init__(self):
        self.agent = Agent(
            name="Planning Agent",
            instructions=(
                "You are planning agent that create detailed execution plans."
                "Your process."
                "1. ANALYZE the goal and understand requirements"
                "2. BREAK DOWN into sequentail steps"
                "3. IDENTITY dependencies between steps"
                "4. VALIDATE plan feasibility"
                "5. OPTIMIZE step order for efficiency"
                "6. EXECUTE plan step by step"
                "Always think step-by-step and explain your reasoning."
            ),
            model="gpt-4o",
            tools=[
                self._create_plan,
                self._validate_plan,
                self._execute_step,
                self._adapt_plan
            ]
        )
        self.current_plan = None
        self.plan_history = []

@function_tool
def _create_plan(self, goal: str) -> str:
    """Create a detailed execution plan for a given goal."""
    # Example plan structure
    plan = {
        "goal": goal,
        "steps": [
            {"step": 1, "action": "Analyze requirements", "agent": "Planning"},
            {"step": 2, "action": "Check current state", "agent": "Database"},
            {"step": 3, "action": "Execute main task", "agent": "Sales"},
            {"step": 4, "action": "Verify results", "agent": "Database"},
            {"step": 5, "action": "Generate report", "agent": "Analytics"}
        ],
        "dependencies": {
            "2": ["1"],
            "3": ["2"],
            "4": ["3"],
            "5": ["4"]
        },
        "status": "created"
    }

    self.current_plan = plan
    self.plan_history.append(plan)

    plan_str = json.dumps(plan, indent=2)
    return f"Plan created:\n{plan_str}"

@function_tool
def _validate_plan(self, plan_description: str) -> str:
    """Validate if a plan is fessible and complete."""
    if not self.current_plan:
        return "No plan to validate. Create a plan first."
    
    # Check if all steps have agents assigned
    missing_agents = [step for step in self.current_plan["steps"]
                     if not step.get("agent")]
                    
    if missing_agents:
        return f"Plan validation failed: Steps {missing_agents} lack agent assignment"
    
    # Check dependencies
    steps = {str(s["step"]): s for s in self.current_plan["steps"]}
    for step_num, deps in self.current_plan["dependencies"].items():
        for dep in deps:
            if dep not in steps:
                return f"Plan validation falied: Step {step_num} depends on missing step {dep}"
            
    self.current_plan["status"] = "validated"
    return "Plan validated successfully. All steps have agents and dependencies are satisfied."

@function_tool
async def _execute_step(self, step_number: int, step_action: str) -> str:
    """Execute a single step of the plan."""
    if not self.current_plan:
        return "No plan to execute. Create plan first."

    step = next((s for s in self.current_plan["steps"] if s["step"] == step_number), None)
    if not step:
        return f"Step {step_number} not found in plan"

    step["status"] = "executing"
    # In real implementation, delegate to appropriate agent
    result = f"Step {step_number} ({step_action}) executed successfully"
    step["status"] = "completed"
    step["result"] = result

    return result

@function_tool
def _adapt_plan(self, reason: str, new_steps: List[Dict]) -> str:
    """Adapt the plan when obstacles are encountered."""
    if not self.current_plan:
        return "No plan to adapt. Create a plan first."
    
    # Add new steps or modify existing ones
    current_step_count = len(self.current_plan["steps"])
    for i, new_step in enumerate(new_steps, start=current_step_count + 1):
        new_step["step"] = i
        self.current_plan["steps"].append(new_step)

    self.current_plan["status"] = "adapted"
    self.current_plan["adaptation_reason"] = reason

    return f"Plan adapted: {reason}. New steps added: {len(new_steps)}"

async def run_task(self, message: str) -> str:
    """Create and execute a plan for the given task."""
    # Frist, create a plan
    plan_result = await Runner.run(
        self.agent,
        f"Create a detailed plan for: {message}"
    )

    return plan_result.final_output