FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

RUN pip install --no-cache-dir pytest==8.4.1 \
    && useradd --create-home --uid 1000 agent
WORKDIR /app
COPY --chown=agent:agent meter/ /app/meter/
RUN chown agent:agent /app
USER agent
