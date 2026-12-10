# Installation and platform scope

The checkout workflow has been exercised on Ubuntu using Python 3.12, uv and SQLite. Install dependencies once with `uv sync --locked --group docs` and run `uv run --offline evalforge demo` in that checkout. A fresh machine needs network access for its initial dependency installation. The wheel exposes the SDK and CLI. Use the checkout for the dashboard, Compose configuration and documentation source.

On macOS, install uv and Python 3.12, then follow the checkout commands above. macOS has not been exercised for this release. On Windows use Ubuntu under WSL2; the owner credential store uses Unix file ownership and permissions. WSL2 has not been exercised. For the Linux container workflow run `docker compose up --build`, then `docker compose exec api python -m app.cli demo`.

If a service port is occupied, stop the other local service or change the host side of the loopback port mapping. If the database cannot initialize, check that the API user owns its state directory with mode 0700. Use a clean virtual environment if Python is outside the supported 3.12 series. The UI runs through Streamlit and needs no Node install. Provider authentication errors, spending limits and retry behavior are described in [provider configuration](PROVIDERS.md).
