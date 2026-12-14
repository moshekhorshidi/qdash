# StreamDash development and demo image.
#   docker build -t streamdash .
#   docker run --rm -p 8501:8501 streamdash                       # sales demo
#   docker run --rm streamdash pytest                             # test suite
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    STREAMLIT_SERVER_HEADLESS=true

WORKDIR /app

# Dependencies first, so editing the source does not reinstall them.
RUN pip install "pandas>=2.0" "streamlit>=1.40" "plotly>=5.18" \
                "pytest>=8" "ruff>=0.6" build twine

COPY . .
RUN pip install --no-deps -e . \
 && useradd --create-home --uid 1000 streamdash \
 && chown -R streamdash /app
USER streamdash

EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')" || exit 1

CMD ["streamlit", "run", "examples/sales_app.py", "--server.address=0.0.0.0", "--server.port=8501"]
