# AI, LLM, and agent features

Sources: OWASP Top 10 for LLM Applications 2026 (https://genai.owasp.org/top-10-for-llm-applications-2026/), OWASP Top 10 for Agentic Applications 2026 (https://genai.owasp.org/top-10-for-agentic-applications-2026/), OWASP AI Exchange, NIST AI RMF.

Core rule: the model is an untrusted component. Its input may contain attacker instructions and its output is attacker-influenceable data. Authority stays in deterministic code.

## Contents
- LLM Top 10 2026 controls
- Agentic Top 10 2026 controls
- Architecture patterns
- RAG and vector stores
- Tool and MCP design
- Cost and abuse limits
- Evaluation and red teaming
- Privacy with model providers

## LLM Top 10 2026 controls

| Risk | Controls |
|---|---|
| LLM01 Prompt Injection | Separate trusted instructions from untrusted content (clearly delimited, labeled as data); never let retrieved/user content grant permissions; least-privilege tools; human approval for consequential actions; output validation; injection classifiers as one layer, not the only one |
| LLM02 Sensitive Information Disclosure | Don't put secrets or other users' data in context; per-user retrieval filtering; redact PII before sending to providers when not needed; output filters for secrets/PII; provider zero-retention options where available |
| LLM03 Excessive Agency | Minimal tool set and scopes per task; read-only by default; tools run with the end user's permissions, not a superuser; confirmations for writes, payments, messages, deletes |
| LLM04 Supply Chain | Pin model versions; vet open-weight models (source, license, safetensors format, no pickle); verify datasets; review MCP servers, plugins, and skills; SBOM/AIBOM for model artifacts |
| LLM05 Data and Model Poisoning | Provenance of fine-tuning and RAG data; restrict who can write to indexed sources; anomaly checks on ingested content; evaluate after each training/data change |
| LLM06 Unbounded Consumption | Per-user and per-tenant token budgets, rate limits, max input/output tokens, timeouts, max agent steps, cost alerts and hard caps |
| LLM07 Misinformation | Ground answers in cited sources; show uncertainty; human review for high-stakes outputs (legal, medical, financial); evaluations for factuality |
| LLM08 Hidden Context Exposure | Assume system prompts, hidden instructions, and tool definitions can be extracted or inferred; keep secrets and authorization logic out of them; enforce rules in code |
| LLM09 Vector and Embedding Weaknesses | Tenant/user-level access control on vector queries (metadata filters enforced server-side); separate indexes for strong isolation; sanitize content before embedding; consider embedding inversion risk for sensitive text |
| LLM10 Improper Output Handling | Treat output as untrusted input: encode before HTML rendering, parameterize before SQL, never `eval`/shell it, validate against a JSON schema (structured outputs), sanitize Markdown links/images (data exfiltration via image URLs) |

## Agentic Top 10 2026 controls

| Risk | Controls |
|---|---|
| ASI01 Agent Goal Hijack | Fixed task scope per run; injected content cannot change goals; plan review for long tasks; detect goal drift |
| ASI02 Tool Misuse and Exploitation | Strict tool schemas; argument validation in code; allowlisted destinations; dry-run mode; per-tool rate limits |
| ASI03 Identity and Privilege Abuse | Agents get their own scoped identities and short-lived credentials; on-behalf-of delegation with the user's permissions; no shared admin tokens |
| ASI04 Agentic Supply Chain Vulnerabilities | Pin and review MCP servers, tools, skills, and prompts; sign/verify where possible; isolate third-party tools |
| ASI05 Unexpected Code Execution | Run generated code only in sandboxes (containers, gVisor, Firecracker, WASM) with no secrets, limited network, CPU/memory/time limits |
| ASI06 Memory and Context Poisoning | Validate and attribute memory writes; per-user memory isolation; expiry; ability to inspect and delete memories |
| ASI07 Insecure Inter-Agent Communication | Authenticate and authorize agent-to-agent messages (mTLS, signed messages); schema-validate; don't treat peer agents as trusted |
| ASI08 Cascading Failures | Circuit breakers, step limits, timeouts, idempotent tools, checkpoints, blast-radius limits per run |
| ASI09 Human-Agent Trust Exploitation | Clear disclosure of AI involvement; show what the agent will do before it acts; avoid persuasive dark patterns; confirmations show real consequences |
| ASI10 Rogue Agents | Monitoring and audit logs of every tool call; anomaly detection; kill switch; revoke credentials quickly |

## Architecture patterns
- Dual-LLM / quarantine pattern: a privileged planner never sees raw untrusted content; a quarantined model processes untrusted content and returns only structured, validated data.
- "Rule of two" for agents: within one session avoid combining (a) untrusted input, (b) access to sensitive data or systems, and (c) ability to change state or communicate externally, unless a human approves.
- Structured outputs with JSON schema validation before any action.
- All model calls go through a server-side gateway that adds auth, rate limits, logging, redaction, and provider keys. Never call model APIs with secret keys from the browser or mobile app.

## RAG and vector stores
- Enforce document ACLs at query time (filter by tenant and user permissions server-side; never trust a client-provided filter).
- Track source and ingestion time for every chunk; allow re-indexing and deletion (privacy rights).
- Strip hidden text, HTML comments, and zero-width characters from ingested documents; label retrieved text as untrusted data in prompts.
- Cite sources in answers so users can verify.

## Tool and MCP design
- Tools are API endpoints: authenticate, authorize per call with the end user's identity, validate arguments, rate-limit, log.
- Prefer narrow tools (`create_invoice_draft`) over generic ones (`run_sql`, `http_request`, `shell`).
- Destructive or external-effect tools require explicit confirmation with a human-readable summary.
- MCP servers: run locally with least privilege or remotely with OAuth; review tool descriptions for hidden instructions (tool poisoning); pin versions; avoid tools that pass tokens through to upstream APIs unchecked.

## Cost and abuse limits
- Per-user daily token/cost budgets; per-request max tokens; concurrency caps.
- Cache safe repeated responses.
- Abuse detection on prompts (jailbreak attempts, mass extraction).
- Kill switch feature flag for every AI feature.

## Evaluation and red teaming
- Eval set of normal tasks plus adversarial cases (direct and indirect injection, data exfiltration via links, tool misuse, PII leakage, jailbreaks); run on every prompt/model change.
- Tools: promptfoo, garak, PyRIT, Inspect.
- Track metrics: task success, refusal correctness, leakage rate, cost per task.

## Privacy with model providers
- Data processing agreements with providers; check training/retention settings; prefer zero-data-retention endpoints for sensitive data.
- Disclose AI processing in the privacy notice; honor deletion across prompts logs, memories, and vector stores.
- Data residency and cross-border transfer requirements (Kenya DPA Part VI, GDPR Chapter V) apply to prompts containing personal data.
