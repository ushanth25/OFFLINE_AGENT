import subprocess
import sys
from sandbox.docker_runner import DockerSandboxRunner

def setup_docker():
    print("======================================================================")
    print("       SOVEREIGN AI WORKBENCH - DOCKER SANDBOX PREPARATION           ")
    print("======================================================================")
    
    target_image = "python:3.10-slim"
    status = DockerSandboxRunner.get_detailed_status(target_image)
    
    if not status["cli_installed"]:
        print("[ERROR] Docker Desktop / CLI is not found in system PATH.")
        print("[ACTION REQUIRED] Please install Docker Desktop for Windows and restart terminal.")
        return False

    if not status["engine_running"]:
        print("[ERROR] Docker Desktop is installed but Docker Engine is NOT running.")
        print("[ACTION REQUIRED] Please launch Docker Desktop from the Windows Start menu and wait for Docker Engine to start.")
        return False

    if status["image_installed"]:
        print(f"[INFO] Docker sandbox image '{target_image}' is ALREADY installed locally.")
        verified = DockerSandboxRunner.verify_sandbox(target_image)
        if verified:
            print(f"[SUCCESS] Docker Sandbox is AVAILABLE and verified with target image '{target_image}'.")
            return True

    print(f"[INFO] Pulling required Docker sandbox image '{target_image}'...")
    try:
        res = subprocess.run(["docker", "pull", target_image], check=True)
        print(f"[SUCCESS] Successfully pulled image '{target_image}'.")
        
        # Run test verification
        verified = DockerSandboxRunner.verify_sandbox(target_image)
        if verified:
            print("[SUCCESS] Verified sandbox execution with test run ('python -c print').")
            return True
        else:
            print("[WARNING] Image pulled, but test sandbox execution returned non-zero code.")
            return False
    except Exception as e:
        print(f"[ERROR] Failed to pull Docker image '{target_image}': {e}")
        print(f"[MANUAL COMMAND] Run in terminal: docker pull {target_image}")
        return False

if __name__ == "__main__":
    setup_docker()
