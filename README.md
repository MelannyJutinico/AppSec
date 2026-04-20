# aitriage — AI-assisted static validation of SAST findings

`aitriage` consumes the output of a Python-oriented SAST tool (a `findings.json`)
and, for each finding, emits an explained verdict — **True Positive**, **False
Positive** or **Uncertain** — along with source → sink trace, sanitizers found,
explicit assumptions, a counter-example for false positives, and a
severity-based priority.

Scope is intentionally narrow and aligned with the challenge:

- **Vulnerability classes**: SQL Injection (CWE-89), SSRF (CWE-918), Command
  Injection (CWE-78).
- **Target code**: Python web applications.

## Architecture

Three layers on top of LangGraph: a deterministic evidence layer (pure Python, no
LLM), an LLM layer with two agents of different capability, and a tool layer
exposed via a local MCP server. The orchestrator is a `StateGraph` that fans
out one parallel branch per finding.

```mermaid
flowchart TB
    subgraph CLI["CLI (Typer)"]
        runCmd["aitriage run"]
        ingestCmd["aitriage ingest"]
        mcpCmd["aitriage mcp-serve"]
    end

    subgraph Graph["LangGraph StateGraph"]
        N1["load_findings"]
        N2["evidence<br/><i>ast, deterministic</i>"]
        N3["retrieve<br/><i>RAG</i>"]
        N4["analyze"]
        N5["review<br/><i>conditional</i>"]
        N6["collect"]
    end

    subgraph Agents["Agents"]
        A1["Analyzer<br/>Haiku 4.5<br/>structured output"]
        A2["Reviewer<br/>Sonnet 4.6<br/>ReAct + tools"]
    end

    subgraph MCPLayer["MCP (local stdio)"]
        MSrv["FastMCP server"]
        T1["read_code_window"]
        T2["get_enclosing_function"]
        T3["grep_project"]
        T4["owasp_search"]
        MSrv --- T1 & T2 & T3 & T4
    end

    subgraph RAG["RAG"]
        Chroma[("Chroma<br/>vectorstore")]
        RDocs[/"rag_docs/*.md"/]
    end

    subgraph Out["Output"]
        JSON["report.json"]
        HTML["report.html"]
    end

    runCmd --> Graph
    N4 --> A1
    N5 --> A2
    A2 -->|tool calls| MSrv
    N3 --> Chroma
    T4 --> Chroma
    ingestCmd --> RDocs --> Chroma
    mcpCmd --> MSrv
    N6 --> JSON
    N6 --> HTML
```

### Per-finding flow

```mermaid
flowchart LR
    S([START]) --> LF["load_findings"]
    LF -->|"fan-out — Send API"| EV["evidence"]
    EV --> RT["retrieve"]
    RT --> AN["analyze<br/>(Haiku)"]
    AN -->|should_review?| Cond{" "}
    Cond -->|collect| CO["collect"]
    Cond -->|review| RV["review<br/>(Sonnet + MCP)"]
    RV --> CO
    CO --> E([END])
```

### Why multi-agent?

- **Analyzer (Haiku 4.5)** makes the first pass on every finding with all
  pre-computed deterministic evidence in the prompt. Cheap, fast, structured.
- **Reviewer (Sonnet 4.6)** only activates when the Analyzer's verdict is
  untrustworthy — low confidence, `UNCERTAIN`, or `FALSE_POSITIVE` without a
  concrete counter-example. The Reviewer has access to the MCP tool surface and
  can issue targeted lookups before adjudicating.

This split spends the expensive model only where it earns its keep.

### Deterministic evidence before the LLM

Before any model call, the `evidence` node uses the Python `ast` module to
extract the smallest enclosing function around the reported sink line, plus
numbered code windows around source and sink. The Analyzer reasons over
**resolved code**, not guessed line numbers — dramatically reducing
hallucination.

### Escalation rules (hard)

A finding is escalated to the Reviewer if ANY of:

- `analysis.confidence < AITRIAGE_CONFIDENCE_THRESHOLD` (default 0.75).
- `analysis.verdict == "UNCERTAIN"`.
- `analysis.verdict == "FALSE_POSITIVE"` and `counter_example` is empty (anti
  false-false-positive rule).

## Repo layout

