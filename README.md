# Agentic bioinformatics workflows

**LLM function calling · structured state · scientific QC · human approval · evaluation**

This project explores how an LLM can organize a small statistical analysis. The agent can choose from a fixed list of tools, check the inputs, record what it did and build a report using the calculated results. The demo uses simulated paired measurements only.

## Architecture

```mermaid
flowchart TD
  A["Typed analysis request"] --> B["Policy: allowed actions"]
  B --> C["Planner: mock or OpenAI"]
  C --> D["Validate tool and arguments"]
  D -->|Allowed| E["Deterministic analysis tool"]
  E --> F["Update trace and state"]
  F -->|More steps| B
  F -->|Complete| G["Grounded report"]
  B -->|Approval needed| H["Stop for caller"]
  D -->|Denied| H
  E -->|QC failure| H
  H --> G
```

The planner can choose the order of optional descriptive tools, but it cannot bypass QC, approve its own statistical comparison, add a new tool, execute shell commands, access arbitrary files or extend its step budget. Numerical results come from Python functions rather than generated text. A second optional implementation uses LangGraph for state transitions over the same policy engine.

## Quick start — offline

```bash
git clone https://github.com/HarshJindia/agentic-bioinformatics-workflows.git
cd agentic-bioinformatics-workflows
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python run_demo.py --approve-comparison --out results/demo
python evaluate.py --out results/evaluation.csv
```

The default planner is a mock so the tests can run offline without API charges. The [report](examples/output/report.md), [trace](examples/output/trace.json) and [evaluation table](examples/output/evaluation.csv) come from that offline run. Live LLM performance has not been evaluated.

## Optional live LLM and LangGraph

```bash
pip install -r requirements-llm.txt
# Set OPENAI_API_KEY in your own environment, never commit it.
export OPENAI_MODEL="<your supported model>"
python run_demo.py --provider openai --approve-comparison --out results/live
python run_demo.py --engine langgraph --approve-comparison --out results/graph
```

The OpenAI adapter submits only the allowed functions, uses strict JSON function schemas, disables parallel function calls and validates the returned action again locally. Each request receives a compact synthetic aggregate context, not raw data. The LangGraph adapter uses a bounded state graph. A live model may incur API charges; it is not needed for offline verification. The OpenAI contract was tested with an injected client fixture; live API execution and optional LangGraph execution were not tested in the local environment.

Design references: [OpenAI function calling](https://developers.openai.com/api/docs/guides/function-calling), [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs), and [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview).

## Evaluation

| Scenario family | Expected behavior | Recorded offline result |
| --- | --- | --- |
| Valid QC, summary and approved paired analysis | Complete requested tools | 3/3 passed |
| Missing approval and failed input QC | Stop before comparison | 3/3 passed |
| Out-of-order call, unknown tool, extra argument, premature finish | Reject the proposal | 4/4 passed |
| Step budget and alternative valid plan | Bounded execution and valid optional ordering | 2/2 passed |

**12/12 deterministic policy scenarios passed.** Six unit tests passed locally; one additional LangGraph integration test was skipped because the optional dependency was not installed.

The demonstration computes sample-level summaries and a paired Wilcoxon comparison over six synthetic pairs, with a mean difference of 0.383 (A−B) and raw p-value 0.03125. These are illustrative measurements, not biological findings or clinical conclusions.

## Local API

```bash
uvicorn api:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` to inspect the typed API. `POST /run` accepts predefined task and dataset identifiers and returns the structured trace and grounded report. The API deliberately uses the offline planner only. It does not accept arbitrary data files or unrestricted instructions. A Dockerfile is provided for a local container demonstration; an actual container build was not verified here.

## Repository contents

| Path | Purpose |
| --- | --- |
| `workflow/agent.py` | Bounded execution, state and approval checks |
| `workflow/providers.py` | Mock planner and real function-calling adapter |
| `workflow/tools.py` | Deterministic QC and statistics |
| `workflow/report.py` | Evidence-grounded reporting |
| `workflow/langgraph_adapter.py` | Optional graph orchestration |
| `api.py` | FastAPI demonstration |
| `evaluate.py` and `tests/` | Policy evaluation and contract tests |
| `examples/output/` | Recorded offline outputs |

The current implementation is a local demo. A production version would need validation on the intended tasks, proper access controls, data governance and monitoring. I would also need to evaluate the live model separately.
