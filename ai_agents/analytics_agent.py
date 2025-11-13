import _sqlite3
import json
import sqlite3
from typing import List, Dict, Any, Optional
from detetime import datetime, timedelta
from agents import Agent, function_tool, Runner, result

class AnalyticsAgent:
    """
    Generates insights and reports from inventory data.
    Can create SQL queries from natural language and analyze results.
    """

    def __init__(self, db_path: str = "database/inventory.db"):
        self.db_path = db_path
        self.agent = Agent(
            name="Analytics Agent",
            instructions=(
                "You are an analytics agent that provides data insights and reports."
                "Your capabilities:"
                "- Generate SQL queries from natural language questions"
                "- Execute queries and analyze results"
                "- Create summary reports with key metrics"
                "- Identify trends and patterns in data"
                "- Provide actionable recommendations"
                "Always present data in a clear, structured format."
            ),
            model="gpt-4o",
            tools=[
                self._query_inventory,
                self._get_product_statistics,
                self._analyze_sales_trends,
                self._generate_report,
                self._identify_low_stock,
                self._calculate_profit_margins
            ]
        )

@function_tool
def _query_inventory(self, query_description: str) -> str:
    """Execute a custom SQL query based on natural language description."""
    # Map common questions to SQL queries
    query_map = {
        "total products": "SELECT COUNT(*) as total FROM products",
        "low stock": "SELECT * FROM products WHERE quantity_on_hand < 10",
        "all products": "SELECT * FROM products",
        "high value": "SELECT * FROM products WHERE selling_price > 1000 ORDER BY selling_price DESC"
    }

    # Generate SQL based on description
    query = None
    for key, sql in query_map.items():
        if key in query_description.lower():
            query = sql
            break

    if not query:
        # Default query
        query = "SELECT * FROM products LIMIT 10"
    
    try:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(query)

        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()

        results = []
        for row in rows:
            results.append(dict(zip(columns, row)))

        conn.close()

        return json.dumps({
            "query": query,
            "results": results,
            "count": len(results)
        }, indent=2)
    except Exception as e:
        return f"Error executing query: {str(e)}"
    
@function_tool
def _get_product_statistics(self) -> str:
    """Get comprehensive statistics about products."""
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()

    stats = {}

    # Total products
    cursor.execute("SELECT COUNT(*) FROM products")
    stats["total_products"] = cursor.fetchone()[0]

    # Total inventory value
    cursor.execute("""
        SELECT SUM(quantity_on_hand * purchase_price) as total_value
        FROM products
    """)
    stats["total_inventory_value"] = cursor.fetchone()[0]

    # Total potential revenue
    cursor.execute("""
        SELECT SUM(quantity_on_hand * selling_price) as potential_revenue
        FROM products
    """)
    stats["potential_revenue"] = cursor.fetchone()[0] or 0

    # Low stock items
    cursor.execute("SELECT COUNT(*) FROM products WHERE quantity_on_hand < 10")
    stats["low_stock_items"] = cursor.fetchone()[0]

    # Average profit margin
    cursor.execute("""
        SELECT AVG((selling_price - purchase_price) / purchase_price * 100) as avg_margin 
        FROM products
    """)
    stats["average_profit_margin"] = round(cursor.fetchone()[0] or 0, 2)
        
    conn.close()

    return json.dumps(stats, indent=2)

@function_tool
def _analyze_sales_trends(self, days: int = 30) -> str:
    """Analyze sales trends (simulated - would use actual sales data in production)."""
    # In a real system, this would query actual sales/order data
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()

    # Get current inventory vs historical (simulated)
    cursor.execute("""
        SELECT 
            name,
            quantity_on_hand as current_stock,
            (SELECT MAX(quantity_on_hand) FROM products p2 WHERE p2.name = products.name) as max_stock,
            quantity_on_hand * 100.0 / 
                (SELECT MAX(quantity_on_hand) FROM products p2 WHERE p2.name = products.name) as stock_percentage
        FROM products
    """)

    trends = []
    for row in cursor.fetchall():
        trends.append({
            "product": row[0],
            "current_stock": row[1],
            "max_stock": row[2],
            "stock_percentage": round(row[3], 2),
            "trend": "decreasing" if row[3] < 50 else "stable"
        })
        
    conn.close()

    return json.dumps({
        "analysis_period_days": days,
        "trends": trends
    }, indent=2)

@function_tool
def _generate_report(self, report_type: str) -> str:
    """Generate a comprehensive inventory report."""
    report_types = {
        "summary": self._get_product_statistics,
        "low_stock": lambda: self._query_inventory("low stock"),
        "high_value": lambda: self._query_inventory("high value"),
        "trends": lambda: self._analyze_sales_trends()
    }

    if report_type not in report_types:
        return f"Unknown report type: {report_type}. Avalilable: {list(report_types.keys())}"
    
    report_data = report_types[report_data]()

    return json.dumps({
        "report_type": report_type,
        "generated_at": datetime.now().isoformat(),
        "data": json.loads(report_data) if isinstance(report_data, str) else report_data
    }, indent=2)

@function_tool
def _identify_low_stock(self, threshold: int = 10) -> str:
    """Identify products with low stock levels."""
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name, quantity_on_hand, selling_price
        FROM products
        WHERE quantity_on_hand < ?
        ORDER BY quantity_on_hand ASC
    """, (threshold,))

    low_stock_items = []
    for row in cursor.fetchall():
        low_stock_items.append({
            "product": row[0],
            "current_stock": row[1],
            "selling_price": row[2],
            "recommendation": f"Reorder {threshold * 2 - row[1]} units"
        })
    
    conn.close()

    return json.dumps({
        "threshold": threshold,
        "low_stock_count": len(low_stock_items),
        "items": low_stock_items
    }, indent=2)

@function_tool
def _calculate_profit_mergins(self) -> str:
    """Calculate profit margins for all products."""
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 
            name,
            purchase_price,
            selling_price,
            (selling_price - purchase_price) as profit_per_unit,
            ((selling_price - purchase_price) / purchase_price * 100) as margin_percentage,
            quantity_on_hand,
            ((selling_price - purchase_price) * quantity_on_hand) as total_potential_profit
        FROM products
        ORDER BY margin_percentage DESC
    """)

    margins = []
    for row in cursor.fetchall():
        margins.append({
            "product": row[0],
            "purchase_price": row[1],
            "selling_price": row[2],
            "profit_per_unit": round(row[3], 2),
            "margin_percentage": round(row[4], 2),
            "quantity_on_hand": row[5],
            "total_potential_profit": round(row[6], 2)
        })

    conn.close()

    return json.dumps({
        "profit_margins": margins,
        "total_potential_profit": sum(m["total_potential_profit"] for m in margins)
    }, indent=2) 

async def run_task(self, message: str) -> str:
    """Execute an analytics task."""
    result = await Runner.run(self.agent, message)
    return result.final_output
