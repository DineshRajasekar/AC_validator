# Document Intelligence + Jira Multi-AC Validation

## Overview

This project automates the validation of Jira acceptance criteria (AC) against extracted document evidence using Azure Document Intelligence and OpenAI GPT-4. The system intelligently processes PDF documents, extracts relevant text, fetches acceptance criteria from Jira issues, and uses AI-powered evaluation to determine if each AC passes or fails based on the evidence.

**Key Use Case:** Validate that software deliverables meet acceptance criteria by comparing extracted document evidence against defined requirements.

---

## Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────────────┐
│                         AC Validation System                        │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────┐        ┌──────────────────┐        ┌─────────────┐
│   PDF Input     │        │ Azure Document   │        │   Extracted │
│   Document      │───────→│ Intelligence     │───────→│   Evidence  │
│                 │        │ (prebuilt-read)  │        │   Text      │
└─────────────────┘        └──────────────────┘        └─────────────┘
                                                              │
                                                              ▼
                           ┌─────────────────────────────────────────┐
                           │   Evidence Text Storage (step5_output)  │
                           └─────────────────────────────────────────┘
                                   │
                    ┌──────────────┼──────────────┐
                    ▼              ▼              ▼
            ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
            │  Jira Issue  │ │   AC Parser  │ │  OpenAI GPT  │
            │   Fetcher    │ │   (Regex)    │ │    4 Mini    │
            │              │ │              │ │              │
            │ - Issue Key  │ │ - Extract    │ │ - Evaluate  │
            │ - Description│ │   AC-1,2,n  │ │   AC vs      │
            │              │ │ - Build      │ │   Evidence   │
            └──────────────┘ │   AC List    │ │ - JSON Out  │
                             └──────────────┘ └──────────────┘
                                   │                  │
                                   └──────┬───────────┘
                                          ▼
                         ┌────────────────────────────────┐
                         │  Batch Processing Engine       │
                         │ (Process 10 ACs per batch)     │
                         └────────────────────────────────┘
                                          │
                                          ▼
                         ┌────────────────────────────────┐
                         │  Validation Results (JSON)     │
                         │ - AC ID                        │
                         │ - Verdict (PASS/FAIL)          │
                         │ - Rationale                    │
                         │ - Confidence Score             │
                         └────────────────────────────────┘
                                          │
                                          ▼
                         ┌────────────────────────────────┐
                         │  Summary & Output              │
                         │ - Total ACs                    │
                         │ - Pass Count                   │
                         │ - Fail Count                   │
                         │ - Detailed Report              │
                         └────────────────────────────────┘
```

### Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Document Processing** | Azure Document Intelligence API | OCR & text extraction from PDFs |
| **Authentication** | Azure Identity / DefaultAzureCredential | Secure Azure service access |
| **Issue Management** | Jira Python Client | Fetch and parse acceptance criteria |
| **AI Evaluation** | OpenAI GPT-4 Mini | Intelligent AC validation |
| **Environment Config** | python-dotenv | Secure credential management |
| **Runtime** | Python 3.11+ | Jupyter Notebook execution |

---

## Process Flow

### High-Level Workflow

```
START
  │
  ├─→ [1] INITIALIZE ENVIRONMENT
  │   - Load .env file (credentials)
  │   - Install dependencies
  │
  ├─→ [2] CREATE CLIENTS
  │   - Azure Document Intelligence Client
  │   - Jira Client
  │   - OpenAI Client
  │
  ├─→ [3] EXTRACT DOCUMENT TEXT
  │   - Read PDF from DOC_FILE_PATH
  │   - Call prebuilt-read model
  │   - Store extracted text in step5_output
  │   - Output: ~8,800 characters of text
  │
  ├─→ [4] FETCH JIRA ISSUE
  │   - Query issue by key (e.g., SCRUM-7)
  │   - Extract description field
  │
  ├─→ [5] PARSE ACCEPTANCE CRITERIA
  │   - Regex parse h3 sections (h3. AC-1...)
  │   - Extract AC ID and AC text
  │   - Build list of {ac_id, ac_text} objects
  │   - Output: 2-N acceptance criteria
  │
  ├─→ [6] BATCH & EVALUATE ACs
  │   ├─→ Chunk ACs into batches (size: 10)
  │   │
  │   └─→ For each batch:
  │       - Build JSON payload (batch + evidence)
  │       - Call OpenAI Chat Completion (gpt-4-mini)
  │       - System prompt: strict QA validator
  │       - Response format: JSON
  │       - Parse results (AC ID, verdict, rationale, confidence)
  │
  ├─→ [7] NORMALIZE & AGGREGATE RESULTS
  │   - Normalize verdict to PASS/FAIL
  │   - Count passes and failures
  │   - Build final result objects
  │
  ├─→ [8] OUTPUT SUMMARY & REPORT
  │   - Print: issue_key, total_acs, pass_count, fail_count
  │   - Print: Detailed JSON results
  │   - Log: Rationale and confidence for each AC
  │
  END
