import sqlite3
import asyncio
import json
from datetime import datetime, timedelta
from typing import List, Dict
from agents import Agent, function_tool, Runner
from ai_agents.database_manager_agent import DatabaseManagerAgent
from ai_agents.analytics_agent import AnalyticsAgent

class ReplenishmentAgent:
    """
    Automatically monitors inventory and triggers replenishment orders.
    Uses forecasting and reorder point calculations.
    """
    
    def __init__(self, db_path: str = "database/inventory.db", 
                 reorder_threshold: int = 10,
                 reorder_quantity_multiplier: float = 2.0):
        self.db_path = db_path
        self.reorder_threshold = reorder_threshold
        self.reorder_quantity_multiplier = reorder_quantity_multiplier
        self.db_agent = DatabaseManagerAgent()
        self.analytics_agent = AnalyticsAgent(db_path)

        @function_tool
        def check_inventory_levels() -> str:
            return self._check_inventory_levels()

        @function_tool
        def calculate_reorder_quantity(
            product_name: str,
            current_stock: int,
            average_daily_sales: float = 1.0,
        ) -> str:
            return self._calculate_reorder_quantity(
                product_name, current_stock, average_daily_sales
            )

        @function_tool
        def generate_purchase_order(
            product_name: str,
            quantity: int,
            supplier: str = "Default Supplier",
        ) -> str:
            return self._generate_purchase_order(product_name, quantity, supplier)

        @function_tool
        def check_reorder_points() -> str:
            return self._check_reorder_points()

        @function_tool
        async def simulate_supplier_order(product_name: str, quantity: int) -> str:
            return await self._simulate_supplier_order(product_name, quantity)

        @function_tool
        async def update_inventory_on_delivery(product_name: str, quantity: int) -> str:
            return await self._update_inventory_on_delivery(product_name, quantity)

        self.agent = Agent(
            name="Replenishment Agent",
            instructions=(
                "You are a replenishment agent that manages inventory levels. "
                "Your responsibilities:"
                "- Monitor inventory levels continuously"
                "- Identify products below reorder point"
                "- Calculate optimal reorder quantities"
                "- Generate purchase orders"
                "- Track order status and delivery"
                "- Update inventory when orders arrive"
                "Always maintain optimal stock levels to prevent stockouts."
            ),
            model="gpt-4o",
            tools=[
                check_inventory_levels,
                calculate_reorder_quantity,
                generate_purchase_order,
                check_reorder_points,
                simulate_supplier_order,
                update_inventory_on_delivery,
            ],
        )
    
    def _check_inventory_levels(self) -> str:
        """Check current inventory levels for all products."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT name, quantity_on_hand, purchase_price, selling_price 
            FROM products 
            ORDER BY quantity_on_hand ASC
        """)
        
        inventory_status = []
        for row in cursor.fetchall():
            status = "low" if row[1] < self.reorder_threshold else "adequate"
            inventory_status.append({
                "product": row[0],
                "current_stock": row[1],
                "status": status,
                "purchase_price": row[2],
                "selling_price": row[3]
            })
        
        conn.close()
        
        return json.dumps({
            "inventory_levels": inventory_status,
            "reorder_threshold": self.reorder_threshold
        }, indent=2)

    def _calculate_reorder_quantity(self, product_name: str, 
                                    current_stock: int, 
                                    average_daily_sales: float = 1.0) -> str:
        """Calculate optimal reorder quantity based on current stock and sales velocity."""
        days_of_stock = current_stock / average_daily_sales if average_daily_sales > 0 else 30
        
        # Safety stock (30 days)
        safety_stock = int(average_daily_sales * 30)
        
        # Reorder quantity to bring stock to 60 days
        target_stock = int(average_daily_sales * 60)
        reorder_quantity = max(target_stock - current_stock, 
                              int(current_stock * self.reorder_quantity_multiplier))
        
        return json.dumps({
            "product": product_name,
            "current_stock": current_stock,
            "average_daily_sales": average_daily_sales,
            "days_of_stock": round(days_of_stock, 2),
            "safety_stock": safety_stock,
            "target_stock": target_stock,
            "reorder_quantity": reorder_quantity,
            "recommendation": f"Order {reorder_quantity} units"
        }, indent=2)

    def _check_reorder_points(self) -> str:
        """Check which products have reached reorder points."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT name, quantity_on_hand 
            FROM products 
            WHERE quantity_on_hand < ?
        """, (self.reorder_threshold,))
        
        products_to_reorder = []
        for row in cursor.fetchall():
            reorder_info = json.loads(
                self._calculate_reorder_quantity(row[0], row[1])
            )
            products_to_reorder.append({
                "product": row[0],
                "current_stock": row[1],
                "reorder_quantity": reorder_info["reorder_quantity"]
            })
        
        conn.close()
        
        return json.dumps({
            "products_needing_reorder": products_to_reorder,
            "count": len(products_to_reorder)
        }, indent=2)

    def _generate_purchase_order(self, product_name: str, quantity: int, 
                                 supplier: str = "Default Supplier") -> str:
        """Generate a purchase order for inventory replenishment."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get product details
        cursor.execute("SELECT purchase_price FROM products WHERE name = ?", (product_name,))
        result = cursor.fetchone()
        
        if not result:
            return json.dumps({"error": f"Product {product_name} not found"})
        
        purchase_price = result[0]
        total_cost = purchase_price * quantity
        
        purchase_order = {
            "po_number": f"PO-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "product": product_name,
            "quantity": quantity,
            "unit_price": purchase_price,
            "total_cost": total_cost,
            "supplier": supplier,
            "order_date": datetime.now().isoformat(),
            "status": "pending",
            "expected_delivery": (datetime.now() + timedelta(days=7)).isoformat()
        }
        
        conn.close()
        
        return json.dumps(purchase_order, indent=2)

    async def _simulate_supplier_order(self, product_name: str, quantity: int) -> str:
        """Simulate placing an order with a supplier (in production, would call supplier API)."""
        # Simulate order processing
        await asyncio.sleep(0.1)  # Simulate API call
        
        po = json.loads(self._generate_purchase_order(product_name, quantity))
        po["status"] = "ordered"
        
        return json.dumps({
            "message": f"Purchase order {po['po_number']} placed successfully",
            "purchase_order": po
        }, indent=2)

    async def _update_inventory_on_delivery(self, product_name: str, quantity: int) -> str:
        """Update inventory when a delivery arrives."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get current stock
        cursor.execute("SELECT quantity_on_hand FROM products WHERE name = ?", (product_name,))
        result = cursor.fetchone()
        
        if not result:
            return json.dumps({"error": f"Product {product_name} not found"})
        
        current_stock = result[0]
        new_stock = current_stock + quantity
        
        # Update inventory
        cursor.execute("""
            UPDATE products 
            SET quantity_on_hand = ? 
            WHERE name = ?
        """, (new_stock, product_name))
        
        conn.commit()
        conn.close()
        
        return json.dumps({
            "product": product_name,
            "quantity_received": quantity,
            "previous_stock": current_stock,
            "new_stock": new_stock,
            "message": f"Inventory updated successfully for {product_name}"
        }, indent=2)
    
    async def run_task(self, message: str) -> str:
        """Execute a replenishment task."""
        result = await Runner.run(self.agent, message)
        return result.final_output
    
    async def monitor_and_replenish(self) -> str:
        """Continuous monitoring and automatic replenishment."""
        # Check for products below reorder point
        reorder_check = json.loads(self._check_reorder_points())
        
        if reorder_check["count"] == 0:
            return "All products are adequately stocked. No replenishment needed."
        
        replenishment_results = []
        for product_info in reorder_check["products_needing_reorder"]:
            # Generate and place purchase order
            po_result = await self._simulate_supplier_order(
                product_info["product"],
                product_info["reorder_quantity"]
            )
            replenishment_results.append(po_result)
        
        return json.dumps({
            "monitoring_result": "Completed",
            "products_replenished": len(replenishment_results),
            "replenishment_details": replenishment_results
        }, indent=2)
