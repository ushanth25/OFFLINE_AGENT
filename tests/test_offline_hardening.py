import os
import sys
import pytest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.services.storage_service import StorageService
from backend.services.offline_validator import OfflineDependencyValidator
from backend.services.network_tracker import NetworkRequestTracker
from sandbox.docker_runner import DockerSandboxRunner
from llm.vision_model import VisionModel
from rag.embeddings import LocalEmbedder
from llm.model_registry import ModelRegistry
from ocr.ocr_service import OCRService
from llm.ollama_client import OllamaClient
from fastapi.exceptions import HTTPException

# 1. Test Sibling-Prefix Path Traversal Attack
def test_sibling_prefix_path_traversal(tmp_path):
    base_dir = tmp_path / "workspace"
    base_dir.mkdir()
    
    sibling_dir = tmp_path / "workspace-secret"
    sibling_dir.mkdir()
    secret_file = sibling_dir / "secret.txt"
    secret_file.write_text("classified")

    # Attempt sibling-prefix traversal (e.g., ../workspace-secret/secret.txt)
    with pytest.raises(Exception):
        StorageService.validate_safe_path("../workspace-secret/secret.txt", base_dir)

# 2. Test Absolute & Traversal Path Escapes
def test_valid_and_traversal_paths(tmp_path):
    base_dir = tmp_path / "workspace"
    base_dir.mkdir()
    
    # Valid relative file
    valid = StorageService.validate_safe_path("sub/file.txt", base_dir)
    assert valid.resolve().is_relative_to(base_dir.resolve())

    # Parent relative traversal
    with pytest.raises(Exception):
        StorageService.validate_safe_path("../../etc/passwd", base_dir)

    # Absolute path outside base directory
    with pytest.raises(Exception):
        if sys.platform == "win32":
            StorageService.validate_safe_path("C:/Windows/System32/cmd.exe", base_dir)
        else:
            StorageService.validate_safe_path("/etc/passwd", base_dir)

# 3. Test Docker Engine Unavailable Refusal (Host Execution Disabled)
def test_docker_unavailable_refusal(monkeypatch):
    monkeypatch.setattr(DockerSandboxRunner, "is_docker_installed", classmethod(lambda cls, *args, **kwargs: False))
    
    result = DockerSandboxRunner.run_python_code("print('hello')", timeout_seconds=2)
    assert result["success"] is False
    assert result["status"] == "UNAVAILABLE"
    assert result["sandbox"] == "UNAVAILABLE"
    assert "host code execution" in result["error"].lower()

# 4. Test Docker Sandbox Image Missing Refusal
def test_docker_image_unavailable_refusal(monkeypatch):
    monkeypatch.setattr(DockerSandboxRunner, "is_docker_installed", classmethod(lambda cls, *args, **kwargs: True))
    monkeypatch.setattr(DockerSandboxRunner, "is_image_available_locally", classmethod(lambda cls, *args, **kwargs: False))
    
    result = DockerSandboxRunner.run_python_code("print('hello')", timeout_seconds=2)
    assert result["success"] is False
    assert result["status"] == "UNAVAILABLE"
    assert result["sandbox"] == "UNAVAILABLE"
    assert "image" in result["error"].lower()

# 5. Test Mocked Network Connected State
def test_network_connected_state_mocked(monkeypatch):
    monkeypatch.setattr(OfflineDependencyValidator, "get_external_tcp_connections", classmethod(lambda cls: 1))

    net_status = OfflineDependencyValidator.check_network_status()
    assert net_status["internet"] == "CONNECTED"
    assert net_status["is_offline"] is False

# 6. Test Mocked Network Disconnected State
def test_network_disconnected_state_mocked(monkeypatch):
    import socket
    monkeypatch.setattr(OfflineDependencyValidator, "get_external_tcp_connections", classmethod(lambda cls: 0))
    def mock_connect(*args, **kwargs):
        raise OSError("Network unreachable")
    monkeypatch.setattr(socket.socket, "connect", mock_connect)

    net_status = OfflineDependencyValidator.check_network_status()
    assert net_status["internet"] == "DISCONNECTED"
    assert net_status["is_offline"] is True

# 7. Test External Connection Count & Outbound Accounting
def test_external_connection_count_and_tracker():
    NetworkRequestTracker.reset()
    assert NetworkRequestTracker.get_external_calls_count() == 0

    NetworkRequestTracker.record_external_call()
    assert NetworkRequestTracker.get_external_calls_count() == 1
    NetworkRequestTracker.reset()

    net_status = OfflineDependencyValidator.check_network_status()
    assert "external_tcp_connections" in net_status
    assert isinstance(net_status["external_tcp_connections"], int)
    assert "measured_external_api_calls" in net_status

# 8. Test Truthful Model Registry Reporting (When Ollama is Offline)
def test_model_registry_offline_truthful(monkeypatch):
    monkeypatch.setattr(OllamaClient, "is_healthy", classmethod(lambda cls, force_refresh=False: False))
    
    models = ModelRegistry.get_models_dict()
    for m_key, m_info in models.items():
        if m_info.get("framework") == "Built-in Rule Engine":
            assert "Deterministic" in m_info["status"] or "ONLINE" in m_info["status"]
        else:
            assert m_info["status"] == "NOT AVAILABLE (Ollama Service Offline)"

# 9. Test OCR Model Unavailable Reporting
def test_ocr_model_unavailable_reporting(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "empty_home")
    
    status_info = OCRService.get_status()
    assert status_info["status"] == "NOT_READY"
    assert "missing" in status_info["message"].lower() or "not ready" in status_info["message"].lower()

# 10. Test Vision Model Unavailable Reporting
def test_vision_model_unavailable_reporting(monkeypatch):
    monkeypatch.setattr(OllamaClient, "is_healthy", classmethod(lambda cls, force_refresh=False: False))
    
    status = VisionModel.get_status()
    assert "NOT READY" in status

# 11. Test Embedding Model Fallback Reporting
def test_embedding_fallback_reporting(monkeypatch):
    monkeypatch.setattr(OllamaClient, "is_healthy", classmethod(lambda cls, force_refresh=False: False))
    
    status = LocalEmbedder.get_status()
    assert status["ready"] is False
    assert status["is_fallback"] is True
    assert "NOT READY" in status["status"]