```

### Detailed Cell-by-Cell Breakdown

#### **Cell 1: Install Dependencies**
- Installs required Python packages
- Checks if packages already exist in virtual environment
- Required packages:
  - `azure-ai-documentintelligence` - Document extraction
  - `azure-identity` - Azure authentication
  - `jira` - Jira API access
  - `openai` - OpenAI API calls
  - `python-dotenv` - Environment variable loading

#### **Cell 2: Initialize Document Intelligence Client**
```python
# Loads DOCUMENT_INTELLIGENCE_ENDPOINT from .env
# Creates authenticated client using DefaultAzureCredential
# Validates endpoint is configured
```
**Output:** `Document Intelligence client ready`

#### **Cell 3: Extract Evidence Text from Document**
```python
# Reads PDF from DOC_FILE_PATH
# Calls prebuilt-read model for OCR
# Extracts all paragraph text
# Stores in step5_output variable
```
**Input:** PDF file path  
**Output:** ~8,800 characters of extracted text

#### **Cell 4: Connect to Jira**
```python
# Loads credentials: JIRA_URL, JIRA_EMAIL, JIRA_TOKEN
# Creates JIRA connection
# Verifies authentication
```
**Output:** Connected user display name

#### **Cell 5: Configure OpenAI Multi-AC Evaluator**
```python
# Initializes OpenAI client
# Defines system prompt for strict QA validation
# Sets model to gpt-4-mini
# Defines batch processing helper functions:
#   - chunked(): Splits AC list into batches
#   - evaluate_acs_in_batches(): Processes batches via OpenAI
```

#### **Cell 6: Parse Jira ACs and Run Validation**
```python
# Fetches issue description from Jira
# Parses AC sections using regex (h3. AC-1...)
# Evaluates each AC batch via OpenAI
# Normalizes results (PASS/FAIL)
# Prints summary and detailed report
```

---

## Configuration Requirements

### Environment Variables (.env)

```env
# Azure Document Intelligence
DOCUMENT_INTELLIGENCE_ENDPOINT=https://<region>.api.cognitive.microsoft.com/

# PDF File Path
DOC_FILE_PATH=/path/to/your/document.pdf

# Jira Configuration
JIRA_URL=https://your-jira-instance.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_TOKEN=your-jira-api-token

# OpenAI Configuration
OPENAI_API_KEY=sk-...
```

### Jira Issue Format

Acceptance criteria must be formatted in the issue description using **h3 headers**:

```
h3. AC-1
First acceptance criterion text here. Should describe the requirement clearly.

h3. AC-2
Second acceptance criterion text here. Can be multi-line.

