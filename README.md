## \# 🩺 Self-Healing E2E Test Suite as a Service



> \*\*A cloud-native, serverless backend API that intercepts broken Playwright selectors in real-time, using algorithmic DOM similarity to auto-heal test suites without human intervention.\*\*



!\[Python](https://img.shields.io/badge/Python-3.11-blue?style=flat-square\&logo=python)

!\[FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green?style=flat-square\&logo=fastapi)

!\[Playwright](https://img.shields.io/badge/Playwright-Automation-orange?style=flat-square\&logo=playwright)

!\[AWS Lambda](https://img.shields.io/badge/AWS-Lambda-yellow?style=flat-square\&logo=amazon-aws)

!\[Docker](https://img.shields.io/badge/Docker-Containerized-blue?style=flat-square\&logo=docker)



##### \## 📖 Overview



In modern CI/CD pipelines, frontend refactoring (e.g., renaming CSS classes or changing component IDs) frequently breaks end-to-end (E2E) tests, causing false-negative pipeline failures. 



This project solves that multi-million dollar industry bottleneck. Instead of failing the test suite, this service intercepts the error, scrapes the live DOM, and uses a \*\*deterministic similarity algorithm\*\* to locate the intended element and continue the test.



##### \### ✨ Core Features

\*   \*\*Dynamic DOM Extraction:\*\* Scrapes interactive elements (`<button>`, `<a>`, `<input>`) from the live page when a locator fails.

\*   \*\*Algorithmic Healing Engine:\*\* Calculates confidence scores using Levenshtein distance, token matching, attribute weighting, and ARIA role proximity.

\*   \*\*Serverless \& Containerized:\*\* Packaged via Docker and deployed to \*\*AWS Lambda\*\* using the AWS Lambda Web Adapter, ensuring zero idle compute costs.

\*   \*\*Public API Endpoint:\*\* Exposes a RESTful `POST /heal-test` endpoint built with FastAPI, complete with Swagger UI documentation.



\---



\## 🏗️ System Architecture



```

\[ Client / CI Pipeline ]

&#x20;         │

&#x20;         ▼ (HTTP POST /heal-test)

\[ FastAPI Web Server ] 

&#x20;         │

&#x20;         ▼ (Playwright Async API)

\[ Headless Chromium Browser ]

&#x20;         │

&#x20;         ├─► \[ 1. Try Original Selector ] ──► Success! ──► Pass Test

&#x20;         │

&#x20;         └─► \[ 2. Selector Fails (Timeout) ]

&#x20;                   │

&#x20;                   ▼

&#x20;         \[ DOM Extractor \& Scorer ]

&#x20;                   │

&#x20;                   ├─ Token Extraction (e.g., "login-btn-v1" -> \["login", "btn"])

&#x20;                   ├─ Levenshtein Distance Matching

&#x20;                   ├─ Attribute \& Role Comparison

&#x20;                   │

&#x20;                   ▼

&#x20;         \[ Confidence Score >= 0.65? ]

&#x20;                   │

&#x20;              Yes  │  No

&#x20;              ┌────┴────┐

&#x20;              ▼         ▼

&#x20;         \[ HEALED ]  \[ HARD FAIL ]

&#x20;         Click new    Return 400

&#x20;         element      Error

##### ```

🛠️ Technology Stack

---

Backend API: Python, FastAPI, Uvicorn, Pydantic



Automation: Playwright (Headless Chromium)



Containerization: Docker, AWS Lambda Web Adapter



Cloud Infrastructure: AWS Lambda, Amazon ECR, Lambda Function URLs



Algorithm: difflib.SequenceMatcher (Levenshtein), RegEx Tokenization



##### 🧠 The Self-Healing Algorithm

When a locator fails, the engine scores every interactive element on the page against the broken selector's tokens. The score is calculated using weighted variables:



Text Similarity (60%): Does the element's text contain the tokens from the broken selector? (e.g., Token add matches button text "Add Element").



Attribute Similarity (20%): String similarity between tokens and the element's id, class, or name.



Role Matching (10%): Does the element's tag/role match the expected tag (e.g., <button> vs <input>)?



DOM Proximity (10%): A baseline boost if the element type matches the original tag.



If the highest-scoring candidate exceeds the 0.65 confidence threshold, the engine clicks it and logs the healing event.



##### 🚀 How to Run Locally

1\. Prerequisites

Python 3.10+



Docker (optional, for containerized testing)



2\. Installation

bash

\# Clone the repository

git clone https://github.com/YOUR\_USERNAME/self-healing-e2e-tests.git

cd self-healing-e2e-tests



\# Create virtual environment

python -m venv venv

source venv/bin/activate  # On Windows: venv\\Scripts\\activate



\# Install dependencies

pip install -r requirements.txt

playwright install chromium

3\. Start the Server

bash

uvicorn api:app --host 0.0.0.0 --port 8000

Navigate to http://127.0.0.1:8000/docs to view the interactive Swagger UI.



##### 📡 API Usage Example

Endpoint: POST /heal-test



Request Payload:



json

{

&#x20; "url": "https://the-internet.herokuapp.com/add\_remove\_elements/",

&#x20; "broken\_selector": "button#add-element-btn"

}

Successful Response (200 OK):



json

{

&#x20; "status": "healed",

&#x20; "data": {

&#x20;   "broken": "button#add-element-btn",

&#x20;   "healed": "button:has-text('Add Element')",

&#x20;   "confidence": 0.77,

&#x20;   "element": {

&#x20;     "tag": "button",

&#x20;     "id": "",

&#x20;     "class": "",

&#x20;     "name": "",

&#x20;     "role": "button",

&#x20;     "text": "Add Element"

&#x20;   }

&#x20; }

}

##### ☁️ AWS Deployment Notes

This project is optimized for cost-efficient serverless deployment. The Dockerfile.lambda includes the AWS Lambda Web Adapter.



Note: The live AWS deployment has been temporarily paused to optimize cloud costs (AWS Well-Architected FinOps principle). To deploy this to your own AWS account, build the Dockerfile.lambda using --platform linux/amd64 --provenance=false, push to Amazon ECR, and configure a Lambda function with 2048MB RAM and a 60-second timeout.



##### 👨‍💻 Author

#### Faizan Siddiqui

"# self-healing-e2e-tests" 
