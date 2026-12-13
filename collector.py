
import subprocess
import re
from typing import Dict, Any


ALLOWED_COMMANDS = {
    "cpu": ["lscpu"],
    "memory": ["free", "-h"],
    "disk": ["lsblk", "-o", "NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT"],
    "pci": ["lspci"],
}


def run_safe_command(command_name: str) -> Dict[str, Any]:
    """
    Run only predefined, read-only system inspection commands.
    Never accepts arbitrary shell commands from the user or LLM.
    """
    if command_name not in ALLOWED_COMMANDS:
        return {
            "success": False,
            "error": "Command is not allowed."
        }

    command = ALLOWED_COMMANDS[command_name]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )

        if result.returncode != 0:
            return {
                "success": False,
                "error": result.stderr.strip() or "Command failed."
            }

        return {
            "success": True,
            "data": result.stdout.strip()
        }

    except FileNotFoundError:
        return {
            "success": False,
            "error": f"Required system utility '{command[0]}' is not installed."
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": "System inspection timed out."
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }


def collect_hardware_info() -> Dict[str, Any]:
    """Collect hardware information using the safe command allow-list."""
    information = {}

    for category in ALLOWED_COMMANDS:
        information[category] = run_safe_command(category)

    return information


def normalize_cpu(raw_output: str) -> Dict[str, Any]:
    """Extract useful CPU information from lscpu output."""
    result = {}

    for line in raw_output.splitlines():
        if ":" not in line:
            continue

        key, value = line.split(":", 1)
        key = key.strip()

        if key in {
            "Architecture",
            "CPU(s)",
            "Model name",
            "Vendor ID",
            "Thread(s) per core",
            "Core(s) per socket",
            "Socket(s)",
        }:
            result[key] = value.strip()

    return result


def normalize_memory(raw_output: str) -> Dict[str, str]:
    """Extract memory totals and usage from free output."""
    lines = raw_output.splitlines()

    for line in lines:
        parts = re.split(r"\s+", line.strip())

        if parts and parts[0] == "Mem:" and len(parts) >= 4:
            return {
                "total": parts[1],
                "used": parts[2],
                "available": parts[-1],
            }

    return {}


def get_normalized_hardware_info() -> Dict[str, Any]:
    """Return collected data in a consistent structured format."""
    raw = collect_hardware_info()

    normalized = {
        "cpu": {},
        "memory": {},
        "disk": [],
        "pci_devices": [],
        "errors": {},
    }

    cpu = raw["cpu"]
    if cpu["success"]:
        normalized["cpu"] = normalize_cpu(cpu["data"])
    else:
        normalized["errors"]["cpu"] = cpu["error"]

    memory = raw["memory"]
    if memory["success"]:
        normalized["memory"] = normalize_memory(memory["data"])
    else:
        normalized["errors"]["memory"] = memory["error"]

    disk = raw["disk"]
    if disk["success"]:
        normalized["disk"] = [
            line.strip()
            for line in disk["data"].splitlines()
            if line.strip()
        ]
    else:
        normalized["errors"]["disk"] = disk["error"]

    pci = raw["pci"]
    if pci["success"]:
        normalized["pci_devices"] = [
            line.strip()
            for line in pci["data"].splitlines()
            if line.strip()
        ]
    else:
        normalized["errors"]["pci"] = pci["error"]

    return normalized
