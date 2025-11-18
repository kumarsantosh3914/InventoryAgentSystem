import json
import sqlite3
from datetime import datetime

from agents import Agent, Runner, function_tool


class AnalyticsAgent:
    """
    Provides insights and reports about the inventory database.
    """

    def __init__(self, db_path: str = "database/inventory.db") -> None:
        self.db_path = db_path

        @function_tool
        def inventory_summary() -> str:
            """
            Return high-level statistics about the products table.
            """
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM products")
            total_products = cursor.fetchone()[0]

            cursor.execute("SELECT SUM(quantity_on_hand) FROM products")
            total_units = cursor.fetchone()[0] or 0

            cursor.execute(
                """
                SELECT SUM(quantity_on_hand * purchase_price) FROM products
                """
            )
            inventory_value = cursor.fetchone()[0] or 0

            cursor.execute(
                """
                SELECT SUM(quantity_on_hand * selling_price) FROM products
                """
            )
            potential_revenue = cursor.fetchone()[0] or 0

            conn.close()

            summary = {
                "total_products": total_products,
                "total_units": total_units,
                "inventory_value": round(inventory_value, 2),
                "potential_revenue": round(potential_revenue, 2),
                "created_at": datetime.now().isoformat(),
            }
            return json.dumps(summary, indent=2)

        @function_tool
        def low_stock_report(threshold: int = 10) -> str:
            """
            List products below the provided stock threshold.
            """
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT name, quantity_on_hand
                FROM products
                WHERE quantity_on_hand < ?
                ORDER BY quantity_on_hand ASC
                """,
                (threshold,),
            )

            items = [
                {"product": name, "quantity_on_hand": quantity}
                for name, quantity in cursor.fetchall()
            ]

            conn.close()
            return json.dumps({"threshold": threshold, "items": items}, indent=2)

        @function_tool
        def profit_margin_report() -> str:
            """
            Calculate profit per product and overall potential profit.
            """
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    name,
                    purchase_price,
                    selling_price,
                    quantity_on_hand
                FROM products
                """
            )

            products = []
            total_profit = 0.0
            for name, cost, price, quantity in cursor.fetchall():
                profit_per_unit = price - cost
                potential_profit = profit_per_unit * quantity
                total_profit += potential_profit
                products.append(
                    {
                        "product": name,
                        "purchase_price": round(cost, 2),
                        "selling_price": round(price, 2),
                        "profit_per_unit": round(profit_per_unit, 2),
                        "quantity_on_hand": quantity,
                        "potential_profit": round(potential_profit, 2),
                    }
                )

            conn.close()
            return json.dumps(
                {"products": products, "total_potential_profit": round(total_profit, 2)},
                indent=2,
            )

        @function_tool
        def product_query(product_name: str) -> str:
            """
            Retrieve detailed information for a single product.
            """
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT name, purchase_price, selling_price, quantity_on_hand
                FROM products
                WHERE LOWER(name) = LOWER(?)
                """,
                (product_name,),
            )
            row = cursor.fetchone()
            conn.close()

            if not row:
                return json.dumps({"error": f"{product_name} not found"}, indent=2)

            name, cost, price, quantity = row
            return json.dumps(
                {
                    "name": name,
                    "purchase_price": round(cost, 2),
                    "selling_price": round(price, 2),
                    "quantity_on_hand": quantity,
                },
                indent=2,
            )

        self.agent = Agent(
            name="Analytics Agent",
            instructions=(
                "Provide actionable inventory insights. Prefer concise tables and bullet summaries "
                "highlighting risks (e.g., low stock) and opportunities (e.g., high margins)."
            ),
            model="gpt-4o",
            tools=[inventory_summary, low_stock_report, profit_margin_report, product_query],
        )

    async def run_task(self, message: str) -> str:
        result = await Runner.run(self.agent, message)
        return result.final_output
