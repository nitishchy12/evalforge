# Retain the local experiment service

The existing checkout has a SQLAlchemy experiment log, a versioned dataset loader, an authenticated FastAPI service and a Streamlit reviewer. Keeping these interfaces preserves stored runs and their assessment history. The public SDK calls the same functions as the web service. The installation includes the input fixtures so a wheel can run outside the source tree.

Lab responses cross a text boundary. Trusted scoring functions interpret the response as data. This supports offline grading on ordinary hardware and puts limits on what the resulting measurements establish. A lab result does not demonstrate safe operation of a general-purpose terminal agent. Such experiments require a separately validated execution environment.

Build the searchable documentation with MkDocs. It consumes the existing Markdown and produces static files suitable for portable hosting. [MkDocs](https://www.mkdocs.org/)