```
src/aitriage/
├── cli.py                       # typer entry: run / ingest / mcp-serve
├── config.py                    # env vars, model ids, paths
├── schemas.py                   # pydantic: Finding, Analysis, Review, Verdict, Report
├── graph/                       # LangGraph assembly
│   ├── builder.py               # build_graph()
│   ├── state.py                 # OrchestratorState, FindingState
│   └── routing.py               # should_review() conditional edge
├── nodes/                       # 1 file = 1 graph node
│   ├── ingest.py                # parse findings.json + Send fan-out
│   ├── evidence.py              # deterministic (ast)
│   ├── retrieve.py              # RAG query
│   ├── analyze.py               # Analyzer invocation
│   ├── review.py                # Reviewer invocation (MCP tools)
│   └── collect.py               # merge + priority score
├── agents/                      # pure LLM construction
│   ├── analyzer.py              # Haiku + with_structured_output(Analysis)
│   └── reviewer.py              # Sonnet ReAct agent (response_format=Review)
├── tools/                       # domain logic (no LLM, no MCP)
│   ├── code.py                  # read_code_window, get_enclosing_function
│   ├── search.py                # grep_project (ripgrep, required)
│   └── knowledge.py             # owasp_search (delegates to rag/)
├── mcp/                         # MCP façade over tools/
│   ├── server.py                # FastMCP stdio server
│   └── client.py                # MultiServerMCPClient → BaseTool list
├── rag/                         # OWASP/CWE knowledge layer
│   ├── store.py                 # Chroma client + embedding fn
│   ├── ingest.py                # (re)build vectorstore from rag_docs/
│   └── query.py                 # top-k retrieval, metadata filtered
├── prompts/
│   └── loader.py                # reads /prompts/*.md from repo root
└── reporting/
    ├── json_report.py
    ├── html_report.py
    └── templates/report.html.j2

prompts/                         # system + few-shot prompts (versioned .md)
├── analyzer_system.md
├── reviewer_system.md
└── few_shots/
    ├── sqli_tp.md / sqli_fp.md
    ├── ssrf_tp.md / ssrf_fp.md
    └── cmdi_tp.md / cmdi_fp.md

rag_docs/                        # OWASP / CWE knowledge corpus
├── sqli.md / ssrf.md / cmdi.md
├── owasp_a03.md / owasp_a10.md
└── general_python_security.md

sample/                          # example Python project + findings
├── app.py
└── findings.json
```

## Tools, MCP tools and models

### Tools exposed to the agents

All 4 tools are implemented in `src/aitriage/tools/` and **exposed to the
agents exclusively via the local MCP server** (`src/aitriage/mcp/server.py`).
The orchestrator spawns the server as a stdio subprocess and consumes it with
`langchain-mcp-adapters`'s `MultiServerMCPClient`, which wraps each MCP tool
into a LangChain `BaseTool` usable by both agents.

| Tool                     | Purpose                                                              | Consumed by                                 |
| ------------------------ | -------------------------------------------------------------------- | ------------------------------------------- |
| `read_code_window`       | Numbered code window centred on a line (±span)                       | `evidence` node (deterministic) + Reviewer |
| `get_enclosing_function` | Smallest enclosing `FunctionDef` (AST-based) with bounds and body    | `evidence` node                            |
| `grep_project`           | Ripgrep-backed search (requires `rg` on PATH), up to 200 hits        | Reviewer                                   |
| `owasp_search`           | Top-k OWASP/CWE retrieval from the Chroma vectorstore                | `retrieve` node + Reviewer                 |

The Analyzer intentionally does **not** call tools at runtime — it receives
all evidence already resolved by the deterministic `evidence` + `retrieve`
nodes. This keeps its cost low and removes a major hallucination surface.

### MCP server usage

The server is a standard `mcp` Python server. Launch it standalone with:

```bash
aitriage mcp-serve
```

To use the tools from another MCP client (e.g. Claude Code), add this entry
to its MCP configuration:

```json
{
  "mcpServers": {
    "aitriage": {
      "command": "aitriage",
      "args": ["mcp-serve"],
      "env": { "AITRIAGE_PROJECT_ROOT": "/absolute/path/to/project" }
    }
  }
}
```

### Models

