# Agent provider setup

The application supports an OpenAI-compatible Chat Completions JSON-schema endpoint, local Ollama chat with a JSON schema, and an explicit deterministic offline fallback. The same provider serves the six lightweight roles. Deterministic services and gates never depend on a model's arithmetic.

Install the integration overlay into the existing native environment:

```sh
python -m pip install -r requirements-agents-lock.txt
python -m pip install -e ".[dev,market,context,agents]"
```

On Windows use `.venv\Scripts\python.exe`. On macOS create a native environment with `python3 -m venv .venv`, then `source .venv/bin/activate`. Do not copy the Windows environment. The official SDK's `pywin32` dependency has a Windows-only marker; application code uses portable SDK subprocess transport. Native M1 installation/execution remains untested.

## Local Ollama

The development machine's existing Ollama service exposed `llama3.1:8b` and `qwen3:8b`. The genuine smoke test used **llama3.1:8b**; no model was downloaded. These names describe this machine, not guaranteed Mac availability. Use an already installed model that supports the requested structured output.

Copy `.env.example` to the ignored `.env`, preserving any existing user settings. For local inference:

```dotenv
MACROSWING_PROVIDER=ollama
MACROSWING_MODEL=llama3.1:8b
MACROSWING_OLLAMA_URL=http://127.0.0.1:11434
MACROSWING_PROVIDER_TIMEOUT=20
MACROSWING_PROVIDER_RETRIES=0
MACROSWING_MAX_OUTPUT_TOKENS=1200
```

Start the installed Ollama service before using the application. `python -m macroswing.harness.cli provider` reports configuration readiness; actual successful inference is separately recorded, not inferred from configuration. Do not download a model as part of normal application startup. The adapter uses non-streaming `/api/chat`, a schema in `format`, and bounded `num_predict`, consistent with the [official Ollama chat API](https://docs.ollama.com/api/chat).

## OpenAI-compatible remote service

Set `MACROSWING_PROVIDER=openai`, `MACROSWING_MODEL` to the model available in your account, `MACROSWING_BASE_URL` to the approved API base URL, and `MACROSWING_API_KEY` locally. `OPENAI_API_KEY` is also recognized. Never place a real key in the example file, reports, prompts or version control. Provider settings exclude the key from serialization. Error audits record exception types, not credential-bearing request objects.

Paid requests require explicit approval under AGENTS.md. After approving them, set `MACROSWING_ALLOW_PAID=true`. Local inference needs no such flag. This workstream made no paid remote request; remote protocol behavior was exercised with clearly labeled HTTP mocks, not a real remote account.

The adapter sends Chat Completions messages, `max_completion_tokens`, and `response_format` with a strict JSON schema. The configured endpoint/model must support these fields. Unsupported formats, refusal/missing content, malformed JSON, schema failures, HTTP errors and timeouts produce explicit errors and bounded retries, then the application falls back safely. See the [official OpenAI structured-output documentation](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=chat). No specific remote model availability or pricing is assumed.

## Offline presentation mode

Set `MACROSWING_PROVIDER=offline`. No model endpoint is called. The application still initializes a real MCP client/server, queries genuine artifacts, runs deterministic gates, produces grounded structured facts and records review/replay. The parser is a bounded ticker/topic/horizon recognizer; it is explicitly **not an LLM**. Arbitrary language understanding is not claimed in this mode. Explicit ticker/date/horizon inputs are available when a question is ambiguous.

```sh
python -m macroswing.harness.cli analyze "Why was the ASELS Bollinger strategy rejected despite positive returns?"
python -m macroswing.harness.cli history
python -m macroswing.harness.cli replay ANALYSIS_UUID
```

Only a real reviewer should execute review commands:

```sh
python -m macroswing.harness.cli review ANALYSIS_UUID ACCEPT --reviewer "Your name" --reason "Your actual review rationale"
python -m macroswing.harness.cli review ANALYSIS_UUID MODIFY --reviewer "Your name" --reason "Your actual rationale" --action INVESTIGATE
```

Review does not remove data blocks or manufacture candidate eligibility. Accepted/modified/rejected decisions are appended to memory. Pending reviews remain pending; no demonstration creates artificial approvals.
