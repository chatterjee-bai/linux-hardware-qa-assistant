
import json
import re
import shutil
import subprocess
import urllib.request
import urllib.error

import streamlit as st


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "qwen2.5:3b"

st.set_page_config(
    page_title="Linux Hardware Q&A Assistant",
    page_icon="💻",
    layout="centered"
)


# --------------------------------------------------
# SAFE SYSTEM INSPECTION TOOLS
# --------------------------------------------------

def run_command(command):
    """Run only predefined read-only commands."""

    if not command or not shutil.which(command[0]):
        return ""

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=8,
            shell=False
        )

        if result.returncode == 0:
            return result.stdout.strip()

    except (subprocess.TimeoutExpired, OSError):
        return ""

    return ""


def inspect_cpu():
    output = run_command(["lscpu"])

    data = {}

    for line in output.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip()

    return {
        "model": data.get("Model name"),
        "architecture": data.get("Architecture"),
        "logical_processors": data.get("CPU(s)"),
        "cores": data.get("Core(s) per socket"),
        "threads_per_core": data.get("Thread(s) per core")
    }


def inspect_memory():
    memory = {}

    try:
        with open("/proc/meminfo", "r") as file:
            for line in file:
                match = re.match(
                    r"^(MemTotal|MemAvailable|SwapTotal):\s+(\d+)",
                    line
                )

                if match:
                    memory[match.group(1)] = int(match.group(2)) * 1024

    except OSError:
        pass

    return {
        "total_ram_bytes": memory.get("MemTotal"),
        "available_ram_bytes": memory.get("MemAvailable"),
        "swap_total_bytes": memory.get("SwapTotal")
    }


def inspect_storage():
    output = run_command([
        "lsblk", "-J",
        "-o", "NAME,TYPE,SIZE,ROTA,TRAN,MODEL"
    ])

    try:
        devices = json.loads(output).get("blockdevices", [])
    except (ValueError, TypeError):
        devices = []

    result = []

    def extract(nodes):
        for device in nodes:
            if device.get("type") == "disk":
                result.append({
                    "name": device.get("name"),
                    "size": device.get("size"),
                    "rotational": device.get("rota"),
                    "transport": device.get("tran"),
                    "model": device.get("model")
                })

            extract(device.get("children") or [])

    extract(devices)

    return result


def inspect_gpu():
    output = run_command(["lspci"])

    return [
        line.strip()
        for line in output.splitlines()
        if re.search(
            r"VGA compatible controller|3D controller|Display controller",
            line,
            re.IGNORECASE
        )
    ]


def inspect_system():
    try:
        with open("/etc/os-release", "r") as file:
            content = file.read()

        match = re.search(r'^PRETTY_NAME="?([^"\n]+)', content, re.MULTILINE)
        operating_system = match.group(1) if match else None

    except OSError:
        operating_system = None

    return {
        "operating_system": operating_system,
        "kernel": run_command(["uname", "-r"])
    }


# --------------------------------------------------
# ALLOW-LISTED TOOL REGISTRY
# --------------------------------------------------

TOOLS = {
    "cpu": inspect_cpu,
    "memory": inspect_memory,
    "storage": inspect_storage,
    "gpu": inspect_gpu,
    "system": inspect_system
}


def collect_hardware(categories):
    """Only registered inspection tools can execute."""

    results = {}

    for category in categories:
        if category in TOOLS:
            results[category] = TOOLS[category]()

    return results


# --------------------------------------------------
# QUESTION ROUTING
# --------------------------------------------------

KEYWORDS = {
    "cpu": ["cpu", "processor", "core", "thread"],
    "memory": ["ram", "memory", "swap"],
    "storage": ["ssd", "hdd", "disk", "storage", "nvme", "drive"],
    "gpu": ["gpu", "graphics", "graphic", "nvidia", "amd"],
    "system": ["linux", "operating system", "kernel", "os"]
}


def identify_tools(question, previous_categories=None):
    question = question.lower()

    selected = []

    for category, keywords in KEYWORDS.items():
        if any(word in question for word in keywords):
            selected.append(category)

    # Handle contextual follow-up questions.
    if not selected and previous_categories:
        selected = list(previous_categories)

    if not selected:
        selected = ["system"]

    return selected


# --------------------------------------------------
# OPTIONAL LOCAL LLM INTEGRATION
# --------------------------------------------------

