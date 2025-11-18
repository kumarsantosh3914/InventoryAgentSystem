import sqlite3
import json
from typing import Dict, List, Optional
from datetime import datetime
from agents import Agent, function_tool, Runner

class PricingAgent:
    """
    Manages dynamic pricing and pricing optimization.
    Analyzes market conditions and adjusts prices accordingly.
    """
    
    def __init__(self, db_path: str = "database/inventory.db"):
        self.db_path = db_path

        @function_tool
        def analyze_current_prices() -> str:
            return self._analyze_current_prices()

        @function_tool
        def calculate_optimal_price(
            product_name: str,
            base_cost: float,
            target_margin: float = 30.0,
            demand_factor: float = 1.0,
        ) -> str:
            return self._calculate_optimal_price(
                product_name, base_cost, target_margin, demand_factor
            )

        @function_tool
        def recommend_price_adjustment(product_name: str) -> str:
            return self._recommend_price_adjustment(product_name)

        @function_tool
        def apply_dynamic_pricing(product_name: str, new_price: float) -> str:
            return self._apply_dynamic_pricing(product_name, new_price)

        @function_tool
        def compare_with_competitors(product_name: str) -> str:
            return self._compare_with_competitors(product_name)

        @function_tool
        def optimize_profit_margins() -> str:
            return self._optimize_profit_margins()

        self.agent = Agent(
            name="Pricing Agent",
            instructions=(
                "You are a pricing agent that manages product pricing strategies. "
                "Your capabilities:"
                "- Analyze current pricing and profit margins"
                "- Recommend price adjustments based on demand and inventory"
                "- Implement dynamic pricing strategies"
                "- Optimize prices for maximum profit"
                "- Consider competitor pricing (simulated)"
                "Always balance profitability with competitiveness."
            ),
            model="gpt-4o",
            tools=[
                analyze_current_prices,
                calculate_optimal_price,
                recommend_price_adjustment,
                apply_dynamic_pricing,
                compare_with_competitors,
                optimize_profit_margins,
            ],
        )
    
    def _analyze_current_prices(self) -> str:
        """Analyze current pricing structure and profit margins."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                name,
                purchase_price,
                selling_price,
                (selling_price - purchase_price) as profit_per_unit,
                ((selling_price - purchase_price) / purchase_price * 100) as margin_percentage,
                quantity_on_hand
            FROM products
            ORDER BY margin_percentage DESC
        """)
        
        price_analysis = []
        for row in cursor.fetchall():
            price_analysis.append({
                "product": row[0],
                "purchase_price": row[1],
                "selling_price": row[2],
                "profit_per_unit": round(row[3], 2),
                "margin_percentage": round(row[4], 2),
                "stock_level": row[5],
                "pricing_status": "optimal" if 20 <= row[4] <= 40 else "needs_review"
            })
        
        conn.close()
        
        return json.dumps({
            "price_analysis": price_analysis,
            "average_margin": sum(p["margin_percentage"] for p in price_analysis) / len(price_analysis) if price_analysis else 0
        }, indent=2)
    
    def _calculate_optimal_price(self, product_name: str, 
                                 base_cost: float,
                                 target_margin: float = 30.0,
                                 demand_factor: float = 1.0) -> str:
        """Calculate optimal price based on cost, target margin, and demand."""
        # Base price with target margin
        base_price = base_cost * (1 + target_margin / 100)
        
        # Adjust for demand (higher demand = can charge more)
        demand_adjusted_price = base_price * demand_factor
        
        # Adjust for inventory level (low stock = premium pricing)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT quantity_on_hand FROM products WHERE name = ?", (product_name,))
        result = cursor.fetchone()
        conn.close()
        
        inventory_factor = 1.0
        if result:
            stock_level = result[0]
            if stock_level < 5:
                inventory_factor = 1.1  # 10% premium for low stock
            elif stock_level > 50:
                inventory_factor = 0.95  # 5% discount for high stock
        
        optimal_price = demand_adjusted_price * inventory_factor
        
        return json.dumps({
            "product": product_name,
            "base_cost": base_cost,
            "target_margin": target_margin,
            "demand_factor": demand_factor,
            "inventory_factor": inventory_factor,
            "optimal_price": round(optimal_price, 2),
            "calculated_margin": round((optimal_price - base_cost) / base_cost * 100, 2)
        }, indent=2)
    
    def _recommend_price_adjustment(self, product_name: str) -> str:
        """Recommend price adjustments for a specific product."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT purchase_price, selling_price, quantity_on_hand 
            FROM products 
            WHERE name = ?
        """, (product_name,))
        
        result = cursor.fetchone()
        if not result:
            return json.dumps({"error": f"Product {product_name} not found"})
        
        purchase_price, current_price, stock = result
        current_margin = (current_price - purchase_price) / purchase_price * 100
        
        # Determine if price needs adjustment
        recommendations = []
        
        if stock < 5 and current_margin < 35:
            # Low stock, increase price
            new_price = purchase_price * 1.35
            recommendations.append({
                "action": "increase",
                "reason": "Low stock level",
                "current_price": current_price,
                "recommended_price": round(new_price, 2),
                "expected_margin": round((new_price - purchase_price) / purchase_price * 100, 2)
            })
        elif stock > 50 and current_margin > 25:
            # High stock, decrease price to move inventory
            new_price = purchase_price * 1.20
            recommendations.append({
                "action": "decrease",
                "reason": "High stock level - promote sales",
                "current_price": current_price,
                "recommended_price": round(new_price, 2),
                "expected_margin": round((new_price - purchase_price) / purchase_price * 100, 2)
            })
        elif current_margin < 20:
            # Low margin, increase price
            new_price = purchase_price * 1.30
            recommendations.append({
                "action": "increase",
                "reason": "Low profit margin",
                "current_price": current_price,
                "recommended_price": round(new_price, 2),
                "expected_margin": round((new_price - purchase_price) / purchase_price * 100, 2)
            })
        else:
            recommendations.append({
                "action": "maintain",
                "reason": "Price is optimal",
                "current_price": current_price,
                "current_margin": round(current_margin, 2)
            })
        
        conn.close()
        
        return json.dumps({
            "product": product_name,
            "recommendations": recommendations
        }, indent=2)
    
    def _apply_dynamic_pricing(self, product_name: str, new_price: float) -> str:
        """Apply new price to a product."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get current price
        cursor.execute("SELECT selling_price FROM products WHERE name = ?", (product_name,))
        result = cursor.fetchone()
        
        if not result:
            return json.dumps({"error": f"Product {product_name} not found"})
        
        old_price = result[0]
        
        # Update price
        cursor.execute("""
            UPDATE products 
            SET selling_price = ? 
            WHERE name = ?
        """, (new_price, product_name))
        
        conn.commit()
        conn.close()
        
        return json.dumps({
            "product": product_name,
            "old_price": old_price,
            "new_price": new_price,
            "price_change": round(new_price - old_price, 2),
            "price_change_percentage": round((new_price - old_price) / old_price * 100, 2),
            "status": "updated"
        }, indent=2)
    
    def _compare_with_competitors(self, product_name: str) -> str:
        """Compare pricing with competitors (simulated)."""
        # In production, this would call competitor price APIs
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT selling_price FROM products WHERE name = ?", (product_name,))
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return json.dumps({"error": f"Product {product_name} not found"})
        
        our_price = result[0]
        
        # Simulate competitor prices (in reality, would fetch from competitor APIs)
        competitor_prices = {
            "competitor_a": our_price * 0.95,
            "competitor_b": our_price * 1.05,
            "competitor_c": our_price * 1.02
        }
        
        average_competitor_price = sum(competitor_prices.values()) / len(competitor_prices)
        price_difference = our_price - average_competitor_price
        competitiveness = "competitive" if abs(price_difference) < our_price * 0.05 else "needs_adjustment"
        
        return json.dumps({
            "product": product_name,
            "our_price": our_price,
            "competitor_prices": competitor_prices,
            "average_competitor_price": round(average_competitor_price, 2),
            "price_difference": round(price_difference, 2),
            "competitiveness": competitiveness,
            "recommendation": "decrease" if price_difference > our_price * 0.05 else "maintain" if abs(price_difference) < our_price * 0.05 else "increase"
        }, indent=2)
    
    def _optimize_profit_margins(self) -> str:
        """Optimize profit margins across all products."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT name, purchase_price, selling_price, quantity_on_hand 
            FROM products
        """)
        
        optimizations = []
        for row in cursor.fetchall():
            product_name, cost, current_price, stock = row
            current_margin = (current_price - cost) / cost * 100
            
            # Calculate optimal price
            optimal_price_info = json.loads(
                self._calculate_optimal_price(product_name, cost, target_margin=30.0)
            )
            optimal_price = optimal_price_info["optimal_price"]
            
            if abs(optimal_price - current_price) > current_price * 0.05:  # 5% threshold
                optimizations.append({
                    "product": product_name,
                    "current_price": current_price,
                    "optimal_price": optimal_price,
                    "potential_increase": round((optimal_price - current_price) * stock, 2),
                    "action": "adjust"
                })
        
        conn.close()
        
        total_potential_increase = sum(opt["potential_increase"] for opt in optimizations)
        
        return json.dumps({
            "optimizations": optimizations,
            "total_potential_increase": round(total_potential_increase, 2),
            "products_to_optimize": len(optimizations)
        }, indent=2)
    
    async def run_task(self, message: str) -> str:
        """Execute a pricing task."""
        result = await Runner.run(self.agent, message)
        return result.final_output