import asyncio
from typing import List
from agents import Agent, Runner, function_tool
from ai_agents.database_manager_agent import DatabaseManagerAgent
from ai_agents.product_sales_agent import ProductSalesAgent
from ai_agents.analytics_agent import AnalyticsAgent


class OrchestratorAgent:
    """
    Coordinates specialised agents and routes subtasks to them.
    """

    def __init__(self) -> None:
        self.db_agent = DatabaseManagerAgent()
        self.sales_agent = ProductSalesAgent()
        self.analytics_agent = AnalyticsAgent()

        @function_tool
        async def delegate_to_database(task: str) -> str:
            """Send a task to the database agent."""
            result = await self.db_agent.run_task(task)
            return f"Database agent response: {result}"

        @function_tool
        async def delegate_to_sales(task: str) -> str:
            """Send a task to the sales agent."""
            result = await self.sales_agent.run_task(task)
            return f"Sales agent response: {result}"

        @function_tool
        async def execute_parallel(tasks_csv: str) -> str:
            """
            Execute multiple tasks concurrently. Tasks should be supplied as a comma separated string.
            """
            tasks = [item.strip() for item in tasks_csv.split(",") if item.strip()]
            if not tasks:
                return "No tasks supplied for parallel execution."

            async_calls = []
            for task in tasks:
                lower = task.lower()
                if "inventory" in lower or "database" in lower:
                    async_calls.append(self.db_agent.run_task(task))
                elif "sell" in lower or "sale" in lower:
                    async_calls.append(self.sales_agent.run_task(task))
                elif "report" in lower or "analysis" in lower:
                    async_calls.append(self.analytics_agent.run_task(task))
                else:
                    async_calls.append(self.sales_agent.run_task(task))

            results = await asyncio.gather(*async_calls, return_exceptions=True)
            return str(results)

        @function_tool
        async def coordinate_workflow(workflow_description: str) -> str:
            """
            Execute a predefined workflow (inventory -> sales -> analytics).
            """
            steps = []

            inventory_check = await self.db_agent.run_task(
                "Review inventory levels for the requested workflow"
            )
            steps.append(f"Inventory step: {inventory_check}")

            sales_step = await self.sales_agent.run_task(
                "Simulate order fulfilment for the workflow"
            )
            steps.append(f"Sales step: {sales_step}")

            analytics_step = await self.analytics_agent.run_task(
                "Provide a short summary report"
            )
            steps.append(f"Analytics step: {analytics_step}")

            return "\n".join(steps)

        self.agent = Agent(
            name="Orchestrator",
            instructions=(
                "Route complex inventory tasks to the correct specialist agent. "
                "When a user asks for a multi-step workflow, break it down and coordinate the agents."
            ),
            model="gpt-4o",
            tools=[delegate_to_database, delegate_to_sales, execute_parallel, coordinate_workflow],
        )

    async def run_task(self, message: str) -> str:
        result = await Runner.run(self.agent, message)
        return result.final_output