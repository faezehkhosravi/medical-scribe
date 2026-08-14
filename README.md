# Medical Scribe — AI-Assisted Clinical Documentation

A research prototype that transcribes doctor-patient consultations using automatic speech recognition (ASR) and automatically generates structured clinical (SOAP) notes using large language models (LLMs). Built as Case Study 2 of a Master's thesis at SRH Hochschule Heidelberg.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [System Architecture](#system-architecture)
3. [Research Pipeline](#research-pipeline)
4. [Experiment 1 — ASR Comparison](#experiment-1--asr-comparison)
5. [Experiment 2 — SOAP Note Generation](#experiment-2--soap-note-generation)
6. [Web Application](#web-application)
7. [Setup & Installation](#setup--installation)
8. [Project Structure](#project-structure)
9. [References](#references)

---

## Project Overview

Clinical documentation is one of the leading causes of physician burnout. This project investigates whether open-weight speech recognition and language models can reliably transcribe GP consultations and convert them into structured SOAP notes, reducing manual documentation time.

**Key questions addressed:**
- Which Whisper model variant (medium, turbo, large-v3) achieves the lowest Word Error Rate on real GP consultation recordings?
- Can a general-purpose LLM (Qwen3-8B) match or outperform a medically specialised LLM (MedGemma 1.5-4B-IT) on clinical note generation evaluated with automatic metrics?

**Dataset used:** PriMock57 — 57 mock primary care consultations recorded at Babylon Health (Moramarco et al., 2022), each with stereo audio, human-annotated transcripts (TextGrid), and structured clinical JSON notes authored by practising GPs.

---

## System Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                        Docker Compose                          │
│                                                                │
│   ┌─────────────────────┐      ┌──────────────────────────┐   │
│   │   React Frontend    │      │    FastAPI Backend        │   │
│   │   (port 3000)       │◄────►│    (port 8000)           │   │
│   │                     │      │                          │   │
│   │  - Record audio     │      │  - /api/audio  (upload)  │   │
│   │  - View transcript  │      │  - /api/records (CRUD)   │   │
│   │  - Review SOAP note │      │  - /api/export (PDF/DOCX)│   │
│   │  - Approve/edit     │      │  - Whisper ASR           │   │
│   └─────────────────────┘      │  - OpenAI GPT for SOAP   │   │
│                                │  - SQLAlchemy + Postgres  │   │
│                                └──────────────────────────┘   │
└────────────────────────────────────────────────────────────────┘
```

The web application separates concerns into three panels:
- **Transcript Panel** — shows the raw ASR output, editable before approval
- **AI Draft Panel** — shows the LLM-generated SOAP note draft
- **Approved Record Panel** — stores the clinician-approved final version, exportable as PDF or DOCX

---

## Research Pipeline

The research phase (conducted in Jupyter notebooks on an H200 GPU server) consists of two sequential experiments:

```
PriMock57 audio (WAV)
        │
        ▼
[Experiment 1] ASR Comparison
  ├── Whisper medium   (244M params)
  ├── Whisper turbo    (809M params)
  └── Whisper large-v3 (1.55B params)
        │
        ▼ Best model: Whisper medium (WER 29.86%)
        │
[Experiment 2] SOAP Note Generation
  ├── Qwen3-8B         (Alibaba, 2025)
  └── MedGemma 1.5-4B-IT (Google DeepMind, 2025)
        │
        ▼
Evaluation: ROUGE-1/2/L + BERTScore-F1
vs. human-authored reference notes
```

---

## Experiment 1 — ASR Comparison

**Notebook:** `asr_comparison.ipynb`

**Setup:** All 57 PriMock57 consultations were transcribed in a zero-shot setting (no fine-tuning). Only the doctor channel (mono WAV extracted from stereo) was used. Word Error Rate (WER) was computed by aligning model output against the human-annotated TextGrid transcripts.

**Results (57 consultations, doctor channel, zero-shot):**

| Model | Mean WER | Min WER | Max WER | Parameters |
|---|---|---|---|---|
| **Whisper medium** | **29.86%** | 14.86% | 42.39% | 244M |
| Whisper turbo | 35.74% | 18.81% | 60.21% | 809M |
| Whisper large-v3 | 46.85% | 30.86% | 73.02% | 1.55B |

**Finding:** Whisper medium achieves the lowest mean WER despite being the smallest model. This counterintuitive result is consistent with observations in the literature that larger Whisper variants can be more sensitive to noise and channel conditions; the doctor-only mono channel (extracted from a stereo clinical recording) may exhibit acoustic properties that favour the more compact model.

All three models were run without any domain adaptation or fine-tuning on clinical speech. WER figures represent a performance baseline for further work.

---

## Experiment 2 — SOAP Note Generation

**Notebook:** `soap_generation.ipynb`

**Setup:** 10 consultations spanning all five recording days of PriMock57 were selected:
`day1_consultation01–03`, `day2_consultation01–03`, `day3_consultation01–02`, `day4_consultation01`, `day5_consultation01`.

Transcripts produced by Whisper medium were truncated to 4,000 characters and passed to each LLM using a fixed zero-shot prompt:

```
You are a medical scribe. Based on the following doctor-patient consultation
transcript, write a concise clinical note including: history of presenting
complaint, relevant past medical/drug/social history, impression (diagnosis),
and management plan.

Transcript: {transcript}

Clinical note:
```

Both models used greedy decoding (`do_sample=False`), `max_new_tokens=512`, and `bfloat16` precision. Qwen3-8B was run with `enable_thinking=False` to suppress chain-of-thought tokens. Full transcripts were passed without truncation. Generated notes were compared against the human-authored clinical JSON notes from PriMock57 using ROUGE (Lin, 2004) and BERTScore with SciBERT (`allenai/scibert_scivocab_uncased`) for domain-appropriate semantic evaluation (Zhang et al., 2020).

**Models:**

| Model | Developer | Licence | Parameters | Access |
|---|---|---|---|---|
| Qwen3-8B | Alibaba / Qwen Team | Apache 2.0 | ~8B | Public (HuggingFace) |
| MedGemma 1.5-4B-IT | Google DeepMind | Google Health AI licence | ~4B | Gated (HuggingFace) |

**Results (57 consultations, full transcript, SciBERT):**

| Metric | Qwen3-8B | MedGemma 1.5-4B-IT | Winner |
|---|---|---|---|
| ROUGE-1 | **0.3016** | 0.2815 | Qwen3-8B |
| ROUGE-2 | **0.0533** | 0.0524 | Qwen3-8B |
| ROUGE-L | **0.1636** | 0.1524 | Qwen3-8B |
| BERTScore-F1 | **0.8222** | 0.8159 | Qwen3-8B |

**Discussion:** Qwen3-8B outperforms MedGemma 1.5-4B-IT on all four metrics across all 57 consultations. The low ROUGE-2 scores (~0.05) for both models are expected: clinical note language is flexible and multiple valid phrasings exist for any diagnosis or management plan; bigram overlap is sensitive to exact wording. BERTScore-F1 values above 0.81 for both models, measured using SciBERT (`allenai/scibert_scivocab_uncased`) for domain-appropriate evaluation, indicate that both models generate semantically coherent notes capturing the core clinical content of the reference notes.

The consistent advantage of the general-purpose Qwen3-8B over the medically specialised MedGemma across all metrics suggests that Qwen3's stronger instruction-following and text generation capabilities outweigh MedGemma's domain-specific pre-training advantage on this task. These results should be interpreted with caution: automatic metrics are imperfect proxies for clinical quality, and human expert evaluation would be needed for definitive conclusions.

---

## Web Application

The web app implements a full human-in-the-loop pipeline:

1. Clinician uploads or streams a consultation recording via the React frontend
2. FastAPI backend passes audio to Whisper for transcription
3. Transcript is displayed in the **Transcript Panel** for review and correction
4. On approval, the transcript is sent to an LLM (OpenAI GPT via API) for SOAP note generation
5. The AI draft appears in the **AI Draft Panel** — the clinician can edit it
6. Final approved note is stored in the database and available for export (PDF, DOCX)

### Human-in-the-Loop Design

The system is designed so the clinician always reviews and approves both the transcript and the generated note before anything is stored. No AI output is automatically finalised — all LLM generations are drafts subject to human correction. This design follows the principle that AI should augment, not replace, clinical judgment (Shakhadri et al., 2025).

---

## Setup & Installation

### Prerequisites

- Docker and Docker Compose
- OpenAI API key (for the web app's SOAP generation via GPT)

### 1. Clone the repository

```bash
git clone https://github.com/faezehkhosravi/medical-scribe.git
cd medical-scribe
```

### 2. Configure environment variables

```bash
cp backend/.env.example backend/.env
# Edit backend/.env and set your OPENAI_API_KEY
```

### 3. Start with Docker Compose

```bash
docker-compose up --build
```

- Frontend: http://localhost:3000  
- Backend API: http://localhost:8000  
- API docs: http://localhost:8000/docs

### Running the Research Notebooks

The research notebooks require a GPU (tested on NVIDIA H200 141 GB). Install dependencies separately:

```bash
pip install torch transformers>=4.51.0 openai-whisper jiwer rouge-score bert-score huggingface_hub
```

**Note:** `soap_generation.ipynb` uses `google/medgemma-1.5-4b-it`, which is a gated model. You must request access at [huggingface.co/google/medgemma-1.5-4b-it](https://huggingface.co/google/medgemma-1.5-4b-it) and authenticate with `huggingface-cli login` before running Cell 4.

**Transformers version:** Qwen3 native support requires `transformers>=4.51.0`. The experiments were run with `transformers==5.15.0`.

---

## Project Structure

```
medical-scribe/
│
├── asr_comparison.ipynb       # Whisper medium/turbo/large-v3 WER evaluation on PriMock57
├── soap_generation.ipynb      # Qwen3-8B vs MedGemma SOAP generation + ROUGE/BERTScore
│
├── backend/
│   ├── app/
│   │   ├── api/routes/
│   │   │   ├── audio.py       # Audio upload + ASR endpoint
│   │   │   ├── records.py     # Clinical records CRUD
│   │   │   └── export.py      # PDF/DOCX export
│   │   ├── services/
│   │   │   ├── asr.py         # Whisper inference wrapper
│   │   │   ├── soap.py        # LLM SOAP note generation
│   │   │   ├── nlp.py         # Text utilities
│   │   │   └── export_service.py
│   │   ├── db/database.py     # SQLAlchemy setup
│   │   ├── models/schemas.py  # Pydantic schemas
│   │   ├── core/config.py     # Settings
│   │   └── main.py
│   ├── .env.example           # Environment variable template
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api/client.js      # Axios API client
│   │   └── components/
│   │       ├── TranscriptPanel.jsx
│   │       ├── AIDraftPanel.jsx
│   │       └── ApprovedRecordPanel.jsx
│   ├── public/index.html
│   ├── Dockerfile
│   └── package.json
│
├── docker-compose.yml
└── .gitignore
```

---

## References

### Background Literature (Research Phase)

- Alabbad, M., & Alhoshan, W. (2026). Automatic speech recognition in healthcare in the post-LLM era: A scoping review. *Healthcare (MDPI)*, 14(13), 1333. https://doi.org/10.3390/healthcare14131333

- Atiku, S., Owolanke, K., & Olakotan, O. (2026). Assessing the reliability, accuracy, and relevance of AI speech recognition for clinical documentation: A scoping review. *Journal of Evaluation in Clinical Practice*.

- Kumar, S., Shivaprakash, P., et al. (2025). ASR under the stethoscope: Evaluating biases in clinical speech recognition across Indian languages. *arXiv:2512.10967*.

- Neupane, S., et al. (2024). CLINICSUM: Utilizing language models for generating clinical summaries. *arXiv:2412.04254*.

- Nix, A., James, R., Borgholt, L., Ekner, A. B., et al. (2026). Symphony for speech-to-text: Supporting real-time medical voice interfaces. *arXiv:2605.16545*.

- O'Kane, R., Stonehouse-Smith, D., Ota, L. C. U., Patel, R., et al. (2026). Transcription accuracy of automatic speech recognition for orthodontic clinical records. *Journal of Dental Research*, 105(6), 737–745.

- Shakhadri, S., Bhattacharyya, A., Rajan, N., & Ghosh, S. (2025). Samba-ASR: State-of-the-art speech recognition using Mamba. *arXiv:2501.02832*.

- Tabrej, A., et al. (2025). ASR in the modern era: Architectures, training, and evaluation. *arXiv:2510.12827*.

- Zeeshan, R., Bogue, J., & Asghar, M. N. (2025). Relative applicability of diverse ASR platforms for transcription of psychiatric treatment sessions. *IEEE Access*, 13. https://doi.org/10.1109/ACCESS.2025.3585454

### Methods & Models

- Google DeepMind. (2025). *MedGemma: A family of medical vision and language models*. Google. https://huggingface.co/google/medgemma-1.5-4b-it

- Lin, C.-Y. (2004). ROUGE: A package for automatic evaluation of summaries. *ACL Workshop on Text Summarization Branches Out*, 74–81.

- Moramarco, F., Korfiatis, A., Savkov, A., Reiter, E., & Buchanan, H. (2022). PriMock57: A dataset of primary care mock consultations. *Proceedings of the 60th Annual Meeting of the Association for Computational Linguistics (ACL)*.

- Qwen Team. (2025). *Qwen3 technical report*. Alibaba Group. https://huggingface.co/Qwen/Qwen3-8B

- Radford, A., Kim, J. W., Xu, T., Brockman, G., McLeavey, C., & Sutskever, I. (2023). Robust speech recognition via large-scale weak supervision. *Proceedings of the 40th International Conference on Machine Learning (ICML)*.

- Zhang, T., Kishore, V., Wu, F., Weinberger, K. Q., & Artzi, Y. (2020). BERTScore: Evaluating text generation with BERT. *Proceedings of the 8th International Conference on Learning Representations (ICLR)*.

---

*Master's thesis project — SRH Hochschule Heidelberg — 2026*
