<div align="center">

# 🩺 Self-Healing E2E Test Suite as a Service

**A serverless API that intercepts broken Playwright selectors in real time and repairs them using deterministic DOM similarity scoring, so UI refactors stop breaking your CI pipeline.**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-Chromium-2EAD33?style=for-the-badge&logo=playwright&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![AWS Lambda](https://img.shields.io/badge/AWS-Lambda-FF9900?style=for-the-badge&logo=awslambda&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-lightgrey?style=for-the-badge)

[Overview](#overview) · [How It Works](#how-it-works) · [Quick Start](#quick-start) · [API Reference](#api-reference) · [Deployment](#deploying-to-aws-lambda) · [Roadmap](#limitations--roadmap)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [How It Works](#how-it-works)
- [The Healing Algorithm](#the-healing-algorithm)
- [Tech Stack](#tech-stack)
- [Quick Start](#quick-start)
- [API Reference](#api-reference)
- [Deploying to AWS Lambda](#deploying-to-aws-lambda)
- [Design Decisions](#design-decisions)
- [Limitations & Roadmap](#limitations--roadmap)
- [Project Structure](#project-structure)
- [Author](#author)
- [License](#license)

---

## Overview

In modern CI/CD pipelines, ordinary frontend refactoring (renaming a CSS class, changing a component ID, restructuring markup) routinely breaks end-to-end tests even though the application still works. The result is **false-negative pipeline failures**, wasted engineering hours on selector maintenance, and a test suite that teams slowly stop trusting.

This project tackles that problem at the point of failure. Instead of letting a test fail when a locator times out, the service:

1. Intercepts the failure.
2. Loads the live page in headless Chromium and extracts every interactive element.
3. Scores each candidate against the broken selector using a weighted similarity model.
4. If the best match is confident enough, **acts on that element and reports the healed selector** so it can be committed back to the test suite.

The entire engine is **deterministic and explainable**: no LLM calls, no training data, no black box. Every healing decision comes with a confidence score you can audit.

---

## Key Features

| Feature | Description |
|---|---|
| **Dynamic DOM extraction** | Collects interactive elements (`<button>`, `<a>`, `<input>`) from the live page the moment a locator fails. |
| **Weighted healing engine** | Combines text similarity, attribute similarity, ARIA/tag role matching, and element-type proximity into a single confidence score. |
| **Confidence-gated healing** | Only heals when the best candidate scores **≥ 0.65**. Otherwise it fails loudly rather than clicking the wrong thing. |
| **Serverless & containerized** | Packaged with Docker and deployed to AWS Lambda via the AWS Lambda Web Adapter, so there is **zero idle compute cost**. |
| **Public REST API** | A single `POST /heal-test` endpoint built with FastAPI, with auto-generated Swagger UI docs. |

---

## How It Works

```mermaid
flowchart TD
    A["Client / CI Pipeline"] -->|"POST /heal-test"| B["FastAPI Server"]
    B --> C["Headless Chromium (Playwright async API)"]
    C --> D{"Original selector resolves?"}
    D -->|"Yes"| E["Test passes, no healing needed"]
    D -->|"No (timeout)"| F["DOM Extractor"]
    F --> G["Similarity Scorer"]
    G --> H{"Best score ≥ 0.65?"}
    H -->|"Yes"| I["HEALED: click element, return new selector"]
    H -->|"No"| J["HARD FAIL: HTTP 400"]
```

**Step by step**

1. **Attempt the original selector.** The service opens the target URL and tries the broken selector first. If it works, nothing needs healing.
2. **Tokenize the broken selector.** A selector such as `button#add-element-btn` is split into meaningful tokens (`add`, `element`, `btn`) plus its expected tag (`button`).
3. **Extract candidates.** All interactive elements on the page are collected along with their tag, `id`, `class`, `name`, role, and visible text.
4. **Score every candidate** with the weighted model described below.
5. **Decide.** The top candidate is accepted only if it clears the confidence threshold. The service then acts on it and returns a stable replacement selector.

---

## The Healing Algorithm

Each candidate element receives a confidence score between `0.0` and `1.0`, calculated from four weighted signals:

| Signal | Weight | What it measures |
|---|:---:|---|
| **Text similarity** | 60% | Whether the element's visible text contains the tokens from the broken selector (e.g. token `add` matches the button text "Add Element"). |
| **Attribute similarity** | 20% | Fuzzy string similarity between the selector tokens and the element's `id`, `class`, and `name`. |
| **Role matching** | 10% | Whether the element's tag/ARIA role matches what the original selector expected (e.g. `<button>` vs `<input>`). |
| **DOM proximity** | 10% | A baseline boost when the candidate's element type matches the original tag. |

> **Threshold:** a candidate must score **≥ 0.65** to be healed. Below that, the service returns an error instead of guessing.

Fuzzy string matching is implemented with Python's `difflib.SequenceMatcher` (a similarity ratio in the same family as edit-distance metrics) combined with regex-based tokenization.

### Worked example

| | |
|---|---|
| **Broken selector** | `button#add-element-btn` |
| **Page element** | `<button onclick="addElement()">Add Element</button>` |
| **Healed selector** | `button:has-text('Add Element')` |
| **Confidence** | `0.77` |

The original ID no longer exists, but the selector's tokens (`add`, `element`) match the button's visible text, and the tag is correct. That is enough to clear the threshold.

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Backend API** | Python 3.11, FastAPI, Uvicorn, Pydantic |
| **Browser automation** | Playwright (headless Chromium, async API) |
| **Matching engine** | `difflib.SequenceMatcher`, regex tokenization |
| **Containerization** | Docker, AWS Lambda Web Adapter |
| **Cloud infrastructure** | AWS Lambda, Amazon ECR, Lambda Function URLs |

---

## Quick Start

### Prerequisites

- Python **3.10+**
- Docker *(optional, for container builds)*

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/self-healing-e2e-tests.git
cd self-healing-e2e-tests

# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies and the Chromium browser
pip install -r requirements.txt
playwright install chromium
```

### Run the server

```bash
uvicorn api:app --host 0.0.0.0 --port 8000
```

Open **http://127.0.0.1:8000/docs** for the interactive Swagger UI.

### Try it

```bash
curl -X POST http://127.0.0.1:8000/heal-test \
  -H "Content-Type: application/json" \
  -d '{
        "url": "https://the-internet.herokuapp.com/add_remove_elements/",
        "broken_selector": "button#add-element-btn"
      }'
```

---

## API Reference

### `POST /heal-test`

Attempts the given selector on the target page. If it fails, the service searches the live DOM for the most likely intended element and heals the test.

**Request body**

| Field | Type | Required | Description |
|---|---|:---:|---|
| `url` | `string` | ✅ | Page under test. |
| `broken_selector` | `string` | ✅ | The Playwright selector that is failing. |

```json
{
  "url": "https://the-internet.herokuapp.com/add_remove_elements/",
  "broken_selector": "button#add-element-btn"
}
```

**Success response: `200 OK`**

```json
{
  "status": "healed",
  "data": {
    "broken": "button#add-element-btn",
    "healed": "button:has-text('Add Element')",
    "confidence": 0.77,
    "element": {
      "tag": "button",
      "id": "",
      "class": "",
      "name": "",
      "role": "button",
      "text": "Add Element"
    }
  }
}
```

| Field | Description |
|---|---|
| `status` | Outcome of the request (`healed` when a replacement was found and used). |
| `data.broken` | The selector that was submitted. |
| `data.healed` | The replacement selector to commit back to your test suite. |
| `data.confidence` | Final similarity score of the chosen element (0.0 to 1.0). |
| `data.element` | Attributes of the matched element (`tag`, `id`, `class`, `name`, `role`, `text`). |

**Failure response: `400 Bad Request`**

Returned when no candidate reaches the `0.65` confidence threshold. The service intentionally refuses to act rather than risk a false positive.

---

## Deploying to AWS Lambda

The repository includes a `Dockerfile.lambda` that bundles the **AWS Lambda Web Adapter**, which lets the FastAPI app run unmodified on Lambda.

```bash
# 1. Create an ECR repository (one-time)
aws ecr create-repository --repository-name self-healing-e2e --region <REGION>

# 2. Authenticate Docker to ECR
aws ecr get-login-password --region <REGION> \
  | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com

# 3. Build for Lambda (amd64, no provenance attestation)
docker build --platform linux/amd64 --provenance=false \
  -f Dockerfile.lambda -t self-healing-e2e .

# 4. Tag and push
docker tag self-healing-e2e:latest <ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com/self-healing-e2e:latest
docker push <ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com/self-healing-e2e:latest
```

Then create a Lambda function from the container image with:

| Setting | Value |
|---|---|
| **Memory** | 2048 MB |
| **Timeout** | 60 seconds |
| **Invocation** | Lambda Function URL |

> **Note:** The live AWS deployment is currently **paused to minimize cloud costs**, following the AWS Well-Architected FinOps principle. The steps above reproduce it in any AWS account.

---

## Design Decisions

- **Deterministic over ML.** A weighted similarity model is fast, cheap, and fully explainable. Every heal can be traced to specific signals, which matters when the output is going to modify a test suite.
- **Fail loudly below the threshold.** A wrong heal is worse than a failed test, because it can silently validate the wrong behavior. The `0.65` gate is the safeguard.
- **Serverless by default.** Test-healing traffic is bursty (it spikes when CI runs). Lambda with the Web Adapter gives pay-per-request pricing with no changes to the FastAPI code.
- **Playwright async API.** Keeps the server non-blocking while browser operations are in flight.

---

## Limitations & Roadmap

**Current limitations**

- Candidate extraction covers `<button>`, `<a>`, and `<input>` elements.
- Healing is performed by clicking the matched element.
- Headless Chromium on Lambda adds cold-start latency on the first request after idle time.

**Ideas for future work**

- [ ] Expand candidate coverage (`<select>`, `<textarea>`, custom ARIA widgets)
- [ ] Return the top-N ranked candidates alongside the winner
- [ ] Support additional actions beyond click (fill, select, hover)
- [ ] Persist healing history and auto-open pull requests with updated selectors
- [ ] Configurable threshold and weights per request
- [ ] GitHub Actions workflow with automated tests and container builds

---

## Project Structure

```text
self-healing-e2e-tests/
├── api.py               # FastAPI app and /heal-test endpoint
├── Dockerfile.lambda    # Container image with AWS Lambda Web Adapter
├── requirements.txt     # Python dependencies
└── README.md
```

---

## Author

**Faizan Siddiqui**

[![GitHub](https://img.shields.io/badge/GitHub-Faizansid09-181717?style=flat-square&logo=github)](https://github.com/Faizansid09)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=flat-square&logo=linkedin)](https://www.linkedin.com/in/faizan-siddiqui09/)

---

## License

Distributed under the **MIT License**. See `LICENSE` for details.
