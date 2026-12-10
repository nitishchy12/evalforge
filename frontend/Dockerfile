FROM python:3.12-slim AS fixtures
WORKDIR /src
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv==0.11.32 && uv sync --locked --no-dev --no-install-project
COPY app app
COPY benchmarks benchmarks
COPY scripts/frontend_fixtures.py scripts/frontend_fixtures.py
COPY reports/development/experiment.json reports/development/experiment.json
COPY reports/heldout/experiment.json reports/heldout/experiment.json
RUN .venv/bin/python -m scripts.frontend_fixtures
FROM node:24-bookworm-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
COPY --from=fixtures /src/frontend/public/fixtures public/fixtures
RUN npm run build
FROM nginxinc/nginx-unprivileged:stable-alpine
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=ui /ui/dist /usr/share/nginx/html
