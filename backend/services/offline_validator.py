import os
import sys
import sqlite3
import re
from pathlib import Path
from typing import Dict, Any, List

# Load config settings safely
from backend.config import (
    OLLAMA_TEXT_MODEL, OLLAMA_CODE_MODEL, OLLAMA_VISION_MODEL, OLLAMA_EMBED_MODEL,
    INDEX_DIR, DOCUMENTS_DIR, UPLOADS_DIR, OUTPUTS_DIR, LOGS_DIR, AUDIT_DB_PATH,
    BASE_DIR
)
from llm.ollama_client import OllamaClient
from sandbox.docker_runner import DockerSandboxRunner

class OfflineDependencyValidator:
    @classmethod
    def get_external_tcp_connections(cls) -> int:
        """
        Counts active non-loopback, non-private external TCP connections at the OS level.
        Does NOT initiate any outbound network probes.
        """
        external_conn_count = 0
        try:
            import psutil
            for conn in psutil.net_connections(kind="inet"):
                if conn.status == "ESTABLISHED" and conn.raddr:
                    r_ip = str(conn.raddr.ip)
                    if not (r_ip.startswith("127.") or r_ip == "::1" or r_ip.startswith("10.") or r_ip.startswith("192.168.") or (r_ip.startswith("172.") and 16 <= int(r_ip.split(".")[1]) <= 31) or r_ip == "0.0.0.0"):
                        external_conn_count += 1
        except Exception:
            try:
                import subprocess
                res = subprocess.run(["netstat", "-n", "-p", "tcp"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=1.0)
                if res.returncode == 0:
                    for line in res.stdout.splitlines():
                        if "ESTABLISHED" in line:
                            parts = line.split()
                            if len(parts) >= 3:
                                remote = parts[2]
                                ip = remote.rsplit(":", 1)[0]
                                if ip and not (ip.startswith("127.") or ip == "[::1]" or ip.startswith("10.") or ip.startswith("192.168.") or ip == "0.0.0.0"):
                                    external_conn_count += 1
            except Exception:
                pass
        return external_conn_count

    @classmethod
    def check_network_status(cls) -> Dict[str, Any]:
        """
        Genuinely measures Internet connectivity and active external TCP connections.
        Uses local OS socket route table check to detect active outbound connectivity without sending network packets.
        """
        external_conn_count = cls.get_external_tcp_connections()

        internet_connected = False
        import socket
        try:
            # UDP socket connect queries kernel routing table for default route (zero packets sent)
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(0.5)
            s.connect(("8.8.8.8", 53))
            local_ip = s.getsockname()[0]
            s.close()
            if local_ip and not local_ip.startswith("127."):
                internet_connected = True
        except Exception:
            internet_connected = (external_conn_count > 0)

        from backend.services.network_tracker import NetworkRequestTracker
        tracked_calls = NetworkRequestTracker.get_external_calls_count()

        return {
            "internet": "CONNECTED" if internet_connected else "DISCONNECTED",
            "is_offline": not internet_connected,
            "external_tcp_connections": external_conn_count,
            "measured_external_api_calls": tracked_calls,
            "external_api_calls": tracked_calls
        }

    @classmethod
    def validate_all(cls) -> Dict[str, Any]:
        checks = {}
        missing = []

        # 0. Live Network & Application External Dependency Status
        net_status = cls.check_network_status()
        checks["internet_connection"] = net_status["internet"]
        checks["external_tcp_connections"] = net_status["external_tcp_connections"]
        checks["app_external_dependency"] = "NONE DETECTED [OK]" if net_status["measured_external_api_calls"] == 0 else f"{net_status['measured_external_api_calls']} calls detected"

        # 1. Local LLM runtime available
        ollama_running = OllamaClient.is_healthy()
        checks["ollama"] = "OK" if ollama_running else "MISSING"
        if not ollama_running:
            missing.append("Ollama local service is not running or unreachable at local port 11434.")

        # 2-5. Required models
        for name, model_key in [
            ("text_model", OLLAMA_TEXT_MODEL),
            ("code_model", OLLAMA_CODE_MODEL),
            ("vision_model", OLLAMA_VISION_MODEL),
            ("embedding_model", OLLAMA_EMBED_MODEL)
        ]:
            if ollama_running:
                avail = OllamaClient.is_model_available(model_key)
                checks[name] = "OK" if avail else "MISSING"
                if not avail:
                    missing.append(f"Ollama model '{model_key}' is not downloaded/available locally.")
            else:
                checks[name] = "MISSING"
                missing.append(f"Ollama model '{model_key}' check skipped (Ollama unreachable).")

        # 6. OCR Python package available
        try:
            import easyocr
            has_easyocr_package = True
        except ImportError:
            has_easyocr_package = False
        checks["ocr_package"] = "OK" if has_easyocr_package else "MISSING"
        if not has_easyocr_package:
            missing.append("Python package 'easyocr' is not installed.")

        # 7. OCR model files available locally in ~/.EasyOCR/model
        easyocr_model_dir = Path.home() / ".EasyOCR" / "model"
        has_ocr_models = easyocr_model_dir.exists() and any(easyocr_model_dir.glob("*.pth"))
        checks["ocr_models"] = "OK" if has_ocr_models else "MISSING"
        if not has_ocr_models:
            missing.append("Required EasyOCR model files (.pth) are missing in ~/.EasyOCR/model. Run scripts/setup_ocr_models.bat while online.")

        # 8. Docker sandbox availability (CLI & Engine status)
        docker_cli = DockerSandboxRunner.is_cli_installed()
        docker_engine = DockerSandboxRunner.is_engine_running()
        if docker_engine:
            checks["docker"] = "OK"
        elif docker_cli:
            checks["docker"] = "ENGINE_NOT_RUNNING"
            missing.append("Docker Desktop is installed but Docker Engine is not running. Launch Docker Desktop from Start menu.")
        else:
            checks["docker"] = "CLI_MISSING"
            missing.append("Docker Desktop / CLI is not installed or not in system PATH.")

        # 9. Required Docker sandbox image available locally
        docker_image_ok = DockerSandboxRunner.is_image_available_locally("python:3.10-slim") if docker_engine else False
        checks["docker_image"] = "OK" if docker_image_ok else ("MISSING" if docker_engine else "UNAVAILABLE")
        if docker_engine and not docker_image_ok:
            missing.append("Required Docker sandbox image 'python:3.10-slim' is missing locally. Run scripts/setup_docker_sandbox.bat.")

        # 10. FAISS/vector database index exists
        faiss_exists = (INDEX_DIR / "faiss.index").exists()
        checks["rag_index"] = "OK" if faiss_exists else "MISSING"
        if not faiss_exists:
            missing.append("FAISS vector database index file is missing.")

        # 11. Knowledge base exists
        kb_exists = DOCUMENTS_DIR.exists()
        checks["sop_knowledge_base"] = "OK" if kb_exists else "MISSING"
        if not kb_exists:
            missing.append("SOP knowledge base document directory is missing.")

        # 12. SOP documents are indexed
        metadata_exists = (INDEX_DIR / "metadata.json").exists()
        has_indexed_docs = False
        if metadata_exists:
            try:
                import json
                with open(INDEX_DIR / "metadata.json", "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list) and len(data) > 0:
                        has_indexed_docs = True
            except Exception:
                pass
        checks["sop_indexed"] = "OK" if has_indexed_docs else "MISSING"
        if not has_indexed_docs:
            missing.append("SOP documents are not parsed or indexed in the RAG repository.")

        # 13. Frontend CSS is local
        frontend_dir = BASE_DIR / "frontend"
        css_local = (frontend_dir / "style.css").exists()
        checks["frontend_css"] = "OK" if css_local else "MISSING"
        if not css_local:
            missing.append("Frontend CSS file 'style.css' is missing.")

        # 14. Frontend JS is local
        js_local = (frontend_dir / "tailwind.js").exists()
        checks["frontend_js"] = "OK" if js_local else "MISSING"
        if not js_local:
            missing.append("Frontend Tailwind script file 'tailwind.js' is missing.")

        # 15. No remote CDN URLs exist in frontend files
        no_cdns = True
        index_html = frontend_dir / "index.html"
        if index_html.exists():
            content = index_html.read_text(encoding="utf-8")
            urls = re.findall(r'(?:src|href)=["\'](http[s]?://[^"\']+)["\']', content)
            for url in urls:
                if not ("127.0.0.1" in url or "localhost" in url or "schema.org" in url):
                    no_cdns = False
                    missing.append(f"External CDN dependency detected in index.html: {url}")
        checks["frontend_no_cdns"] = "OK" if no_cdns else "MISSING"

        # 16. Audit database is writable
        audit_writable = False
        try:
            LOGS_DIR.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(AUDIT_DB_PATH) as conn:
                cursor = conn.cursor()
                cursor.execute("CREATE TABLE IF NOT EXISTS test_write (id INTEGER PRIMARY KEY)")
                cursor.execute("DROP TABLE test_write")
                conn.commit()
            audit_writable = True
        except Exception as e:
            missing.append(f"Audit database is not writable: {str(e)}")
        checks["audit_database"] = "OK" if audit_writable else "MISSING"

        # 17. Required workspace directories are writable
        dirs_writable = True
        for d in [UPLOADS_DIR, OUTPUTS_DIR]:
            try:
                d.mkdir(parents=True, exist_ok=True)
                test_file = d / ".test_write"
                test_file.write_text("test")
                test_file.unlink()
            except Exception as e:
                dirs_writable = False
                missing.append(f"Directory '{d.name}' is not writable: {str(e)}")
        checks["workspace_writable"] = "OK" if dirs_writable else "MISSING"

        # Summarize status
        status = "READY_OFFLINE" if not missing else "OFFLINE_DEPENDENCY_MISSING"
        return {
            "status": status,
            "network": net_status,
            "checks": checks,
            "missing_dependencies": missing
        }

    @classmethod
    def validate_for_task(cls, routing: Dict[str, Any], file_names: List[str]) -> Dict[str, Any]:
        """
        Task-aware offline dependency validator.
        Evaluates ONLY the dependencies genuinely required for the specific task:
        - Document/PPT/Excel tasks require text model + RAG index (and vision model if images present).
        - Coding tasks require code model + Docker sandbox + image.
        - Vision tasks require vision model.
        """
        all_res = cls.validate_all()
        checks = all_res["checks"]
        missing = []

        task_type = routing.get("task_type", "document_analysis")
        has_code = routing.get("has_code", False) or task_type == "coding_task"
        visual_detected = routing.get("visual_detected", False) or any(
            Path(f).suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff"} for f in file_names
        )

        # 1. Base requirements for all tasks
        if checks.get("ollama") != "OK":
            missing.append("Ollama local service is not running or unreachable at local port 11434.")
        if checks.get("audit_database") != "OK":
            missing.append("Audit database is not writable.")
        if checks.get("workspace_writable") != "OK":
            missing.append("Workspace directories are not writable.")

        # 2. Coding Workflow Requirements
        if has_code:
            if checks.get("code_model") != "OK":
                missing.append(f"Ollama code model '{OLLAMA_CODE_MODEL}' is not available locally.")
            if checks.get("docker") != "OK":
                missing.append("Docker engine is not running or unavailable. Code sandbox disabled.")
            if checks.get("docker_image") != "OK":
                missing.append("Required Docker sandbox image 'python:3.10-slim' is missing locally.")

        # 3. Document / Presentation / Spreadsheet Workflow Requirements
        if task_type in ("document_analysis", "multi_modal_inspection", "spreadsheet_task", "presentation_task"):
            if checks.get("text_model") != "OK":
                missing.append(f"Ollama text model '{OLLAMA_TEXT_MODEL}' is not available locally.")
            if checks.get("rag_index") != "OK":
                missing.append("FAISS vector database index file is missing.")
            if checks.get("sop_knowledge_base") != "OK":
                missing.append("SOP knowledge base document directory is missing.")

        # 4. Multimodal / Vision Requirements (if task actually contains visual media)
        if visual_detected or task_type == "vision_analysis":
            if checks.get("vision_model") != "OK" and checks.get("ocr_package") != "OK":
                missing.append(f"Ollama vision model '{OLLAMA_VISION_MODEL}' and OCR package are both unavailable for image analysis.")

        status = "READY_OFFLINE" if not missing else "OFFLINE_DEPENDENCY_MISSING"
        return {
            "status": status,
            "network": all_res["network"],
            "checks": {k: v for k, v in checks.items()},
            "missing_dependencies": missing
        }

