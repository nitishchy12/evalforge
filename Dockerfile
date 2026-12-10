FROM python:3.12-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
WORKDIR /opt/evalforge
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PATH="/opt/evalforge/.venv/bin:$PATH"
RUN pip install --no-cache-dir uv==0.11.32 && useradd --create-home --uid 10001 evalforge
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project && uv cache clean
COPY app app
COPY evalforge evalforge
COPY benchmarks benchmarks
COPY dashboard dashboard
COPY .streamlit .streamlit
COPY docs docs
RUN mkdir -p var && chown evalforge:evalforge var && chmod 700 var
USER evalforge
CMD ["uvicorn","app.api:app","--host","0.0.0.0","--port","8000"]
