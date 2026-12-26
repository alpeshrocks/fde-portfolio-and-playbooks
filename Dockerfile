FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml LICENSE README.md DESIGN.md ./
COPY src ./src
COPY scripts ./scripts
COPY playbooks ./playbooks
COPY docs ./docs
COPY results ./results

RUN pip install --no-cache-dir .

CMD ["fdeplaybooks", "demo"]
