# Ready-to-Paste Snippet for `alpeshrocks/README.md`

Paste the section below under `## Experiments on my MacBook` (or right before `## Inference and systems`) in `alpeshrocks/README.md`. All numbers are grounded in the sibling JSONL evaluations summarized by `fde-portfolio-and-playbooks/scripts/aggregate_fde_results.py`. Re-run that script and update the prose if you run larger models later.

---

## Forward deployed AI systems

Four standalone reliability benchmarks and one [playbook hub](https://github.com/alpeshrocks/fde-portfolio-and-playbooks) that extend [enterprise-ops-agent](https://github.com/alpeshrocks/enterprise-ops-agent), [data-analyst-agent](https://github.com/alpeshrocks/data-analyst-agent), [durable-agent-orchestrator](https://github.com/alpeshrocks/durable-agent-orchestrator), [agent-policy-compiler](https://github.com/alpeshrocks/agent-policy-compiler), and [mcp-fault-injection-proxy](https://github.com/alpeshrocks/mcp-fault-injection-proxy).

| System | What I tested | What happened |
| --- | --- | --- |
| [ops-copilot-workbench](https://github.com/alpeshrocks/ops-copilot-workbench) | Grounded freight-claim extraction, selective abstention, and Saga writebacks under injected faults | Citation verification cut false actions on unresolvable claims from **8/8** to **0/8** on `llama3.2:latest`. Across 100 faulted workflows, Saga rollbacks kept **100/100** ledgers balanced vs. **62/100** for naive sequential writes (**12** double charges). |
| [operational-ontology-fusion](https://github.com/alpeshrocks/operational-ontology-fusion) | Schema-drift firewall and entity resolution across ERP, CRM, PO, and invoice feeds | The firewall caught **21/21** injected bad records with **0** silent corruptions (baseline corrupted **19/21**). Adding a `llama3.2:latest` grey-zone tie-breaker lifted F1 from **0.905** to **0.980**, but falsely merged **3/40** sister subsidiaries (**$621,212** downstream exposure). |
| [ai-shadow-deployment-gate](https://github.com/alpeshrocks/ai-shadow-deployment-gate) | Dollar-weighted promotion gating, drift detection, and noisy SME feedback loops | A raw `llama3.2:latest` candidate lost **$100,790/1k** cases (max loss **$5,387**); adding the dollar gate capped max loss at **$12** and switched it to **CANARY** under drift. With 15% noisy SME overrides, the Day-1 regression gate missed **2/2** harmful patches. |
| [enterprise-pii-dlp-gateway](https://github.com/alpeshrocks/enterprise-pii-dlp-gateway) | Hybrid PII redaction, tokenized LLM utility, tenant isolation, and air-gapped preflight | Hybrid detection lifted F1 from **53.1%** (**130/160** traps falsely redacted) to **100.0%** (**0/160**). On 30 classification tasks, redaction changed accuracy by **+3.3 pp** (`llama3.2:latest`) and **0.0 pp** (`qwen2.5-coder:latest`). Tenant isolation cut leaks from **34/40** to **0/40**; preflight caught **12/12** cases. |
| [fde-portfolio-and-playbooks](https://github.com/alpeshrocks/fde-portfolio-and-playbooks) | Cross-repo JSONL aggregator and three 14-day pilot playbooks | Regenerates summary tables directly from raw sibling JSONLs and checks playbook completeness offline with zero runtime dependencies. |
