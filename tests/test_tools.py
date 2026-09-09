from tools.registry import ToolRegistry
from tools.code_tools import CodeTools
from mcp.client import MCPClient

def test_tool_registry():
    tools = ToolRegistry.list_available_tools()
    assert "extract_text" in tools
    assert "create_docx" in tools
    assert "calculate" in tools

def test_mcp_client_calculation():
    res = MCPClient.call_tool("calculate", {"expression": "100 * 2.5 + 50"})
    assert res["success"] is True
    assert res["data"]["result"] == 300.0
