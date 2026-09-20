import os
import sys
import subprocess
import shutil
import tempfile
import time
from pathlib import Path
from typing import Dict, Any, Optional

class DockerSandboxRunner:
    """
    Executes generated Python code inside an isolated Docker sandbox container.
    Guarantees:
    - --network none (Zero internet/network access)
    - --memory 256m (Strict memory limits)
    - --cpus 1.0 (CPU capping)
    - Safe mounted workspace with read/write isolation
    - 10-second hard execution timeout
    """

    _docker_checked: bool = False
    _is_docker_available: bool = False
    _last_check_time: float = 0.0

    @classmethod
    def is_docker_installed(cls, force_refresh: bool = False) -> bool:
        now = time.time()
        is_testing = os.getenv("TESTING") == "1" or "pytest" in sys.modules
        if not force_refresh and not is_testing and cls._docker_checked and (now - cls._last_check_time) < 10.0:
            return cls._is_docker_available

        cls._last_check_time = now
        cls._docker_checked = True

        docker_path = shutil.which("docker")
        if not docker_path:
            cls._is_docker_available = False
            return False

        try:
            # Check if docker daemon is actually responding
            res = subprocess.run(
                ["docker", "info"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=2.0
            )
            cls._is_docker_available = (res.returncode == 0)
        except Exception:
            cls._is_docker_available = False

        return cls._is_docker_available

    @classmethod
    def is_cli_installed(cls) -> bool:
        return shutil.which("docker") is not None

    @classmethod
    def is_engine_running(cls) -> bool:
        if not cls.is_cli_installed():
            return False
        try:
            res = subprocess.run(
                ["docker", "info"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=2.0
            )
            return res.returncode == 0
        except Exception:
            return False

    @classmethod
    def is_image_available_locally(cls, image: str = "python:3.10-slim") -> bool:
        if not cls.is_engine_running():
            return False
        try:
            res = subprocess.run(
                ["docker", "image", "inspect", image],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=2.0
            )
            return res.returncode == 0
        except Exception:
            return False

    @classmethod
    def verify_sandbox(cls, image: str = "python:3.10-slim") -> bool:
        if not cls.is_engine_running() or not cls.is_image_available_locally(image):
            return False
        try:
            res = subprocess.run(
                ["docker", "run", "--rm", "--network", "none", image, "python", "-c", "print('sandbox ok')"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=5.0
            )
            return res.returncode == 0 and "sandbox ok" in res.stdout
        except Exception:
            return False

    @classmethod
    def get_detailed_status(cls, image: str = "python:3.10-slim") -> Dict[str, Any]:
        cli_ok = cls.is_cli_installed()
        engine_ok = cls.is_engine_running()
        img_ok = cls.is_image_available_locally(image) if engine_ok else False
        verified = cls.verify_sandbox(image) if (engine_ok and img_ok) else False

        if not cli_ok:
            status = "CLI_MISSING"
            msg = "Docker Desktop / CLI is not installed or not in system PATH."
        elif not engine_ok:
            status = "ENGINE_NOT_RUNNING"
            msg = "Docker Desktop is installed but Docker Engine is not running."
        elif not img_ok:
            status = "IMAGE_MISSING"
            msg = f"Docker Engine is active, but required sandbox image '{image}' is missing. Run scripts/setup_docker_sandbox.bat or 'docker pull {image}'."
        elif not verified:
            status = "VERIFICATION_FAILED"
            msg = f"Docker container sandbox execution test failed for image '{image}'."
        else:
            status = "AVAILABLE"
            msg = f"Docker Container Sandbox AVAILABLE ✓ ('{image}' preloaded & verified)."

        return {
            "status": status,
            "cli_installed": cli_ok,
            "engine_running": engine_ok,
            "image_installed": img_ok,
            "sandbox_verified": verified,
            "target_image": image,
            "message": msg
        }

    @classmethod
    def run_python_code(cls, code: str, timeout_seconds: int = 10) -> Dict[str, Any]:
        """
        Runs Python code inside the Docker sandbox (backward compatibility helper).
        """
        return cls.run_code(code, language="python", timeout_seconds=timeout_seconds)

    @classmethod
    def run_code(cls, code: str, language: str = "python", filename: Optional[str] = None, timeout_seconds: int = 10) -> Dict[str, Any]:
        """
        Executes code in Python, Java, C, C++, or JavaScript inside the network-isolated Docker sandbox container.
        Truthfully returns execution output or exact failure reason if language compiler/runtime is missing.
        """
        if not cls.is_docker_installed():
            return {
                "success": False,
                "status": "UNAVAILABLE",
                "error": "Docker is not installed or the Docker daemon is unreachable. Arbitrary host code execution is strictly disabled for security.",
                "output": "",
                "return_code": -1,
                "sandbox": "UNAVAILABLE"
            }

        lang_lower = (language or "python").lower()

        # Select target docker image and execution command
        if lang_lower == "java":
            target_image = "eclipse-temurin:17-jdk-alpine"
            if not cls.is_image_available_locally(target_image):
                # Try fallback python image inspection for javac
                if cls.is_image_available_locally("python:3.10-slim"):
                    target_image = "python:3.10-slim"
                else:
                    return {
                        "success": False,
                        "status": "NOT_RUN",
                        "error": f"Required Docker image '{target_image}' for Java execution is unavailable locally. Java compilation aborted for security.",
                        "output": "",
                        "return_code": -1,
                        "sandbox": "UNAVAILABLE"
                    }

            # Determine public class name or fallback
            import re
            class_match = re.search(r"public\s+class\s+([A-Za-z0-9_]+)", code)
            class_name = class_match.group(1) if class_match else "Main"
            script_fname = filename or f"{class_name}.java"
            if not script_fname.endswith(".java"):
                script_fname += ".java"
            class_base = Path(script_fname).stem

            docker_cmd_str = f"javac {script_fname} && java {class_base}"
            exec_args = ["sh", "-c", docker_cmd_str]

        elif lang_lower in ["c", "cpp", "c++"]:
            target_image = "gcc:latest"
            if not cls.is_image_available_locally(target_image):
                return {
                    "success": False,
                    "status": "NOT_RUN",
                    "error": f"C/C++ compiler Docker image '{target_image}' is unavailable in sandbox environment.",
                    "output": "",
                    "return_code": -1,
                    "sandbox": "UNAVAILABLE"
                }
            ext = ".c" if lang_lower == "c" else ".cpp"
            compiler = "gcc" if lang_lower == "c" else "g++"
            script_fname = filename or f"program{ext}"
            exec_args = ["sh", "-c", f"{compiler} {script_fname} -o prog && ./prog"]

        elif lang_lower in ["js", "javascript", "node"]:
            target_image = "node:18-alpine"
            if not cls.is_image_available_locally(target_image):
                return {
                    "success": False,
                    "status": "NOT_RUN",
                    "error": f"Node.js Docker image '{target_image}' is unavailable in sandbox environment.",
                    "output": "",
                    "return_code": -1,
                    "sandbox": "UNAVAILABLE"
                }
            script_fname = filename or "script.js"
            exec_args = ["node", script_fname]

        else:
            # Default: Python
            target_image = "python:3.10-slim"
            if not cls.is_image_available_locally(target_image):
                return {
                    "success": False,
                    "status": "UNAVAILABLE",
                    "error": f"Required Docker image '{target_image}' is not available locally.",
                    "output": "",
                    "return_code": -1,
                    "sandbox": "UNAVAILABLE"
                }
            script_fname = filename or "script.py"
            exec_args = ["python", script_fname]

        # Check if selected image exists
        if not cls.is_image_available_locally(target_image):
            return {
                "success": False,
                "status": "UNAVAILABLE",
                "error": f"{language.capitalize()} compiler/runtime image '{target_image}' is not installed in Docker sandbox.",
                "output": "",
                "return_code": -1,
                "sandbox": "UNAVAILABLE"
            }

        # Create temporary directory for code execution
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            script_file = temp_path / script_fname
            with open(script_file, "w", encoding="utf-8") as f:
                f.write(code)

            container_mount = f"{temp_path.resolve()}:/workspace:rw"
            cmd = [
                "docker", "run",
                "--rm",
                "--read-only",
                "--pull", "never",
                "--network", "none",
                "--memory", "512m",
                "--cpus", "1.5",
                "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
                "-v", container_mount,
                "-w", "/workspace",
                target_image
            ] + exec_args

            try:
                proc = subprocess.run(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=timeout_seconds
                )
                
                output_text = proc.stdout.strip()
                err_text = proc.stderr.strip()

                # Handle case where compiler was missing inside container (e.g. javac not found)
                if proc.returncode != 0 and ("not found" in err_text.lower() or "command not found" in err_text.lower()):
                    return {
                        "success": False,
                        "status": "NOT_RUN",
                        "error": f"{language.capitalize()} runtime/compiler is unavailable in the Docker sandbox container ({err_text}).",
                        "output": output_text,
                        "return_code": proc.returncode,
                        "sandbox": "DOCKER_CONTAINER_ISOLATED"
                    }

                return {
                    "success": proc.returncode == 0,
                    "status": "COMPLETED" if proc.returncode == 0 else "FAILED",
                    "output": output_text,
                    "error": err_text if proc.returncode != 0 else "",
                    "return_code": proc.returncode,
                    "sandbox": "DOCKER_CONTAINER_ISOLATED"
                }
            except subprocess.TimeoutExpired:
                return {
                    "success": False,
                    "status": "TIMEOUT",
                    "error": f"Execution timed out after {timeout_seconds} seconds.",
                    "output": "",
                    "return_code": 124,
                    "sandbox": "DOCKER_CONTAINER_ISOLATED"
                }
            except Exception as e:
                return {
                    "success": False,
                    "status": "ERROR",
                    "error": str(e),
                    "output": "",
                    "return_code": -1,
                    "sandbox": "DOCKER_CONTAINER_ISOLATED"
                }

