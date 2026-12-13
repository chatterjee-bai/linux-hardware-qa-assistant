
# Linux Hardware Q&A Assistant

An AI-powered assistant that answers questions about a Linux laptop's hardware using safe, read-only system inspection tools.

## Project Overview

The Linux Hardware Q&A Assistant combines a conversational interface with system-inspection tools. Users can ask questions about their laptop's CPU, memory, storage, and connected hardware.

The assistant uses a local Large Language Model (LLM) through Ollama and supports tool calling to retrieve actual hardware information.

## Key Features

- Conversational hardware question-answering.
- CPU information using `lscpu`.
- Memory information using `free`.
- Disk information using `lsblk`.
- Connected hardware information using `lspci`.
- Structured hardware data collection.
- CLI and Streamlit chat interfaces.
- Local LLM integration through Ollama.
- Graceful handling of unavailable system utilities.

## Architecture

The application has four main layers:

1. **User Interface:** Streamlit chat interface and command-line interface.
2. **AI Agent:** Sends questions to the local LLM and processes tool calls.
3. **Tool Execution:** Executes only predefined hardware inspection functions.
4. **Data Collection:** Collects and normalizes Linux hardware information.

## Technology Stack

- Python
- Streamlit
- Ollama
- REST API
- Linux system utilities
- JSON

## Project Structure

```text
linux-hardware-qa-assistant/
│
├── app.py
├── requirements.txt
├── README.md
│
└── hardware_assistant/
    ├── __init__.py
    ├── agent.py
    ├── collector.py
    ├── cli.py
    └── web_app.py
```

## Safety and Security

Safety is a core design principle.

- Only predefined read-only system commands are permitted.
- Arbitrary shell command execution is not allowed.
- Tool arguments are validated before execution.
- Command execution has a timeout.
- The application does not intentionally modify system settings or files.
- Hardware information is collected only when requested.

## Setup Requirements

- Python 3.10 or newer.
- Linux operating system.
- Ollama installed locally.
- A compatible tool-calling model.

## Running the Application

Install dependencies:

```bash
pip install -r requirements.txt
```

Start Ollama and download a compatible model:

```bash
ollama pull qwen2.5:3b
```

Launch the Streamlit interface:

```bash
streamlit run hardware_assistant/web_app.py
```

Run the command-line interface:

```bash
python -m hardware_assistant.cli
```

Display a hardware summary:

```bash
python -m hardware_assistant.cli --summary
```

## Example Questions

- What processor does my laptop have?
- How much RAM is installed?
- What storage devices are available?
- Which hardware devices are connected to my laptop?

## Limitations

- Designed primarily for Linux systems.
- Some hardware information may require additional permissions or utilities.
- AI responses depend on the locally configured model.
- Hardware details may be unavailable if a system utility is missing.

## Future Improvements

- Add more hardware inspection tools.
- Improve follow-up question handling.
- Add source references for hardware answers.
- Support additional Linux distributions.
- Add automated tests and structured logging.

## License

This project is available under the MIT License.
