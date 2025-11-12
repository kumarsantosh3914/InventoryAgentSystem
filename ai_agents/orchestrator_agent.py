import asyncio
from typing import List, Dict, Any
from unittest import result
from agents import Agent, function_tool, Runner
from ai_agents.database_manager_agent import DatabaseManagerAgent
from ai_agents.product_sales_agent import ProductSalesAgent

class OrchestratorAgent:
    """
    Coordinates multiple agents to execute complext tasks.
    Acts as a central coordinator that routes tasks to appropriate agents.
    """

    def __init__(self):
        self.db_agent = DatabaseManagerAgent()
        self.sales_agent = ProductSalesAgent()
        # Initialize other agents as needed

        self.agent = Agent(
            name="Orchestrator",
            instructions=(
                "You are an orchestrator agent that coordinates multiple specialized agents."
                "Your role is to:"
                "- Analyze incoming tasks and break them down into subtasks"
                "- Route subtasks to appropriate specialized agents"
                "- Coordinate parallel execution when possible"
                "- Aggregate results from multiple agents"
                "- Handle agent communication and data flow"
                "Always provide clear task breakdown and agent assignments."
            ),
            model="gpt-4o",
            tools=[
                self._delegate_to_database_agent,
                self._delegate_to_sales_agent,
                self._execute_parallel_tasks,
                self._coordinate_workflow
            ]
        )

@function_tool
async def _delegate_to_database_agent(self, task: str) -> str:
    """Delegate database-related tasks to DatabaseManagementAgent."""
    result = await self.db_agent.run_task(task)
    return f"Dtabase Agent Result: {result}"

@function_tool
async def _delegate_to_sales_agent(self, task: str) -> str:
    """Delegate sales-related tasks to ProductSalesAgent"""
    result = await self.sales_agent.run_task(task)
    return f"Sales Agent Result: {result}"

@function_tool
async def _execute_parallel_tasks(self, tasks: List[str]) -> str:
    """Execute multiple tasks in parallel across different agents."""
    result = []
    async_tasks = []

    for task in tasks:
        # Route task to appropriate agent
        if "database" in task.lower() or "inventory" in task.lower():
            async_tasks.append(self.db_agent.run_task(task))
        elif "sell" in task.lower() or "sales" in task.lower():
            async_tasks.append(self.sales_agent.run_task(task))
        
    # Execute all tasks in parallel
    results = await asyncio.gather(*async_tasks)
    return f"Parallel execution completed. Results: {results}"

@function_tool
async def _coordinate_workflow(self, workflow_description: str) -> str:
    """Coordinate a multi-step workflow across multiple agents."""
    steps = [
        "1. Check inventory availability",
        "2. Verify pricing",
        "3. Process sale",
        "4. Update inventory",
        "5. Generate confirmation"
    ]

    workflow_results = []
    for step in steps:
        # Execute each step
        if "inventory" in step.lower():
            result = await self.db_agent.run_task(f"Check current inventory status")
        elif "sale" in step.lower() or "process" in step.lower():
            result = await self.sales_agent.run_task(f"Process the sale transaction")
        else:
            result = f"Step {step} completed"
        
        workflow_results.append(f"{step}: {result}")
    
    return "\n".join(workflow_results)

async def run_task(self, message: str) -> str:
    """Execute a task using the orchestrator agent."""
    result = await Runner.run(self.agent, message)
    return result.final_output