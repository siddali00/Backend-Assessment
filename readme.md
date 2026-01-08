# LLM Agent Execution Core

A minimal, production‑minded **LLM Agent Execution Core** built in Python with **Gemini LLM** and **SerpAPI** web search.

This service allows an AI system (e.g., an AI CEO / Operator) to:

* Receive a natural‑language goal
* Decide whether to answer directly or call tools
* Execute tools safely in sequence
* Maintain a structured execution trace
* Expose results via a simple HTTP API

**Key Highlights:**
- **Zero Mock Fallbacks**: Uses real Gemini LLM (requires API key)
- **Real Web Search**: SerpAPI integration with retry logic & timeout
- **Safe Tool Execution**: No eval(), AST-based math, schema validation
- **Production Ready**: Error handling, logging, timeouts, edge case coverage
- **Extensible Architecture**: Easy to add new tools and LLM providers

The design is intentionally modular and extensible for **sovereign AI**, **governance tooling**, and **AI‑native orchestration systems**.

---

## High‑Level Architecture

```
Client / AI CEO / Orchestrator
            |
            v
        FastAPI API
            |
            v
    run_agent_job (Orchestration Layer)
            |
            v
          Agent Core
   (Decision Loop + Trace)
            |
            v
   LLM Client  <---->  Tools
 (Gemini)            - WebSearchTool (SerpAPI)
                     - MathTool (safe AST eval)
                     - GovernanceNoteTool
```

### Key Components

* **Agent**: Executes a loop of reasoning → tool calls → final output (max 10 iterations)
* **LLM Client (abstracted)**: Decides the next step (tool call or final answer) with timeout support
* **Tools**: Safe, schema‑defined actions the agent can invoke
* **Execution Trace**: Machine‑readable history of decisions and results
* **API Layer**: Simple HTTP interface for external systems with proper error handling

---

## Features

* **Multi‑step agent reasoning** with iteration limits
* **Tool selection and sequencing** via Gemini LLM
* **Real web search** via SerpAPI (retry logic, timeout, query validation)
* **Safe arithmetic evaluation** (AST-based, no eval)
* **Governance notes** stored in memory (proposal‑keyed)
* **Structured execution traces** for audit and analysis
* **Comprehensive error handling** with proper HTTP status codes
* **Production timeouts** (60s for LLM, 10s for HTTP requests)
* **Orchestration‑ready** entry point

---

## Requirements

* Python **3.11+**
* Docker (optional but recommended)

Python dependencies (installed via `requirements.txt`):

* fastapi==0.128.0
* uvicorn
* pydantic
* python‑dotenv
* google‑genai==1.57.0 (LLM backend - Gemini)
* google-search-results (SerpAPI integration for web search)
* requests (HTTP client)

---

## Running the Service Locally (Without Docker)

### 1. Create and activate a virtual environment

```bash
python -m venv venv
source venv/bin/activate   # macOS/Linux
venv\Scripts\activate      # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file with both required API keys:

```env
# Required: Gemini LLM API key
GEMINI_API_KEY=your_gemini_api_key_here

# Required: SerpAPI key for web search
SERPAPI_API_KEY=your_serpapi_api_key_here

