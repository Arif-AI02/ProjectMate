# ProjectMate

**Intelligent Assistant for Project Management Knowledge Support and Task Management**

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![AI Model](https://img.shields.io/badge/AI-Qwen3.5--4B-purple)
![Inference](https://img.shields.io/badge/Inference-llama.cpp-orange)
[![ProjectMate Tests](https://github.com/Arif-AI02/ProjectMate/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Arif-AI02/ProjectMate/actions/workflows/tests.yml)
![Deployment](https://img.shields.io/badge/Deployment-Local%20AI-blue)
![FYP](https://img.shields.io/badge/FYP-2026-red)

ProjectMate combines a fine-tuned language model, document retrieval, Excel-based project management and automated email reporting.

Developed by Md Ariful Islam | Asia Pacific University | 2026.


## Application Preview

ProjectMate V4 running locally with the fine-tuned AI model.

![ProjectMate Interface](screenshots/projectmate-screenshot-1.png)

![ProjectMate Demonstration](screenshots/projectmate-screenshot-2.png)

---


Intelligent Assistant for Project Management Knowledge Support and Task Management

Final year project by Md Ariful Islam, Asia Pacific University (2026).

ProjectMate combines a domain-adapted language model with document retrieval and deterministic Python operations. The local web interface supports project questions, budget and deadline risks, confirmed purchase recording and scheduled email reports.

## AI Model Development and Evaluation

ProjectMate uses a domain-adapted Qwen3.5-4B language model fine-tuned for project management knowledge retrieval, intent classification, purchase information extraction and summarisation.

### Training Dataset

| Dataset component | Samples |
|---|---:|
| Single-turn samples | 92,140 |
| Multi-turn conversations | 10,000 |
| Total | 102,140 |
| Training split | 81,715 |
| Validation split | 10,211 |
| Testing split | 10,214 |

The dataset includes project management questions, financial records, purchase requests, conversational follow-ups, spelling errors and incomplete information.

### Model Evaluation

Three model versions were evaluated using strict matching criteria.

| Model | Held-out evaluation (50 cases) | Challenge evaluation (20 cases) |
|---|---:|---:|
| Base Qwen3.5-4B | 18% | 30% |
| Fine-tuned V1 | 100% | 60% |
| Fine-tuned V2 | 98% | 65% |

### Purchase Information Extraction

| Model | Correct fields | Field accuracy |
|---|---:|---:|
| Base model | 68/180 | 37.78% |
| Fine-tuned V1 | 169/180 | 93.89% |
| Fine-tuned V2 | 176/180 | 97.78% |

V2 was selected for deployment because of its improved purchase-field extraction and challenge evaluation performance.

The challenge evaluation influenced the development of V2 and should not be treated as a fully independent test set.

### Model Deployment

| Configuration | Details |
|---|---|
| Base model | Qwen3.5-4B |
| Fine-tuning method | LoRA |
| Quantization | Q4_K_M |
| Model format | GGUF |
| Quantized model size | Approximately 2.55 GiB |
| Inference engine | llama.cpp |
| Application backend | FastAPI |
| Deployment | Local inference |

### CPU and GPU Inference Benchmark

| Metric | Intel Core i5-7300U | NVIDIA T4 GPU |
|---|---:|---:|
| Response time | 17.26 seconds | 1.09 seconds |
| Generation speed | 3.50 tokens/s | 53.07 tokens/s |

Observed GPU speedup: approximately 15.87x.

Response time reduction: approximately 93.70%.

This benchmark uses a single prompt and is not a comprehensive end-to-end application performance comparison.

### Application Testing

![Tests](https://img.shields.io/badge/Automated%20Tests-75%2F75%20Passed-brightgreen)

| Metric | Result |
|---|---:|
| Automated test cases | 75 |
| Passed | 75 |
| Failed | 0 |
| Test pass rate | 100% |
| Recorded execution time | 12.47 seconds |

The automated tests cover conversational behaviour, document retrieval, financial calculations, purchase validation, security controls, deadline monitoring, email delivery logic and duplicate notification prevention.

Application test pass rate is separate from language model accuracy.

### Research Limitations

- The training dataset is predominantly synthetic.
- Model evaluation uses limited sample sizes.
- Local CPU inference can be slower for complex language model requests.
- Financial calculations and workbook modifications require deterministic Python validation.
- GPU benchmark results represent a single inference experiment.

---


## Architecture
ProjectMate uses a hybrid architecture combining a fine-tuned language model with deterministic Python operations.

```mermaid
flowchart TD
    U["User / Project Manager"] --> UI["ProjectMate Web Interface"]
    UI --> API["FastAPI Backend"]
    API --> ENGINE["Python Orchestration Engine"]

    ENGINE <--> AI["Fine-tuned Qwen3.5-4B"]
    AI <--> LLM["Local llama.cpp Inference"]

    ENGINE --> DOC["Document Retrieval"]
    ENGINE --> BUDGET["Budget and Risk Analysis"]
    ENGINE --> PURCHASE["Authorised Purchase Recording"]
    ENGINE <--> DB[("SQLite Chat History")]

    DOC --> PDF[("PDF Knowledge Base")]
    BUDGET --> EXCEL[("Excel Project Workbook")]
    PURCHASE --> VALIDATE["Validation and Confirmation"]
    VALIDATE --> EXCEL
    VALIDATE --> AUDIT["Transaction Audit Log"]

    TIMER["Windows Task Scheduler"] --> MONITOR["Project Monitoring"]
    EXCEL --> MONITOR
    MONITOR --> REPORT["Risk Alerts and Daily / Weekly Reports"]
    REPORT --> SMTP["SMTP Email Delivery"]
    SMTP --> U

    classDef interface fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef backend fill:#ccfbf1,stroke:#0d9488,color:#134e4a
    classDef model fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    classDef storage fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef email fill:#dcfce7,stroke:#16a34a,color:#14532d

    class U,UI interface
    class API,ENGINE,DOC,BUDGET,PURCHASE,VALIDATE backend
    class AI,LLM model
    class PDF,EXCEL,DB,AUDIT storage
    class TIMER,MONITOR,REPORT,SMTP email
```

The language model supports natural language understanding and response generation. Python handles financial calculations, deadline checks, purchase validation and controlled workbook updates.

Scheduled monitoring operates independently of the conversational interface.


## Features

- Grounded document Q&A with source references and direct extraction for recognised questions.
- Budget forecasts and deadline checks calculated in Python.
- Purchase previews, confirmation, duplicate detection, backups and audit records. Writes are restricted to a test workbook.
- Scheduled risk monitoring, deduplicated notifications and weekly reports.

## Installation and Execution

### 1. System Requirements

| Component | Recommended configuration |
|---|---|
| Operating system | Windows 10 or Windows 11 (64-bit) |
| Python | 3.12 |
| RAM | 8 GB minimum recommended, 16 GB preferred |
| Free storage | At least 5 GB |
| Processor | 64-bit CPU compatible with the llama.cpp build |
| GPU | Optional |
| Browser | Chrome, Edge or Firefox |
| Internet | Required for initial setup and email delivery |

ProjectMate supports local CPU inference without requiring a dedicated GPU or a paid AI API.

### 2. Clone the Repository

Install Git and Python before continuing.

```powershell
git clone https://github.com/Arif-AI02/ProjectMate.git
cd ProjectMate
```

The repository is private. Authorised users must have repository access before cloning.

### 3. Install Python Dependencies

Create a dedicated Python virtual environment.

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pytest
```

### 4. Download the Fine-tuned AI Model

Model repository:

https://huggingface.co/Arif-AI02/projectmate-v2-gguf

Download the following file using an authorised Hugging Face account:

```text
projectmate-v2-q4_k_m.gguf
```

Place the model file in the ProjectMate repository root.

| Model property | Value |
|---|---|
| Model architecture | Qwen3.5-4B |
| Quantization | Q4_K_M |
| Format | GGUF |
| File size | 2,741,248,992 bytes |

Verify the downloaded model:

```powershell
Get-FileHash .\projectmate-v2-q4_k_m.gguf -Algorithm SHA256
```

Expected SHA-256:

```text
ce10ae95f8da5bdcb47344ba9ff106c4e08edfc8625bc962b4dd6747c706f5e8
```

Model weights are stored separately and must not be committed to GitHub.

### 5. Install llama.cpp

Download the Windows CPU build from the official llama.cpp releases:

https://github.com/ggml-org/llama.cpp/releases

The tested launcher expects build b12359 at the following location:

```text
%USERPROFILE%\Downloads\llama-b12359-bin-win-cpu-x64\
```

Extract the complete release archive into this directory.

The directory must contain llama-server.exe and its required libraries.

If another compatible build or installation directory is used, update the executable path in Start_ProjectMate_Web.ps1.

### 6. Verify the Installation

The essential local files should follow this structure:

```text
ProjectMate/
|-- Start_ProjectMate_Web.ps1
|-- projectmate-v2-q4_k_m.gguf
|-- requirements.txt
|-- pm_web.py
|-- pm_engine.py
|-- projects/
|-- web/
|-- tests/
|-- .venv/
```

### 7. Launch ProjectMate

From the repository root, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\.venv\Scripts\Activate.ps1
.\Start_ProjectMate_Web.ps1
```

The launcher starts the local inference server, verifies model readiness and starts the web application.

When prompted for a manager password:

- Leave the password blank for read-only operation.
- Enter a private password to enable authorised management operations.

Do not store or commit the manager password.

Open the following address in a web browser:

http://127.0.0.1:8512

### 8. Demonstration Questions

Example questions for evaluating the application:

- What is StartLine?
- What are the mission and vision of StartLine?
- How much have we spent on marketing?
- Which budget categories are forecast to exceed their allocations?
- Which project tasks are overdue?
- What tasks are due this week?

Purchase recording requires manager authorisation, complete purchase information and explicit confirmation.

The demonstration uses a test workbook to protect the original project records.

### 9. Optional Email Automation

Email reporting is optional and is not required for normal conversational operation.

Start the application first to initialise the active test workbook.

Configure local email credentials:

```powershell
.\save_email_credentials.ps1
```

Register scheduled monitoring:

```powershell
.\enable_scheduled_email.ps1
```

ProjectMate supports daily project reports, weekly summaries and risk notifications.

Scheduled execution requires an available Windows environment and network connectivity.

Credentials and generated notification records must not be committed to GitHub.

### 10. Run Automated Tests

```powershell
python -m pytest tests/ -v
```

The automated application test suite can run without downloading the language model or configuring live SMTP credentials.

GitHub Actions also executes the test suite automatically when changes are pushed to the main branch.

### 11. Troubleshooting

| Problem | Suggested solution |
|---|---|
| Python command not found | Install Python and enable PATH configuration |
| Server executable or model missing | Verify the executable path and GGUF filename |
| Model server not ready | Allow additional loading time and inspect server output |
| Port 8080 occupied | Inspect the existing inference server |
| Port 8512 occupied | Stop the previous ProjectMate web server |
| PowerShell script blocked | Enable execution for the current PowerShell session |
| Slow AI responses | Close unnecessary applications or use compatible GPU inference |
| Email delivery failure | Verify SMTP credentials and network connectivity |
| Repository access denied | Request authorised GitHub or Hugging Face access |

To stop the web application, press Ctrl+C in its PowerShell terminal. The separate inference server can be stopped when it is no longer needed.

---


## Editable demonstration data

Two fictional projects are included: StartLine (BDT) and Malaysia laptop refresh (RM). Each has a normal Excel workbook and PDF documents. See [manual Excel demonstration](docs/EXCEL_DEMO.md) for which workbook to edit and how to demonstrate a budget or task change.

## Testing and evaluation

```bash
python -m unittest discover -s tests -v
```

The regression suite uses synthetic fixtures and mocked model calls. Separate evaluation runners are included in `evaluation_5a` and `evaluation_5c`. They require a running model for language questions. See [evaluation notes](docs/EVALUATION.md).

The [GPU benchmark record](docs/projectmate_gpu_benchmark.json) reports 17.26 seconds on local CPU and 1.09 seconds on a Colab T4 for one prompt (51 generated tokens), approximately 15.9x faster. Runtime configurations differ; this is not an end-to-end application benchmark.

## Repository layout

- Root Python modules: application, inference, retrieval, business logic and monitoring.
- `web/`: HTML, CSS and JavaScript interface.
- `projects/`: editable fictional project workbooks and PDFs.
- `tests/`: automated regression tests.
- `evaluation_5a/`, `evaluation_5c/`: reproducible synthetic evaluation fixtures and runners.
- `docs/`: technical guide, demonstration instructions and evaluation notes.

## Scope and limitations

Local research prototype; full cloud hosting is not deployed. The model is fine-tuned using QLoRA and quantised to Q4_K_M GGUF. Model weights and training data are not bundled. The shared manager password and local audit files are not production identity or tamper-proof accounting controls. Do not expose the local services publicly. Check source evidence and use fictional data. Email is opt-in and requires separate credentials. See [technical guide](docs/TECHNICAL_GUIDE.md).

Publication and reuse are subject to applicable university and third-party model terms.

## Research assets and daily reporting

- [Dataset generation and Kaggle dataset](dataset/README.md)
- [Original training notebook link](training/README.md)
- [Model download and checksum](models/README.md)
- [Research benchmark](research/README.md)

The daily email upgrade is included. Configure credentials locally with `save_email_credentials.ps1` and register monitoring with `enable_scheduled_email.ps1`. Start the application first to create the active test workbook. Daily reports use saved workbook values and are deduplicated by date; weekly and risk alerts remain enabled. Scheduled execution requires an available Windows session and network. Never commit credentials or generated records. Expanded project PDFs include fictional proposed procedures.