h3. AC-3
Third acceptance criterion. Pattern continues...
```

**Parser Behavior:**
- Extracts h3 sections as AC blocks
- Extracts AC ID from first line (AC-1, AC-2, etc.)
- Treats remaining lines as AC text
- Falls back to auto-numbering if no AC ID found

---

## Data Flow & Models

### Input Models

#### Acceptance Criterion Item
```json
{
  "ac_id": "AC-1",
  "ac_text": "The heading 'Better Outcomes...' should be displayed"
}
```

#### OpenAI Request Payload
```json
{
  "acceptance_criteria": [
    {"ac_id": "AC-1", "ac_text": "..."},
    {"ac_id": "AC-2", "ac_text": "..."}
  ],
  "evidence": "Extracted text from PDF..."
}
```

### Output Model

#### Validation Result
```json
{
  "ac_id": "AC-1",
  "verdict": "PASS",
  "rationale": "The heading 'Better Outcomes for Insurers and their Clients' is present and the previous heading 'Better Outcomes for Insurers' is not displayed.",
  "confidence": 0.9
}
```

#### Final Report
```json
{
  "issue": "SCRUM-7",
  "ac_total": 2,
  "pass": 2,
  "fail": 0,
  "results": [
    {
      "ac_id": "AC-1",
      "verdict": "PASS",
      "rationale": "...",
      "confidence": 0.9
    },
    {
      "ac_id": "AC-2",
      "verdict": "PASS",
      "rationale": "...",
      "confidence": 0.9
    }
  ]
}
```

---

## Batch Processing Strategy

### Why Batching?

1. **Cost Optimization** - Fewer API calls, bundled evaluations
2. **Rate Limiting** - Respects OpenAI API rate limits
3. **Performance** - Parallel context utilization
4. **Scalability** - Handles 100+ ACs efficiently

### Batch Configuration

- **Default Batch Size:** 10 ACs per OpenAI call
- **Configurable:** Pass `batch_size` parameter to `evaluate_acs_in_batches()`
- **Example:** 20 ACs → 2 batches of 10 each

### Example Execution

```python
# 25 ACs, batch_size=10
# Execution:
# Batch 1: AC-1 to AC-10 (1 API call)
# Batch 2: AC-11 to AC-20 (1 API call)
# Batch 3: AC-21 to AC-25 (1 API call)
# Total: 3 OpenAI API calls
```

---

## System Prompts & Evaluation Logic

### OpenAI System Prompt

```
You are a strict QA validation assistant.
Evaluate each acceptance criterion independently against the provided evidence text.
Return only JSON with this shape:
{
  "results": [
    {"ac_id":"AC-1","verdict":"PASS|FAIL","rationale":"short text","confidence":0.0}
  ]
}
Include one result for every input ac_id exactly once.
```

### Evaluation Criteria

- **PASS:** Evidence text clearly supports the acceptance criterion
- **FAIL:** Evidence text does not support or contradicts the AC
- **Confidence:** 0.0-1.0 score indicating certainty of verdict

---

## Usage Example

### Running the Notebook

```bash
# 1. Set up environment
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure .env
cp .env.example .env
# Edit .env with your credentials

# 3. Launch Jupyter
jupyter notebook foundry-document-intelligence\ copy.ipynb