# Optional: LLM provider (default: gemini)
LLM_PROVIDER=gemini
```

**Get API Keys:**
- **Gemini**: https://aistudio.google.com/app/apikey (free tier available)
- **SerpAPI**: https://serpapi.com/ (free tier with 100 searches/month)

### 4. Run the service

```bash
uvicorn app.main:app --reload
```

Open Swagger UI:

```
http://localhost:8000/docs
```

---

## Running with Docker (Recommended)

### Build the image

```bash
docker build -t llm-agent-core .
```

### Run the container

```bash
docker run -p 8001:8000 --env-file .env llm-agent-core
```

Open:

```
http://localhost:8001/docs
```

---

## API Endpoints

### `POST /run-task`

Executes an agent task. The LLM decides which tools to use based on the goal.

**Request Body (JSON)**

```json
{
  "goal": "string (REQUIRED)",
  "context": "string (OPTIONAL - can be omitted)",
  "tools": ["array", "of", "tools (OPTIONAL - can be omitted)"]
}
```

**Field Details:**

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `goal` | string | ✅ YES | - | What you want the agent to accomplish |
| `context` | string | ❌ NO | "" | Additional context for the agent (fully optional) |
| `tools` | array | ❌ NO | All tools | Limit which tools the agent can use (fully optional) |

**Important:** The `context` and `tools` fields are **completely optional**. You can send just `{"goal": "..."}` and the agent will work perfectly.

**Response (Success - 200)**

```json
{
  "status": "success",
  "output": "The agent's final answer",
  "trace": [
    {"decision": {"action": "tool_call", "tool": "WebSearchTool", "arguments": {...}}},
    {"tool_result": {"result": "...", "success": true}},
    {"decision": {"action": "final", "output": "..."}}
  ]
}
```

**Response (Error - 4xx/5xx)**

```json
{
  "error": "Error message describing what went wrong"
}
```

**HTTP Status Codes:**
- `200`: Success
- `400`: Bad request (missing goal, invalid JSON)
- `502`: LLM execution failed (API error)
- `503`: LLM unavailable (API key missing/invalid)
- `500`: Server error

---

### `GET /governance-notes/{proposal_id}`

Returns all governance notes for a specific proposal.

**Response (200)**

```json
{
  "proposal_id": "P-101",
  "notes": ["note 1", "note 2"],
  "count": 2
}
```

---

### `GET /health`

Health check endpoint for monitoring.

**Response (200)**

```json
{
  "status": "healthy"
}
```

---

## Complete Usage Examples

### Example 1: Minimal Request (Only Goal - Fully Optional Fields Omitted)

**Goal**: Simple arithmetic calculation

```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Calculate 25 * 4"
  }'
```

**What Happens:**
- No tools specified → Agent can use any tool
- No context provided → Agent works with just the goal
- Agent selects MathTool automatically
- Returns: `{"status": "success", "output": "100", "trace": [...]}`

**PowerShell:**
```powershell
$body = @{goal = "Calculate 25 * 4"} | ConvertTo-Json
Invoke-WebRequest -Uri "http://localhost:8000/run-task" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

---

### Example 2: Web Search Only (Context & Tools Both Optional)

**Goal**: Search for current information

```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "What is the current USD to PKR exchange rate?"
  }'
```

**PowerShell:**
```powershell
$body = @{goal = "What is the current USD to PKR exchange rate?"} | ConvertTo-Json
Invoke-WebRequest -Uri "http://localhost:8000/run-task" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

**Expected Output:**
```json
{
  "status": "success",
  "output": "Based on current search results, the USD to PKR exchange rate is approximately...",
  "trace": [
    {"decision": {"action": "tool_call", "tool": "WebSearchTool", "arguments": {"query": "USD PKR exchange rate"}}},
    {"tool_result": {...}},
    {"decision": {"action": "final", "output": "..."}}
  ]
}
```

---

### Example 3: Multi-Step Task (Search + Math)

**Goal**: Search and calculate based on results

```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Search for current gold price and calculate the cost of 5 grams"
  }'
```

**PowerShell:**
```powershell
$body = @{goal = "Search for current gold price and calculate the cost of 5 grams"} | ConvertTo-Json
Invoke-WebRequest -Uri "http://localhost:8000/run-task" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

**What Happens:**
1. Agent recognizes need for both search and math
2. Calls WebSearchTool to find current gold price
3. Uses that result to call MathTool for calculation
4. Returns final answer with full trace

---

### Example 4: With Context (Optional Field Demonstration)

```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Calculate the investment return",
    "context": "Initial investment: $1000, Current value: $1500"
  }'
```

**PowerShell:**
```powershell
$body = @{
  goal = "Calculate the investment return"
  context = "Initial investment: $1000, Current value: $1500"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/run-task" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

**Note:** Context helps the agent, but is completely optional.

---

### Example 5: Limit Tools (Optional Field Demonstration)

Force the agent to use only specific tools:

```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Calculate (100 + 50) * 2",
    "tools": ["MathTool"]
  }'
