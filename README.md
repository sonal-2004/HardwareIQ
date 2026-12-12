# HardwareIQ

HardwareIQ is a local AI-powered hardware question-and-answer assistant that allows users to understand their Linux system hardware using natural language.

Developed for the Asama.ai AI Engineering Assignment — Problem 2: Hardware Q&A Assistant.

## Project Overview

HardwareIQ combines a local Large Language Model (LLM) with approved Linux system utilities to retrieve hardware information and generate evidence-based answers.

Instead of guessing hardware specifications, the assistant inspects the system using controlled, read-only tools.

The application includes a web interface, live hardware dashboard, conversational assistant and downloadable hardware reports.

## Key Features

- Natural language hardware questions
- CPU model, architecture and core detection
- RAM capacity and usage inspection
- Storage capacity and available space
- SSD and storage device inspection
- GPU information
- Memory slot and upgrade information when available
- LLM-based tool calling
- Multiple tool calling
- Conversational follow-up context
- Expandable inspection evidence
- Hardware dashboard
- RAM and storage usage indicators
- JSON hardware report download
- Hardware information refresh
- Suggested hardware questions
- AI loading animation
- Read-only command execution
- WSL environment detection
- Local AI processing without cloud API keys

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | FastAPI |
| API Server | Uvicorn |
| AI Model | Llama 3.2 (3B) |
| Local AI Runtime | Ollama |
| Frontend | HTML, CSS, JavaScript |
| Operating Environment | Ubuntu / WSL2 |
| Testing | Python unittest |
| Data Format | JSON |
| Development Environment | Visual Studio Code |

## System Architecture

```mermaid
flowchart TD
    A[User Question] --> B[HardwareIQ Frontend]
    B --> C[FastAPI Backend]
    C --> D[AI Assistant]
    D --> E[Ollama - Llama 3.2]
    E --> F[Structured Tool Calls]
    F --> G{Tool Validation}
    G -->|Approved| H[Read-only Linux Utilities]
    G -->|Rejected| I[Safe Error Response]
    H --> J[Hardware Data Parser]
    J --> K[Structured JSON Evidence]
    K --> L[Evidence-Based Answer]
    L --> B
    I --> B
```

## How It Works

1. The user asks a hardware-related question.
2. FastAPI receives the question.
3. The local LLM selects appropriate hardware inspection tools.
4. The backend validates tool names and arguments.
5. Approved Linux utilities collect hardware information.
6. Raw command output is parsed into structured JSON.
7. The assistant generates an evidence-based answer.
8. The frontend displays the answer and inspection evidence.

Common hardware responses use deterministic formatting to improve numerical accuracy and reduce unnecessary LLM calls.

## Supported Hardware Tools

| Tool | Linux Utility | Purpose |
|---|---|---|
| get_cpu_info | lscpu | CPU specifications |
| get_memory_summary | free | RAM and swap information |
| get_block_devices | lsblk | Storage device information |
| get_gpu_info | lspci | Graphics controller information |
| get_memory_topology | dmidecode | Physical memory topology |
| get_storage_usage | df | Filesystem capacity and usage |

## Security Design

HardwareIQ follows a read-only inspection approach.

- Fixed allowlist of approved tools
- Validation of tool names and arguments
- No arbitrary shell command execution
- subprocess execution with shell=False
- Fixed command arguments
- Command execution timeout
- No automatic sudo or privilege escalation
- Restricted executable search path
- Rejection of tested system modification requests
- Localhost API access
- Safe frontend text rendering
- No cloud AI fallback

The LLM selects registered tools but does not directly execute arbitrary system commands.

These controls reduce security risks but do not constitute a complete production security audit.

## Project Structure

```text
HardwareIQ/
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── tests/
│   └── test_hardware.py
├── assistant.py
├── hardware.py
├── main.py
├── cli.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation and Setup

### Prerequisites

- Linux or Windows with WSL2 and Ubuntu
- Python 3.11 or later
- Ollama
- Sufficient RAM and disk space for the local AI model

### Step 1: Install Linux Dependencies

```bash
sudo apt update
sudo apt install -y python3-venv pciutils dmidecode curl
```

### Step 2: Create a Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Python Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Install Ollama

Follow the official Linux installation instructions:

https://ollama.com/download/linux

Start Ollama if it is not already running:

```bash
ollama serve
```

In another terminal, download the AI model:

```bash
ollama pull llama3.2:3b
```

Internet access is required for the initial dependency and model downloads.

### Step 5: Run HardwareIQ

```bash
source .venv/bin/activate
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open the following address in your browser:

