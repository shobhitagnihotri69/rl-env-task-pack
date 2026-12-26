FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

RUN useradd --create-home --uid 1000 agent
WORKDIR /app
COPY --chown=agent:agent app.db /app/app.db
RUN chown agent:agent /app
USER agent
