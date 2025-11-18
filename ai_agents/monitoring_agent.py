import sqlite3
import json
import time
from typing import Dict, List, Any
from datetime import datetime, timedelta
from collections import defaultdict
from agents import Agent, function_tool, Runner

class MonitoringAgent:
    """
    Monitors system health, performance, and agent activities.
    Provides observability and metrics collection.
    """
    
    def __init__(self, db_path: str = "database/inventory.db"):
        self.db_path = db_path
        self.metrics = defaultdict(list)
        self.agent_performance = {}

        @function_tool
        def track_agent_performance(
            agent_name: str,
            task: str,
            execution_time: float,
            status: str,
            error: str | None = None,
        ) -> str:
            return self._track_agent_performance_internal(
                agent_name, task, execution_time, status, error
            )

        @function_tool
        def get_system_metrics() -> str:
            return self._get_system_metrics_internal()

        @function_tool
        def check_database_health() -> str:
            return self._check_database_health_internal()

        @function_tool
        def generate_performance_report(time_period: str = "24h") -> str:
            return self._generate_performance_report_internal(time_period)

        @function_tool
        def detect_anomalies() -> str:
            return self._detect_anomalies_internal()

        @function_tool
        def get_agent_statistics(agent_name: str) -> str:
            return self._get_agent_statistics_internal(agent_name)

        self.agent = Agent(
            name="Monitoring Agent",
            instructions=(
                "You are a monitoring agent that tracks system performance and health. "
                "Your capabilities:"
                "- Track agent execution times and success rates"
                "- Monitor database performance"
                "- Collect system metrics"
                "- Generate performance reports"
                "- Alert on anomalies"
                "Provide clear, actionable insights."
            ),
            model="gpt-4o",
            tools=[
                track_agent_performance,
                get_system_metrics,
                check_database_health,
                generate_performance_report,
                detect_anomalies,
                get_agent_statistics,
            ],
        )
    
    def _track_agent_performance_internal(self, agent_name: str, 
                                          task: str,
                                          execution_time: float,
                                          status: str,
                                          error: str | None = None) -> str:
        """Track performance metrics for an agent execution."""
        timestamp = datetime.now().isoformat()
        
        performance_record = {
            "agent_name": agent_name,
            "task": task,
            "execution_time": execution_time,
            "status": status,
            "error": error,
            "timestamp": timestamp
        }
        
        if agent_name not in self.agent_performance:
            self.agent_performance[agent_name] = {
                "total_executions": 0,
                "successful_executions": 0,
                "failed_executions": 0,
                "average_execution_time": 0,
                "execution_history": []
            }
        
        agent_stats = self.agent_performance[agent_name]
        agent_stats["total_executions"] += 1
        agent_stats["execution_history"].append(performance_record)
        
        if status == "success":
            agent_stats["successful_executions"] += 1
        else:
            agent_stats["failed_executions"] += 1
        
        # Update average execution time
        total_time = sum(exec["execution_time"] for exec in agent_stats["execution_history"])
        agent_stats["average_execution_time"] = total_time / len(agent_stats["execution_history"])
        
        # Keep only last 100 records
        if len(agent_stats["execution_history"]) > 100:
            agent_stats["execution_history"] = agent_stats["execution_history"][-100:]
        
        return json.dumps({
            "status": "tracked",
            "agent_name": agent_name,
            "performance_record": performance_record
        }, indent=2)

    def _get_system_metrics_internal(self) -> str:
        """Get current system metrics."""
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "total_agents": len(self.agent_performance),
            "total_executions": sum(
                stats["total_executions"] 
                for stats in self.agent_performance.values()
            ),
            "success_rate": self._calculate_success_rate(),
            "average_execution_time": self._calculate_average_execution_time(),
            "agents": {}
        }
        
        for agent_name, stats in self.agent_performance.items():
            metrics["agents"][agent_name] = {
                "total_executions": stats["total_executions"],
                "successful_executions": stats["successful_executions"],
                "failed_executions": stats["failed_executions"],
                "success_rate": (
                    stats["successful_executions"] / stats["total_executions"] * 100 
                    if stats["total_executions"] > 0 else 0
                ),
                "average_execution_time": stats["average_execution_time"]
            }
        
        return json.dumps(metrics, indent=2)

    def _check_database_health_internal(self) -> str:
        """Check database health and performance."""
        try:
            start_time = time.time()
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Check connection
            cursor.execute("SELECT 1")
            connection_time = time.time() - start_time
            
            # Check table count
            cursor.execute("SELECT COUNT(*) FROM products")
            product_count = cursor.fetchone()[0]
            
            # Check database size (approximate)
            cursor.execute("SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()")
            db_size = cursor.fetchone()[0]
            
            conn.close()
            
            return json.dumps({
                "status": "healthy",
                "connection_time_ms": round(connection_time * 1000, 2),
                "product_count": product_count,
                "database_size_bytes": db_size,
                "database_size_mb": round(db_size / (1024 * 1024), 2)
            }, indent=2)
        
        except Exception as e:
            return json.dumps({
                "status": "unhealthy",
                "error": str(e)
            }, indent=2)

    def _generate_performance_report_internal(self, time_period: str = "24h") -> str:
        """Generate a performance report for a time period."""
        # Parse time period
        hours = 24
        if time_period.endswith("h"):
            hours = int(time_period[:-1])
        elif time_period.endswith("d"):
            hours = int(time_period[:-1]) * 24
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        # Filter executions within time period
        period_executions = []
        for agent_name, stats in self.agent_performance.items():
            for execution in stats["execution_history"]:
                exec_time = datetime.fromisoformat(execution["timestamp"])
                if exec_time >= cutoff_time:
                    period_executions.append(execution)
        
        # Calculate metrics
        total_executions = len(period_executions)
        successful = sum(1 for e in period_executions if e["status"] == "success")
        failed = total_executions - successful
        avg_time = sum(e["execution_time"] for e in period_executions) / total_executions if total_executions > 0 else 0
        
        report = {
            "period": time_period,
            "start_time": cutoff_time.isoformat(),
            "end_time": datetime.now().isoformat(),
            "total_executions": total_executions,
            "successful_executions": successful,
            "failed_executions": failed,
            "success_rate": round(successful / total_executions * 100, 2) if total_executions > 0 else 0,
            "average_execution_time": round(avg_time, 2),
            "executions_by_agent": self._group_by_agent(period_executions)
        }
        
        return json.dumps(report, indent=2)

    def _detect_anomalies_internal(self) -> str:
        """Detect anomalies in agent performance."""
        anomalies = []
        
        for agent_name, stats in self.agent_performance.items():
            # Check for high failure rate
            if stats["total_executions"] > 10:
                failure_rate = stats["failed_executions"] / stats["total_executions"]
                if failure_rate > 0.2:  # 20% failure rate threshold
                    anomalies.append({
                        "type": "high_failure_rate",
                        "agent": agent_name,
                        "failure_rate": round(failure_rate * 100, 2),
                        "severity": "high"
                    })
            
            # Check for slow execution
            if stats["average_execution_time"] > 10.0:  # 10 seconds threshold
                anomalies.append({
                    "type": "slow_execution",
                    "agent": agent_name,
                    "average_time": round(stats["average_execution_time"], 2),
                    "severity": "medium"
                })
            
            # Check for recent failures
            recent_failures = [
                e for e in stats["execution_history"][-10:]
                if e["status"] == "failed"
            ]
            if len(recent_failures) >= 3:
                anomalies.append({
                    "type": "recent_failures",
                    "agent": agent_name,
                    "recent_failures": len(recent_failures),
                    "severity": "high"
                })
        
        return json.dumps({
            "anomalies_detected": len(anomalies),
            "anomalies": anomalies
        }, indent=2)

    def _get_agent_statistics_internal(self, agent_name: str) -> str:
        """Get detailed statistics for a specific agent."""
        if agent_name not in self.agent_performance:
            return json.dumps({"error": f"Agent {agent_name} not found"})
        
        stats = self.agent_performance[agent_name]
        
        return json.dumps({
            "agent_name": agent_name,
            "total_executions": stats["total_executions"],
            "successful_executions": stats["successful_executions"],
            "failed_executions": stats["failed_executions"],
            "success_rate": round(
                stats["successful_executions"] / stats["total_executions"] * 100, 2
            ) if stats["total_executions"] > 0 else 0,
            "average_execution_time": round(stats["average_execution_time"], 2),
            "recent_executions": stats["execution_history"][-10:]
        }, indent=2)
    
    def _calculate_success_rate(self) -> float:
        """Calculate overall success rate across all agents."""
        total = sum(stats["total_executions"] for stats in self.agent_performance.values())
        successful = sum(stats["successful_executions"] for stats in self.agent_performance.values())
        return round(successful / total * 100, 2) if total > 0 else 0
    
    def _calculate_average_execution_time(self) -> float:
        """Calculate average execution time across all agents."""
        all_times = []
        for stats in self.agent_performance.values():
            all_times.extend([e["execution_time"] for e in stats["execution_history"]])
        return round(sum(all_times) / len(all_times), 2) if all_times else 0
    
    def _group_by_agent(self, executions: List[Dict]) -> Dict:
        """Group executions by agent name."""
        grouped = defaultdict(lambda: {"count": 0, "successful": 0, "failed": 0})
        for execution in executions:
            agent_name = execution["agent_name"]
            grouped[agent_name]["count"] += 1
            if execution["status"] == "success":
                grouped[agent_name]["successful"] += 1
            else:
                grouped[agent_name]["failed"] += 1
        return dict(grouped)
    
    async def run_task(self, message: str) -> str:
        """Execute a monitoring task."""
        result = await Runner.run(self.agent, message)
        return result.final_output
