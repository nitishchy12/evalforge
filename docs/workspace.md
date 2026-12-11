# Evaluation workspace

The React application reads stored evaluation evidence. The public build uses only the two digest-allowlisted scripted reports and bundled benchmark assets. It never accepts credentials. The local build can also connect to FastAPI using a same-origin proxy. A reload clears authentication; only the theme is saved in browser storage. Do not expose the owner API or this proxy on a public interface.

## Run from source

Use Python 3.12, uv and Node 24.15+ from the project root:

    uv sync --locked
    uv run python -m scripts.frontend_fixtures
    uv run uvicorn app.api:app --host 127.0.0.1 --port 8000

In a second terminal:

    cd frontend
    npm ci
    npm run dev -- --port 8080 --strictPort

Open the printed loopback address. Connect in Settings with the token printed privately by `uv run evalforge token`. For containers, use `docker compose up --build`; open the React workspace at http://localhost:8080. The local API binds to port 8000. For historical comparisons only, add `--profile legacy` before `up` to enable Streamlit on port 8501.

## Architecture

Hash routes support static hosting below a repository subpath. Radix handles command search, TanStack Query manages shell and overview requests, and Recharts plots stored category metrics. Review and exploration panels load on demand; Markdown, mathematical notation and Monaco load separately. The chart's Table control exposes exact numerator/denominator pairs. Blind discovery uses its own restricted API projection; it does not need the canonical model report to open an assignment. The public arena is a labeled replay, not an anonymous voting service.

Run `npm test`, `npm run build`, and `npm run test:e2e` from frontend after generating fixtures and installing Playwright Chromium. See [coverage and verification](frontend-review.md) for the workflow map. Live provider credentials stay server-side. No audio transcription, video processing or paid inference is supplied by the demo.
