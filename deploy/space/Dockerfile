# SimpleSim GUI for a Hugging Face Docker Space. Builds from the public GitHub repo at one commit.
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

# Pin a commit SHA in the Space's copy of this file so a rebuild is reproducible.
ARG SIMPLESIM_REF=main
RUN git clone https://github.com/jackstev-edu/SimpleSim.git /app && cd /app && git checkout "$SIMPLESIM_REF" && rm -rf .git practice/results

WORKDIR /app
RUN pip install --no-cache-dir -r requirements-demo.txt

# Train both GPs once at build time (v1 takes minutes), so the first search does not wait for it.
RUN python -c "from src.models.datasets import FAMILY_DIRS; from src.models.gp import trained_gp; [trained_gp(f) for f in FAMILY_DIRS]"

# The app code stays read-only for the runtime user. Only upload, output and ledger folders are writable.
RUN useradd -m -u 1000 user \
    && mkdir -p data/raw data/processed/pydiscovery_gui outputs \
    && chown -R user:user data/raw data/processed/pydiscovery_gui outputs practice/spend.csv
USER user

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOST=0.0.0.0 PORT=7860 SIMPLESIM_MODE=debug
EXPOSE 7860
CMD ["python", "deploy/space/serve.py"]