| Role      | Default model                   | Env var                       |
| --------- | ------------------------------- | ----------------------------- |
| Fast pass | `claude-haiku-4-5-20251001`     | `AITRIAGE_MODEL_FAST`         |
| Deep pass | `claude-sonnet-4-6`             | `AITRIAGE_MODEL_DEEP`         |

Authentication uses `ANTHROPIC_API_KEY` as usual. To route through a proxy or
corporate gateway, set `ANTHROPIC_BASE_URL` (or `ANTHROPIC_API_URL` as a
fallback alias) — when unset, the SDK default endpoint is used.

### RAG stack

| Component    | Choice                                                      |
| ------------ | ----------------------------------------------------------- |
| Embeddings   | `sentence-transformers/all-MiniLM-L6-v2` (local, no API key) |
| Vector store | `chromadb` persistent (`./data/vectorstore/`)               |
| Corpus       | `rag_docs/*.md` — OWASP A03, A10, CWE-78/89/918, + heuristics |

## Quickstart

### 1. Install and configure

```bash
pip install -e .
cp .env.example .env
# Set ANTHROPIC_API_KEY in .env
```

### 2. Build the RAG vectorstore

Required once, and whenever `rag_docs/` is modified:

```bash
aitriage ingest
```

### 3. Start the MCP server

The Reviewer agent consumes its tools through MCP. Running the server as a
long-lived process avoids reloading the embedding model and the Chroma client
on every escalated finding.

```bash
aitriage mcp-serve --http 8765
```

Leave this process running for the duration of any triage runs.

### 4. Run the triage pipeline

In a separate shell, point the pipeline at the running server and execute
the run:

```bash
# bash / zsh
export AITRIAGE_MCP_URL=http://127.0.0.1:8765/mcp

# PowerShell
$env:AITRIAGE_MCP_URL = "http://127.0.0.1:8765/mcp"

# cmd.exe
set AITRIAGE_MCP_URL=http://127.0.0.1:8765/mcp

aitriage run \
  --project ./sample \
  --findings ./sample/findings.json \
  --output ./reports \
  --verbose
```

### 5. Review the output

```
reports/report.html   # human-readable report
reports/report.json   # machine-readable report
```

### Single-terminal fallback

If `AITRIAGE_MCP_URL` is not set, the Reviewer spawns a stdio MCP subprocess
on demand. The pipeline still works end-to-end, at the cost of additional
startup latency per escalated finding.

## Output format

`report.json` (abridged):

```jsonc
{
  "metadata": {
    "tool": "aitriage",
    "model_fast": "claude-haiku-4-5-20251001",
    "model_deep": "claude-sonnet-4-6",
    "confidence_threshold": 0.75
  },
  "summary": {
    "total": 6,
    "true_positive": 3,
    "false_positive": 3,
    "uncertain": 0,
    "escalated_to_reviewer": 1
  },
  "findings": [
    {
      "id": "vuln_01",
      "type": "SQL Injection",
      "verdict": "TRUE_POSITIVE",
      "confidence": 0.97,
      "severity": "CRITICAL",
      "priority_rank": 1,
      "source_to_sink": { "...": "..." },
      "sanitizers_found": [],
      "assumptions": ["request.args is attacker-controlled"],
      "counter_example": null,
      "reasoning": "...",
      "owasp_refs": ["OWASP A03:2021", "CWE-89"],
      "review": null,
      "escalated": false
    }
  ]
}
```

## Design notes

- **Determinism first**: the evidence-gathering pipeline is pure Python on top
  of `ast`. The LLM never has to "find" where a sink is — it's pre-resolved.
- **Structured output everywhere**: both Analyzer and Reviewer ultimately emit
  pydantic objects (`Analysis` / `Review`). No regex parsing of model output.
- **Tools viajan por MCP**: even locally, tools are consumed via the MCP
  channel so the same surface is available to third-party MCP clients.
- **Parallelism**: LangGraph's `Send` API dispatches findings concurrently;
  aggregation is a list reducer (`operator.add`) on `OrchestratorState.results`.
- **No backwards-compat cruft**: this is a greenfield technical assessment;
  there are no feature flags or legacy shims.

## What is intentionally out of scope

- Languages other than Python.
- Vulnerability classes beyond SQLi / SSRF / CMDi.
- A taint analysis engine of our own (we trust the inbound `findings.json`).
- Checkpointing / durable runs.
