# AEVRIX v1.0.0 — Demo Script

## Setup

```bash
# Start the backend
cd C:\Alpha\AI Agent
python run_agent.py

# Open browser to http://localhost:3000
```

## Demo 1: Basic Chat

1. Open the AEVRIX web interface
2. Type: "What is the capital of France?"
3. Observe streaming response
4. Ask a follow-up: "What is its population?"
5. Verify context is maintained

## Demo 2: Web Search

1. Type: "Search for the latest news about AI in 2026"
2. Observe tool calling (web search)
3. Verify results are synthesized into a coherent answer

## Demo 3: Code Execution

1. Type: "Write a Python function to calculate fibonacci numbers and test it with n=10"
2. Observe code generation and sandbox execution
3. Verify the result is returned

## Demo 4: Document Upload (RAG)

1. Click the upload button
2. Upload a PDF or TXT document
3. Type: "Summarize the key points from the uploaded document"
4. Verify document content is retrieved and summarized

## Demo 5: Multi-Agent Orchestration

1. Type: "Research the top 3 programming languages in 2026, analyze their pros and cons, and write a comparison report"
2. Observe task decomposition into sub-tasks
3. Verify agents are delegated and results are aggregated

## Demo 6: Workflow Execution

1. Navigate to the Workflows tab
2. Create a simple workflow:
   - Step 1: Web search for "Python best practices"
   - Step 2: Summarize results
   - Step 3: Generate a report
3. Execute the workflow
4. Verify step-by-step execution and final output

## Demo 7: Browser Automation

1. Type: "Open https://example.com and take a screenshot"
2. Observe Playwright browser session
3. Verify screenshot is captured and returned

## Demo 8: Artifact Generation

1. Type: "Generate a PDF report about AI trends in 2026"
2. Observe artifact generation
3. Verify PDF is created and downloadable

## Demo 9: Scheduled Task

1. Navigate to the Scheduler tab
2. Create a scheduled task: "Search for weather in London" in 5 minutes
3. Wait for execution
4. Verify task ran at the scheduled time

## Demo 10: Authentication

1. Log out of the current session
2. Log in with Google OAuth
3. Verify session is created
4. Verify user data is isolated

---

## Key Talking Points

- AEVRIX transforms natural language into autonomous multi-step execution
- Built-in safety with approval workflows and sandbox execution
- Production-ready with health checks, retry logic, and graceful shutdown
- Extensible through skills, workflows, and multi-agent orchestration
- Secure by design with user isolation, SSRF protection, and audit logging