```

**PowerShell:**
```powershell
$body = @{
  goal = "Calculate (100 + 50) * 2"
  tools = @("MathTool")
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/run-task" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

**Note:** If you omit the `tools` field, the agent can use any available tool.

---

### Example 6: Governance Notes (Add)

```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Add a governance note to proposal DAO-2024-001 about treasury allocation approval"
  }'
```

**PowerShell:**
```powershell
$body = @{
  goal = "Add a governance note to proposal DAO-2024-001 about treasury allocation approval"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/run-task" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

---

### Example 7: Governance Notes (Retrieve)

```bash
curl http://localhost:8000/governance-notes/DAO-2024-001
```

**PowerShell:**
```powershell
Invoke-WebRequest -Uri "http://localhost:8000/governance-notes/DAO-2024-001"
```

**Response:**
```json
{
  "proposal_id": "DAO-2024-001",
  "notes": ["treasury allocation approval"],
  "count": 1
}
```

---

### Example 8: Test All Tools Together

```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Search for the latest Bitcoin price, calculate what 10 BTC would be worth in USD, and add a note to proposal CRYPTO-2024 about this price point"
  }'
```

**PowerShell:**
```powershell
$body = @{
  goal = "Search for the latest Bitcoin price, calculate what 10 BTC would be worth in USD, and add a note to proposal CRYPTO-2024 about this price point"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/run-task" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

**What Happens:**
1. WebSearchTool: Find Bitcoin price
2. MathTool: Calculate 10 * price
3. GovernanceNoteTool: Add note to CRYPTO-2024
4. Return final answer with complete trace

Then retrieve the note:
```bash
curl http://localhost:8000/governance-notes/CRYPTO-2024
```

---

### Example 9: Error Cases

**Missing Goal (Invalid Request):**
```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{"context": "some context"}'
```

Response (400):
```json
{"error": "goal field is required"}
```

---

**No API Keys Configured (Initialization Error):**
```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{"goal": "test"}'
```

Response (503):
```json
{"error": "Gemini LLM not available - GEMINI_API_KEY not set"}
```

---

**LLM Timeout (60 second timeout exceeded):**

Response (502):
```json
{"error": "Gemini LLM execution error: Gemini API call timed out after 60 seconds"}
```

---

## Testing Checklist

- [ ] **Math Tool**: `curl ... -d '{"goal": "Calculate 100 + 250 - 50"}'`
- [ ] **Web Search**: `curl ... -d '{"goal": "What is the population of Japan?"}'`
- [ ] **Governance**: `curl ... -d '{"goal": "Add note to proposal TEST-001"}'` then GET `/governance-notes/TEST-001`
- [ ] **Multi-Step**: `curl ... -d '{"goal": "Search gold price and calculate cost of 2 oz"}'`
- [ ] **With Context**: `curl ... -d '{"goal": "Calculate ROI", "context": "invested 500, now worth 750"}'`
- [ ] **Specific Tools**: `curl ... -d '{"goal": "Calculate", "tools": ["MathTool"]}'`
- [ ] **Only Goal**: `curl ... -d '{"goal": "test"}'` (no context, no tools fields)

---

## Execution Trace

Each `/run-task` response includes a structured trace showing every decision and action:

**Example Trace:**
```json
{
  "status": "success",
  "output": "The final answer",
  "trace": [
    {
      "decision": {
        "action": "tool_call",
        "tool": "WebSearchTool",
        "arguments": {"query": "example query"}
      }
    },
    {
      "tool_result": {
        "result": "[search results...]",
        "success": true
      }
    },
    {
      "decision": {
        "action": "tool_call",
        "tool": "MathTool",
        "arguments": {"expression": "100 + 50"}
      }
    },
    {
      "tool_result": {
        "result": "150",
        "success": true
      }
    },
    {
      "decision": {
        "action": "final",
        "output": "Based on the search and calculation, the answer is..."
      }
    }
  ]
}
```

**Trace Use Cases:**
* Audit and compliance (who decided what when)
* AI CEO oversight (review agent decisions)
* Governance analysis (track decision patterns)
* Debugging (understand agent reasoning)

---

## Tool Documentation

### WebSearchTool

Performs real web searches via SerpAPI.

**Schema:**
```json
{
  "query": "search query (required)",
  "max_results": "number of results (optional, default: 5)"
}
```

**Features:**
- Real-time Google search results
- 3-attempt retry logic with exponential backoff
- 10-second timeout per request
- Query length validation (max 2000 characters)
- Proper HTTP error handling (401, 429, etc.)

**Example Trigger:**
```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{"goal": "Find current Bitcoin price"}'
```

---

### MathTool

Safe arithmetic evaluation using AST (no eval).

**Schema:**
```json
{
  "expression": "mathematical expression (required)"
}
```

**Supported Operations:**
- Addition: `+`
- Subtraction: `-`
- Multiplication: `*`
- Division: `/` (with zero-division protection)

**Features:**
- AST-based evaluation (no eval() security risk)
- Syntax error handling
- Division by zero protection
- Input validation

**Example Trigger:**
```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{"goal": "Calculate 123 * 4.5 + 67"}'
```

---

### GovernanceNoteTool

Store and retrieve governance notes keyed to proposals.

**Schema:**
```json
{
  "proposal_id": "proposal identifier (required)",
  "note": "note text (required)"
}
```

**Features:**
- In-memory storage per proposal
- Whitespace sanitization
- Input validation
- Retrievable via `/governance-notes/{proposal_id}` endpoint

**Example Trigger:**
```bash
curl -X POST http://localhost:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{"goal": "Add note to proposal DAO-001 about budget approval"}'
```

**Then Retrieve:**
```bash
curl http://localhost:8000/governance-notes/DAO-001
```

---

## Error Handling & Edge Cases

The system handles these critical edge cases:

✅ **LLM Timeout** (60 seconds): Long-running API calls timeout gracefully
✅ **Malformed LLM Response**: Decision validation checks structure and action field
✅ **Query Length Overflow**: Web search queries capped at 2000 characters
✅ **HTTP Errors**: Proper handling of 401, 429, timeouts with retry
✅ **Division by Zero**: MathTool explicitly handles division by zero
✅ **Invalid Math Expressions**: SyntaxError caught and reported
✅ **Missing API Keys**: Clear error messages at startup and on first call
✅ **Iteration Limits**: Agent loops max at 10 iterations to prevent infinite loops

---

## Extensibility Notes

This core can be extended to:

* **On-chain tools** (smart contract calls, DAO voting, treasury actions)
* **AI-led governance workflows** (autonomous proposals and voting)
* **Scheduled autonomous tasks** (cron-triggered agent execution)
* **Cost tracking** (per-tool call accounting and $OI metrics)
* **Custom LLM backends** (Llama, Claude, custom models)
* **Persistent storage** (replace in-memory governance store with database)
* **Request logging** (structured request ID tracking for production)
* **Rate limiting** (API-level throttling)

---

## License

MIT (or as required by the organization)

---

## Quick Reference

| Task | Command |
|------|---------|
| **Test Math** | `curl -X POST http://localhost:8000/run-task -H "Content-Type: application/json" -d '{"goal": "Calculate 50 + 25"}'` |
| **Test Search** | `curl -X POST http://localhost:8000/run-task -H "Content-Type: application/json" -d '{"goal": "What is 1 mile in kilometers?"}'` |
| **Test Governance** | `curl -X POST http://localhost:8000/run-task -H "Content-Type: application/json" -d '{"goal": "Add note to PROP-123"}'` |
| **Retrieve Notes** | `curl http://localhost:8000/governance-notes/PROP-123` |
| **Health Check** | `curl http://localhost:8000/health` |
| **Swagger UI** | Open `http://localhost:8000/docs` in browser |

---

## Author

Built as part of a **Python Engineer – LLM Systems** role, focused on clean architecture, agent design, error handling, and sovereign‑AI readiness.