def ask_local_llm(question, history, hardware_data):
    """Use a local Ollama model to explain collected hardware facts."""

    messages = [
        {
            "role": "system",
            "content": (
                "You are a Linux hardware assistant. Answer using only "
                "the supplied hardware inspection data. Never invent "
                "hardware specifications. If information is missing, "
                "say that it is unavailable. Never claim that RAM slots "
                "or motherboard maximum capacity are known unless the "
                "data explicitly establishes them."
            )
        }
    ]

    messages.extend(history[-6:])

    messages.append({
        "role": "user",
        "content": (
            "Question: " + question +
            "\nHardware inspection data:\n" +
            json.dumps(hardware_data, indent=2)
        )
    })

    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))

        return result.get("message", {}).get("content")

    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None


# --------------------------------------------------
# ANSWER GENERATION
# --------------------------------------------------

def generate_answer(question, hardware_data):

    parts = []

    if "cpu" in hardware_data:
        cpu = hardware_data["cpu"]

        parts.append(
            "CPU Model: " + str(cpu.get("model") or "Unavailable")
        )

        parts.append(
            "Architecture: " +
            str(cpu.get("architecture") or "Unavailable")
        )

        parts.append(
            "Logical processors: " +
            str(cpu.get("logical_processors") or "Unavailable")
        )

    if "memory" in hardware_data:
        memory = hardware_data["memory"]

        total = memory.get("total_ram_bytes")
        available = memory.get("available_ram_bytes")

        if total is not None:
            parts.append(
                f"Total RAM: {total / (1024 ** 3):.2f} GB"
            )

        if available is not None:
            parts.append(
                f"Available RAM: {available / (1024 ** 3):.2f} GB"
            )

        parts.append(
            "Physical RAM slots and motherboard maximum capacity "
            "cannot be established from this memory information alone."
        )

    if "storage" in hardware_data:
        devices = hardware_data["storage"]

        if not devices:
            parts.append("No storage device information was returned.")

        for device in devices:
            parts.append(
                f"Drive: {device.get('name')}, "
                f"Size: {device.get('size')}, "
                f"Transport: {device.get('transport')}, "
                f"Rotational: {device.get('rotational')}"
            )

    if "gpu" in hardware_data:
        graphics = hardware_data["gpu"]

        parts.append(
            "Graphics controllers: " +
            ("; ".join(graphics) if graphics else "Unavailable")
        )

    if "system" in hardware_data:
        system = hardware_data["system"]

        parts.append(
            "Operating system: " +
            str(system.get("operating_system") or "Unavailable")
        )

        parts.append(
            "Kernel: " +
            str(system.get("kernel") or "Unavailable")
        )

    return "\n\n".join(parts) if parts else (
        "Hardware information could not be collected."
    )


def answer_question(question, history, previous_categories):

    categories = identify_tools(question, previous_categories)

    hardware_data = collect_hardware(categories)

    # First try the optional local LLM.
    llm_answer = ask_local_llm(
        question,
        history,
        hardware_data
    )

    if llm_answer:
        return llm_answer, categories, hardware_data

    # Safe fallback when the local LLM is unavailable.
    answer = generate_answer(question, hardware_data)

    return answer, categories, hardware_data


# --------------------------------------------------
# STREAMLIT CHAT INTERFACE
# --------------------------------------------------

st.title("💻 Linux Hardware Q&A Assistant")

st.write(
    "Ask questions about your computer's CPU, RAM, "
    "storage, GPU and operating system."
)

st.caption(
    "Local-first hardware inspection with read-only system tools."
)

if "messages" not in st.session_state:
    st.session_state.messages = []

if "previous_categories" not in st.session_state:
    st.session_state.previous_categories = []

if "history" not in st.session_state:
    st.session_state.history = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input(
    "Example: How much RAM does my laptop have?"
)

if prompt:

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):

        with st.spinner("Inspecting hardware..."):

            answer, categories, evidence = answer_question(
                prompt,
                st.session_state.history,
                st.session_state.previous_categories
            )

            st.markdown(answer)

            with st.expander("View collected hardware data"):
                st.json(evidence)

        st.session_state.previous_categories = categories

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })

    st.session_state.history.extend([
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": answer}
    ])

if st.button("Clear conversation"):
    st.session_state.messages = []
    st.session_state.history = []
    st.session_state.previous_categories = []
    st.rerun()
