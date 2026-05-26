FROM python:3.13-slim

WORKDIR /app

# Install shared library + base deps via root pyproject.toml. The root
# project pins openai, pypdfium2, and Pillow — see pyproject.toml.
COPY pyproject.toml README.md ./
COPY shared ./shared
RUN pip install --no-cache-dir .

# Service code
COPY services/llm-gateway ./svc

WORKDIR /app/svc
EXPOSE 8004

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8004"]
