# syntax=docker/dockerfile:1.7
FROM python:3.11-slim

ENV GIT_TERMINAL_PROMPT=0 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update && apt-get install -y --no-install-recommends git curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
# GIT_TOKEN reaches this step as a build secret: it is used for the install only and is not stored in the image.
RUN --mount=type=secret,id=git_token,required=false \
    set -e; \
    if [ -s /run/secrets/git_token ]; then \
        git config --global url."https://x-access-token:$(cat /run/secrets/git_token)@github.com/".insteadOf "https://github.com/"; \
    else \
        echo "NOTE: no GIT_TOKEN given, so this only works if the library repository is public."; \
    fi; \
    pip install -r requirements.txt; \
    rm -f /root/.gitconfig

COPY . .
RUN useradd --create-home app && mkdir -p /data && chown app /data
USER app

# DATA_DIR is the volume: results, logs and settings live here and survive container restarts and rebuilds.
ENV DATA_DIR=/data DASHBOARD_HOST=0.0.0.0 AGENT_HOST=0.0.0.0 PORT=8001 AGENT_PORT=9000
VOLUME /data
EXPOSE 8001 9000
ENTRYPOINT ["sh", "/app/docker-entrypoint.sh"]
CMD ["dashboard"]
