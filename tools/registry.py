from typing import Dict, Any, Callable, List
from tools.file_tools import FileTools
from tools.document_tools import DocumentTools
from tools.knowledge_tools import KnowledgeTools
from tools.code_tools import CodeTools

class ToolRegistry:
    _tools: Dict[str, Callable] = {}

    @classmethod
    def register_defaults(cls):
        cls._tools = {
            # Filesystem & Workspace
            "read_file": FileTools.read_document,
            "read_document": FileTools.read_document,
            "write_file": FileTools.write_file,
            "list_workspace_files": FileTools.list_files,
            "list_files": FileTools.list_files,
            
            # Document & Media Ingestion
            "extract_text": DocumentTools.extract_text,
            "ocr_document": DocumentTools.ocr_document,
            
            # Generation Tools
            "create_docx": DocumentTools.generate_docx,
            "generate_docx": DocumentTools.generate_docx,
            "create_xlsx": DocumentTools.generate_xlsx,
            "generate_xlsx": DocumentTools.generate_xlsx,
            "create_pptx": DocumentTools.generate_pptx,
            "generate_pptx": DocumentTools.generate_pptx,
            
            # RAG & Calculations
            "search_knowledge_base": KnowledgeTools.search_knowledge,
            "search_knowledge": KnowledgeTools.search_knowledge,
            "calculate": KnowledgeTools.calculate,
            
            # Code & Sandbox
            "run_python_sandboxed": CodeTools.run_python_sandboxed,
            "run_code_sandboxed": CodeTools.run_code_sandboxed,
            
            # Verifier
            "verify_document": KnowledgeTools.verify_document,
            "verify_output": KnowledgeTools.verify_output
        }

    @classmethod
    def execute_tool(cls, tool_name: str, **kwargs) -> Any:
        if not cls._tools:
            cls.register_defaults()

        if tool_name not in cls._tools:
            raise ValueError(f"Tool '{tool_name}' is not registered in safe ToolRegistry.")

        func = cls._tools[tool_name]
        return func(**kwargs)

    @classmethod
    def list_available_tools(cls) -> List[str]:
        if not cls._tools:
            cls.register_defaults()
        return list(cls._tools.keys())

    @classmethod
    def list_tool_definitions(cls) -> List[Dict[str, Any]]:
        return [
            {"name": "read_file", "description": "Reads text content from safe workspace file.", "category": "filesystem"},
            {"name": "write_file", "description": "Writes content securely inside safe workspace.", "category": "filesystem"},
            {"name": "list_workspace_files", "description": "Lists files staged in safe workspace.", "category": "filesystem"},
            {"name": "extract_text", "description": "Extracts text and page metadata from PDF, DOCX, or text files.", "category": "document"},
            {"name": "ocr_document", "description": "Runs local optical character recognition on scanned images.", "category": "vision"},
            {"name": "search_knowledge_base", "description": "Searches local FAISS vector store for relevant SOP procedures.", "category": "rag"},
            {"name": "create_docx", "description": "Generates executive-grade 9-section official DOCX report.", "category": "generation"},
            {"name": "create_xlsx", "description": "Generates styled Excel workbook with tables and formulas.", "category": "generation"},
            {"name": "create_pptx", "description": "Generates executive PowerPoint slide presentation.", "category": "generation"},
            {"name": "calculate", "description": "Executes safe mathematical formulas and numerical computations.", "category": "math"},
            {"name": "run_python_sandboxed", "description": "Executes Python code inside an isolated Docker sandbox.", "category": "code"},
            {"name": "verify_output", "description": "Verifies output file integrity and compliance checklist.", "category": "verifier"}
        ]
