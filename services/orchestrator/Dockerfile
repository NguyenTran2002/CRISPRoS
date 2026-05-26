FROM python:3.13-slim

WORKDIR /app

# Install shared library + base deps via root pyproject.toml
COPY pyproject.toml README.md ./
COPY shared ./shared
RUN pip install --no-cache-dir .

# The chat-agent's citation-render layer dereferences (document_id,
# unit_id) → (formal header, snippet) against the brief corpus at
# /app/source-briefs/. `shared.subsystems.corpus.load_corpus` resolves
# REPO_ROOT = parents[2] of corpus.py → /app, so the briefs must live
# at /app/source-briefs/. Match what services/subsystems/Dockerfile does.
COPY source-briefs ./source-briefs

# Service code
COPY services/orchestrator ./svc

WORKDIR /app/svc
EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
