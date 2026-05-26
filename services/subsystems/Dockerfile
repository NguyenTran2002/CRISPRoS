FROM python:3.13-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY shared ./shared
RUN pip install --no-cache-dir .

# Copy the full services/subsystems package so `services.subsystems.*`
# imports in app.py resolve. Other service packages are NOT needed in
# this image and are intentionally excluded.
COPY services/__init__.py ./services/__init__.py
COPY services/subsystems ./services/subsystems

# The subsystem readers + synthesizers load briefs from `/app/source-briefs/`
# at first request (lazy + in-process cached). `shared/subsystems/corpus.py`
# resolves the path via REPO_ROOT = parents[2], so they must live at /app/.
COPY source-briefs ./source-briefs

EXPOSE 8001

CMD ["uvicorn", "services.subsystems.app:app", "--host", "0.0.0.0", "--port", "8001"]