# 4. Execute cells in order (1-6)
```

### Expected Output

```
Extracted characters: 8800
Connected Jira user: raja dinesh
issue=SCRUM-7 ac_total=2 pass=2 fail=0
[
  {
    "ac_id": "AC-1",
    "verdict": "PASS",
    "rationale": "The heading 'Better Outcomes for Insurers and their Clients' is present...",
    "confidence": 0.9
  },
  {
    "ac_id": "AC-2",
    "verdict": "PASS",
    "rationale": "The specified paragraph is displayed immediately under...",
    "confidence": 0.9
  }
]
```

---

## Error Handling & Troubleshooting

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| `Missing DOCUMENT_INTELLIGENCE_ENDPOINT` | .env not loaded or missing | Add to .env and run `load_dotenv(override=True)` |
| `File not found: /Users/...` | DOC_FILE_PATH incorrect | Update DOC_FILE_PATH in .env or code |
| `No ACs parsed from Jira issue` | AC description format incorrect | Ensure h3. AC-1... format in Jira description |
| `NameError: step5_output not found` | Extraction cell not run | Execute Cell 3 before Cell 6 |
| `401 Jira authentication error` | Invalid JIRA_TOKEN or JIRA_EMAIL | Verify credentials in .env |
| `Rate limit exceeded (OpenAI)` | Too many concurrent API calls | Increase batch size or add delays |

---

## Performance Metrics

### Typical Execution Times

| Step | Component | Time |
|------|-----------|------|
| 1 | Dependency Installation | 30-60s (first run only) |
| 2 | Azure Client Init | <1s |
| 3 | PDF Extraction (8MB PDF) | 5-15s |
| 4 | Jira Connection | 1-2s |
| 5 | OpenAI Client Init | <1s |
| 6a | Parse ACs (2-10 items) | <1s |
| 6b | Evaluate Batch (10 ACs) | 2-5s per batch |
| **Total** | **End-to-end (10 ACs)** | **~20-30s** |

### Cost Estimation

- **Azure Document Intelligence:** ~$2 per 1,000 pages (prebuilt-read)
- **OpenAI GPT-4 Mini:** ~$0.15 per 1M input tokens, $0.60 per 1M output tokens
- **Per Run (10 ACs):** ~$0.05-$0.10

---

## Future Enhancements

### Potential Improvements

1. **Parallel Processing** - Run multiple batch evaluations concurrently
2. **Result Caching** - Cache OpenAI responses for identical ACs
3. **Custom Models** - Fine-tune GPT-4 on domain-specific validation rules
4. **UI Dashboard** - Web interface to track validation history
5. **Audit Trail** - Log all evaluations with timestamps and reasons
6. **Automated Jira Updates** - Write validation results back to Jira as comments
7. **Multi-Language Support** - Support PDFs and ACs in non-English languages
8. **Confidence Thresholds** - Alert on low-confidence verdicts
9. **Evidence Highlighting** - Return snippet of evidence supporting each verdict
10. **A/B Testing** - Compare verdicts across different prompt variations

---

## Dependencies & Requirements

### Python Version
- Python 3.11+

### Key Libraries
```
azure-ai-documentintelligence==1.0.2
azure-identity==1.25.3
jira==3.10.5
openai==2.44.0
python-dotenv==1.0.1
```

### Azure Resources
- Azure Document Intelligence service (Standard tier recommended)
- Azure Identity with appropriate RBAC roles

### External Accounts
- Jira Cloud instance with API token
- OpenAI API account with GPT-4 access

---

## Security Best Practices

✓ **Do:**
- Store credentials in `.env` file (never commit)
- Use environment variable loading (`python-dotenv`)
- Rotate Jira tokens and API keys regularly
- Use Azure Managed Identity when possible
- Log validation results, not raw credentials

✗ **Don't:**
- Hardcode API keys or credentials
- Commit `.env` files to version control
- Print sensitive environment variables
- Share notebook outputs containing token info
- Run on untrusted PDF sources without validation

---

## Conclusion

The Document Intelligence + Jira Multi-AC Validation system provides an automated, scalable solution for validating acceptance criteria against document evidence. By combining Azure's OCR capabilities with OpenAI's language understanding, teams can rapidly and consistently validate deliverables against requirements, improving QA efficiency and reducing manual validation effort.

**Key Strengths:**
✓ Fully automated validation pipeline  
✓ Batch processing for cost efficiency  
✓ High accuracy with confidence scoring  
✓ Easy integration with Jira  
✓ Extensible architecture  

---

## Appendix: Sample Jira Issue Description

```
h3. AC-1
The heading 'Better Outcomes for Insurers and their Clients' is displayed instead of 'Better Outcomes for Insurers'

h3. AC-2
The paragraph starting with 'FINEOS Social Insurance Target Operating Model' appears immediately after the section heading as specified in the requirements document

h3. AC-3
All regulatory compliance statements from section 4.2 are visible on the rendered page without truncation or scroll requirements
```

---

## Contact & Support

For questions or issues with this system:
- **Documentation:** See this page
- **Code Issues:** Check GitHub repository
- **Jira Integration:** Verify JIRA_* environment variables
- **Azure Issues:** Check Azure portal and Document Intelligence logs
- **OpenAI Issues:** Review OpenAI API dashboard and error logs
