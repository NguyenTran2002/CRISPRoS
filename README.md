# CRISPRoS

**Open-source agentic LLM system for CRISPR therapy reasoning.**

Apache 2.0 · UChicago ADSP 32009 graduate research project · external
contributions not accepted (see [CONTRIBUTING.md](CONTRIBUTING.md)).

---

## What it does

CRISPRoS composes deterministic CRISPR analysis tools (variant lookups,
gene/sequence services, ML scorers, off-target enumeration) with an
LLM-driven reasoning pipeline that reads curated source briefs and
queries a versioned gold layer to answer therapy-design questions.

The production stack runs a 7-phase agent loop (scope → resolve →
characterize → strategy → design → contextualize → synthesize) that
emits a structured `TherapyProposal`, `Refusal`, or `InternalError`.
The chat-style frontend ships 9 cached demo cases — including HBB E6V
(sickle cell), TTR (NTLA-2001), KLKB1 (HAE / NTLA-2002), and an
out-of-scope refusal — that replay deterministically in ~1–2 seconds.
Typed messages run live against the production agent.

## Architecture at a glance

Five FastAPI services + a Vite/React frontend, orchestrated with
Docker Compose:

| Service              | Port (host → container) | Purpose                                                                 |
| -------------------- | ----------------------- | ----------------------------------------------------------------------- |
| `orchestrator`       | 8080 → 8000             | Main agent loop, phase pipeline, response synthesis, chat session store |
| `subsystems`         | 8001                    | 3 subsystem readers + synthesizers over the source-brief corpus         |
| `tools-deterministic`| 8002                    | Variant / gene / sequence / citation lookups (NCBI, OMIM, HGNC, etc.)   |
| `tools-ml`           | 8003                    | Heavy ML scorers (CRISPR-M, DeepMEns, DeepBE, ESM-2, R/Bioconductor)    |
| `llm-gateway`        | 8084 → 8004             | Single LLM swap point — Kimi K2.6 (production) and GPT-5.5 (frontier)   |
| `frontend`           | 5173                    | Vite + React 18 demo UI                                                 |

The LLM gateway is the only service that talks to external model
providers. Every other service routes its LLM calls through it, which
keeps cost telemetry + model-pinning + the production-vs-grader
separation clean. See [`docs/architecture-v2.md`](docs/architecture-v2.md)
for the full design.

## Recommended specs (personal-machine deployment)

| Resource         | Recommendation                                                                                                                       |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| CPU              | Modern 8-core (Apple Silicon M1+ or equivalent Intel/AMD)                                                                            |
| RAM              | 16 GB recommended; 12 GB tight; 8 GB will likely OOM `tools-ml` under load                                                            |
| Docker Desktop   | Allocate ≥8 GB RAM and ≥4 CPU cores to the VM. macOS on Apple Silicon uses native arm64 images.                                       |
| Disk             | ~30 GB free. Roughly: 5 GB code + briefs + in-repo ML weights, 5 GB Docker images (tools-ml alone is ~3.5 GB), 6 GB optional CRISPRitz GRCh38 index, 10 GB transient if you rebuild that index. |
| Python (local)   | 3.13+ (optional — only needed for `pip install -e .[dev]`, tests, and IDE support; the services themselves run inside containers).   |
| Network          | Outbound HTTPS to Fireworks AI, OpenAI, NCBI, OMIM, HGNC, UniProt, gnomAD.                                                            |
| GPU              | **Not required** for inference. An RTX-class GPU is only needed if you want to retrain the in-repo ML weights via `training/ml-weights/`. |

First `docker compose up --build` takes 10–20 minutes on a cold cache
(PyTorch CPU, R, Bioconductor, vienna-rna, bowtie/bowtie2 all install
into `tools-ml`). Subsequent builds are incremental.

## API keys

Copy `.env.example` to `.env` and fill the keys below.

| Variable                                | Required for                                              | Free tier                                                              | Sign up                                                                |
| --------------------------------------- | --------------------------------------------------------- | ---------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `FIREWORKS_API_KEY`                     | Production reasoning (Kimi K2.6)                          | Pay-as-you-go (credit on signup)                                       | https://fireworks.ai                                                   |
| `OPENAI_API_KEY`                        | GPT-5.5 — Stage 4 gold-layer + Tier 2 eval grading + frontier fallback | Pay-as-you-go                                                          | https://platform.openai.com                                            |
| `NCBI_API_KEY`, `NCBI_TOOL`, `NCBI_EMAIL` | ClinVar, gene/variant/sequence lookups (Phase 2)         | Free; 10 req/s with key vs 3 req/s anonymous                           | https://www.ncbi.nlm.nih.gov/account/                                  |
| `OMIM_API_KEY`                          | Disease lookup (Phase 2)                                  | Free for academic use                                                  | https://omim.org/api                                                   |
| `OPENFDA_API_KEY`                       | Stage 4 gold-layer rebuilds only (optional for running)   | Free; 240k req/day with key                                            | https://api.data.gov/signup/                                           |
| `GOOGLE_API_KEY`, `ANTHROPIC_API_KEY`   | Optional fallback frontier slots                          | —                                                                      | Leave empty unless swapping                                            |

HGNC, UniProt, and gnomAD GraphQL are used without keys — the clients
respect their anonymous rate limits.

## Setup

```bash
git clone https://github.com/NguyenTran2002/CRISPRoS.git
cd CRISPRoS

# 1. Configure environment
cp .env.example .env
$EDITOR .env

# 2. (Optional) Local Python env for tests + IDE
python3.13 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 3. Bring up the full stack
docker compose up -d --build

# 4. Verify
curl http://localhost:8080/healthz   # orchestrator
curl http://localhost:8084/healthz   # llm-gateway
```

Open `http://localhost:5173` for the frontend.

## Using the demo

The landing page floats 9 demo chips (A–I) covering pipeline runs
(HBB / TTR / HEXA / KLKB1) and educational queries (base editing
primer, Casgevy approval, liver delivery, gene symbols). Clicking a
chip replays a cached SSE event stream in ~1–2 seconds — identical
pipeline cards, identical citations, no LLM in the loop. Typed
messages run live against Kimi K2.6 and exercise the full agent loop
(~30 s to ~3 min wall depending on phase fan-out). The orchestrator's
public endpoint surface is documented in
[`docs/architecture-v2.md`](docs/architecture-v2.md) §8.2.

## Tests

```bash
pytest -m "not slow"   # ~679 fast tests, no external calls
pytest -m slow         # live-gateway integration tests (costs $)
```

## Documentation

Canonical docs live in [`docs/`](docs/README.md). Recommended reading
order:

1. [`docs/architecture-v2.md`](docs/architecture-v2.md) — system design
2. [`docs/IMPLEMENTATION_PLAN-v1.md`](docs/IMPLEMENTATION_PLAN-v1.md) — stage-by-stage build plan
3. [`docs/resources-v1.2.md`](docs/resources-v1.2.md) — locked model choices, API resources
4. [`docs/source-use-policy-v1.md`](docs/source-use-policy-v1.md) — derivative-works methodology

Known issues and v2 carry-forward items are tracked in
[`docs/known-issues/`](docs/known-issues/README.md).

## License

Apache 2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE).

## Citation

If you use CRISPRoS in academic work, please cite as: _forthcoming_.
