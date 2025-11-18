import asyncio

from ai_agents.monitoring_agent import MonitoringAgent
from ai_agents.analytics_agent import AnalyticsAgent
from ai_agents.planning_agent import PlanningAgent
from ai_agents.pricing_agent import PricingAgent
from ai_agents.product_sales_agent import ProductSalesAgent
from ai_agents.database_manager_agent import DatabaseManagerAgent
from ai_agents.replenishment_agent import ReplenishmentAgent
from ai_agents.orchestrator_agent import OrchestratorAgent

async def main():
    test_scenario = 4

    if test_scenario == 1 or test_scenario == 3:
        # Database setup
        db_agent = DatabaseManagerAgent()
        start_time = asyncio.get_event_loop().time()

        create_db_result = await db_agent.run_task("Create the initial database to manage inventory.")
        execution_time = asyncio.get_event_loop().time() - start_time
        print(create_db_result)

        create_products_table_result = await db_agent.run_task("Create the product table.")
        print(create_products_table_result)
        
        populate_products_table_result = await db_agent.run_task("Add test data into the products table")
        print(populate_products_table_result)
    
    if test_scenario == 2 or test_scenario == 4:
        # Product sales
        product_sales_agent = ProductSalesAgent()
        sell_products_result = await product_sales_agent.run_task("Sell 2 computers.")
        print(sell_products_result)

    if test_scenario == 3 or test_scenario == 4:
        # Orchestrator demo
        orchestrator = OrchestratorAgent()
        result = await orchestrator.run_task(
            "Process an order for 3 laptops: check inventory, verify availability, "
            "process the sale, and update inventory"
        )
        print("\n=== Orchestrator Result ===")
        print(result)
    
    if test_scenario == 4:
        monitoring = MonitoringAgent()
        # Planning agent
        planner = PlanningAgent()
        plan_result = await planner.run_task(
            "Create a plan to restock inventory for Q4: check current stock, "
            "forecast demand, place orders, track deliveries"
        )
        print("\n=== Planning Result ===")
        print(plan_result)
        
        # Analytics agent
        analytics = AnalyticsAgent()
        stats = await analytics.run_task("Get comprehensive product statistics and profit margins")
        print("\n=== Analytics Result ===")
        print(stats)
        
        # Replenishment agent
        replenishment = ReplenishmentAgent()
        replenish_result = await replenishment.run_task(
            "Review inventory levels and suggest replenishment actions for low stock items."
        )
        print("\n=== Replenishment Result ===")
        print(replenish_result)
        
        # Pricing agent
        pricing = PricingAgent()
        pricing_result = await pricing.run_task(
            "Analyze current pricing and recommend adjustments for products with low margins"
        )
        print("\n=== Pricing Result ===")
        print(pricing_result)
        
        # Monitoring report
        monitoring_report = await monitoring.run_task("Generate performance report for all agents")
        print("\n=== Monitoring Report ===")
        print(monitoring_report)
        
        # System metrics
        metrics = monitoring._get_system_metrics_internal()
        print("\n=== System Metrics ===")
        print(metrics)

if __name__ == "__main__":
    asyncio.run(main())