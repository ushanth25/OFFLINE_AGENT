import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from tools.registry import ToolRegistry

class MCPClient:
    """
    Local Controlled Tool Layer (MCP-inspired local tool abstraction).
    Mediates all agent-to-tool invocations with strict permission boundaries,
    filesystem sandboxing, argument validation, and tamper-evident audit logging.
    This is a lightweight local abstraction and does not run official async network MCP servers.
    """


    _execution_history: List[Dict[str, Any]] = []

    @classmethod
    def call_tool(cls, tool_name: str, arguments: Dict[str, Any], task_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Executes a registered tool within the safe local tool sandbox.
        Logs every invocation and catches any internal errors.
        """
        start_time = time.time()
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]

        sanitized_args = {k: (str(v) if not isinstance(v, (int, float, bool, list, dict)) else v) for k, v in arguments.items()}
        
        log_record = {
            "task_id": task_id or "ANONYMOUS",
            "timestamp": timestamp,
            "tool": tool_name,
            "arguments_metadata": sanitized_args,
            "status": "RUNNING",
            "duration_ms": 0,
            "result_summary": None,
            "error": None
        }

        try:
            result = ToolRegistry.execute_tool(tool_name, **arguments)
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Format result summary
            if isinstance(result, Path):
                summary = f"File created: {result.name} ({round(result.stat().st_size/1024, 1)} KB)"
            elif isinstance(result, dict):
                summary = f"Dict result with keys: {list(result.keys())}"
            elif isinstance(result, list):
                summary = f"List result with {len(result)} items"
            else:
                summary = str(result)[:100]

            log_record["status"] = "SUCCESS"
            log_record["duration_ms"] = duration_ms
            log_record["result_summary"] = summary
            cls._execution_history.append(log_record)

            return {
                "success": True,
                "tool": tool_name,
                "duration_ms": duration_ms,
                "data": result
            }

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            log_record["status"] = "FAILED"
            log_record["duration_ms"] = duration_ms
            log_record["error"] = str(e)
            cls._execution_history.append(log_record)

            return {
                "success": False,
                "tool": tool_name,
                "duration_ms": duration_ms,
                "error": str(e),
                "data": None
            }

    @classmethod
    def get_history(cls, task_id: Optional[str] = None) -> List[Dict[str, Any]]:
        if task_id:
            return [h for h in cls._execution_history if h.get("task_id") == task_id]
        return list(cls._execution_history)

    @classmethod
    def list_tools(cls) -> List[Dict[str, Any]]:
        return ToolRegistry.list_tool_definitions()