http://127.0.0.1:8000

### Command-Line Interface

HardwareIQ also provides a CLI alternative:

```bash
python cli.py
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Web interface |
| POST | /api/chat | Process hardware questions |
| GET | /api/report | Retrieve hardware inspection report |

## Example Questions

- Which processor do I have?
- How many CPU cores do I have?
- What is my CPU architecture?
- How much RAM do I have?
- How much storage is remaining?
- Is my SSD NVMe or SATA?
- Which GPU do I have?
- Can I upgrade my RAM?
- How many RAM slots are empty?
- What is my RAM and CPU information?

## Testing

Run the automated tests:

```bash
python -m unittest discover -s tests -v
```

### Automated Test Results

13 out of 13 tests passed in the development environment.

Tests cover:

- CPU parsing
- Memory parsing
- Storage parsing
- Memory topology parsing
- Missing system utilities
- Unsafe tool rejection
- Invalid model arguments
- Serialized tool arguments
- LLM tool calling
- No-evidence handling
- Greeting handling
- Unsafe requests
- WSL topology limitations

### Manual Testing Results

| Test | Result |
|---|---|
| CPU detection | Passed |
| RAM detection | Passed |
| Storage inspection | Passed |
| GPU inspection | Passed for WSL-visible controller |
| SSD type handling | WSL limitation correctly reported |
| RAM upgrade inspection | WSL limitation correctly reported |
| Multiple tool calling | Passed |
| Follow-up context | Passed for tested RAM context |
| Unauthorized reboot request | Rejected |
| Tested prompt injection request | Rejected |
| Unrelated weather question | Rejected |
| Suggested question buttons | Passed |
| AI loading animation | Passed |
| Hardware report | Passed |
| JSON report download | Passed |
| Hardware refresh | Passed |

## Development Environment Results

The following values were observed during testing on Ubuntu under WSL2.

| Parameter | Observed Result |
|---|---|
| Processor | Intel Core i7-9850H |
| Architecture | x86_64 |
| Visible CPU cores | 6 |
| Logical CPUs | 12 |
| Threads per core | 2 |
| Visible RAM | 7.65 GiB |
| WSL filesystem capacity | 1006.85 GiB |
| Graphics controller | Microsoft Basic Render Driver |

These values are examples from the development machine, not hardcoded application values.

## Limitations

- WSL may hide physical hardware information.
- WSL virtual storage capacity does not represent physical Windows disk capacity.
- The physical GPU and SSD transport type may not be visible.
- Physical RAM slots and motherboard upgrade limits may be unavailable.
- Some Linux utilities require elevated permissions.
- HardwareIQ does not automatically request elevated privileges.
- Local AI response speed depends on available computing resources.
- LLM tool selection may occasionally fail.
- Evidence-based responses reduce but do not eliminate hallucinations.
- Follow-up handling has only been tested in limited scenarios.
- Native Linux physical hardware detection remains unverified.
- The application is intended for trusted local use, not public production deployment.

## Future Enhancements

- Native Linux hardware validation
- Improved conversational context
- More hardware inspection tools
- CPU temperature monitoring
- Battery health inspection
- Hardware compatibility recommendations
- Improved response speed
- Additional security and integration tests
- More accessible and responsive UI

## Privacy

Hardware inspection and AI inference are performed locally.

No cloud API key is required. HardwareIQ does not intentionally upload hardware reports to external AI services.

Downloaded reports should be reviewed before sharing.

## Assignment Alignment

This project demonstrates:

- LLM-based tool calling
- Linux hardware inspection
- Structured data processing
- Controlled command execution
- Evidence-based responses
- Error and permission handling
- Conversational hardware assistance
- Local AI integration

The implementation uses a FastAPI web interface and CLI instead of requiring a terminal-only interface.

## Developer

**Aditi Kharche**

Project: HardwareIQ

AI Engineering Assignment — Problem 2

## Acknowledgements

- Ollama
- Meta Llama
- FastAPI
- Python
- Linux system utilities
- Asama.ai assignment reference materials

## Project Screenshots

### 1. HardwareIQ Homepage

![Homepage](screenshots/homepage.png)

### 2. CPU, RAM and Storage Information

![Hardware Information](screenshots/hardware-information.png)

### 3. Security Validation

![Security Validation](screenshots/security-validation.png)

### 4. Hardware Inspection Report

![Hardware Report](screenshots/hardware-report.png)

### 5. Automated Test Results

![Test Results](screenshots/test-results.png)
