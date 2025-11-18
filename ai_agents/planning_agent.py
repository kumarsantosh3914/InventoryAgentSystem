import json
from typing import List
from agents import Agent, Runner, function_tool


class PlanningAgent:
    """
    Creates multi-step plans for complex tasks and keeps lightweight state about the latest plan.
    The tools are defined inside __init__ so they can capture the instance via closure.
    """

    def __init__(self) -> None:
        self.current_plan: dict | None = None
        self.plan_history: List[dict] = []

        @function_tool
        def create_plan(goal: str) -> str:
            """
            Build a structured execution plan for the provided goal.
            """
            plan = {
                "goal": goal,
                "steps": [
                    {"step": 1, "description": "Analyze requirements", "status": "pending"},
                    {"step": 2, "description": "Gather current inventory data", "status": "pending"},
                    {"step": 3, "description": "Identify actions and assign agents", "status": "pending"},
                    {"step": 4, "description": "Execute actions and monitor progress", "status": "pending"},
                    {"step": 5, "description": "Summarize results and next steps", "status": "pending"},
                ],
                "created": True,
            }

            self.current_plan = plan
            self.plan_history.append(plan)

            return json.dumps(plan, indent=2)

        @function_tool
        def validate_plan() -> str:
            """
            Validate that a plan exists and each step has a description.
            """
            if not self.current_plan:
                return "No current plan. Use create_plan first."

            missing_description = [
                step for step in self.current_plan["steps"] if not step.get("description")
            ]
            if missing_description:
                return f"Plan validation failed: steps missing description {missing_description}"

            self.current_plan["validated"] = True
            return "Plan validated successfully."

        @function_tool
        def update_step_status(step_number: int, status: str) -> str:
            """
            Update the status of a specific step in the current plan.
            """
            if not self.current_plan:
                return "No current plan. Use create_plan first."

            step = next(
                (item for item in self.current_plan["steps"] if item["step"] == step_number),
                None,
            )
            if not step:
                return f"Step {step_number} not found."

            allowed_status = {"pending", "in_progress", "completed", "blocked"}
            if status not in allowed_status:
                return f"Invalid status '{status}'. Allowed: {sorted(allowed_status)}"

            step["status"] = status
            return json.dumps(step, indent=2)

        @function_tool
        def add_follow_up_step(summary: str) -> str:
            """
            Add a follow-up step to the plan. Multiple steps can be added by providing
            a semicolon separated string.
            """
            if not self.current_plan:
                return "No current plan. Use create_plan first."

            summaries = [item.strip() for item in summary.split(";") if item.strip()]
            if not summaries:
                return "No follow-up description supplied."

            next_index = len(self.current_plan["steps"]) + 1
            for text in summaries:
                self.current_plan["steps"].append(
                    {"step": next_index, "description": text, "status": "pending"}
                )
                next_index += 1

            self.current_plan["adapted"] = True
            return json.dumps(self.current_plan["steps"], indent=2)

        self.agent = Agent(
            name="Planning Agent",
            instructions=(
                "You are a planning specialist. For every request you: "
                "1) produce a structured multi-step plan, "
                "2) validate the plan, "
                "3) track progress by updating step status, and "
                "4) add follow-up steps when new information arrives."
            ),
            model="gpt-4o",
            tools=[create_plan, validate_plan, update_step_status, add_follow_up_step],
        )

    async def run_task(self, message: str) -> str:
        """
        Execute a planning task using the configured agent.
        """
        result = await Runner.run(self.agent, message)
        return result.final_output