FROM python:3.12-slim-bookworm AS builder

# Reduce noise and prevent bytecode writes
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY ./requirements.txt /app/requirements.txt

# Create a virtualenv with dependencies
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --upgrade pip \
    && /opt/venv/bin/pip install -r /app/requirements.txt

# Copy application source
COPY ./app.py /app/app.py

############
# Final image
############
FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 curl \
    && rm -rf /var/lib/apt/lists/*

# Create an unprivileged user and a writable home and tmp directory
RUN groupadd -r appuser \
    && useradd -r -g appuser -d /home/appuser -s /bin/sh appuser \
    && mkdir -p /home/appuser \
    && chown -R appuser:appuser /home/appuser \
    && mkdir -p /tmp \
    && chmod 1777 /tmp

WORKDIR /app
COPY ./entrypoint.sh /app/entrypoint.sh

# Copy the pre-built virtualenv and application
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app/app.py /app/app.py

# Ensure application files are owned by root and are read-only for everyone
# (non-root process cannot modify its own code)
RUN chown -R root:root /app \
    && find /app -type d -exec chmod 0555 {} \; \
    && find /app -type f -exec chmod 0444 {} \; \
    && chmod -R a+rX /opt/venv
RUN chmod +x /app/entrypoint.sh

EXPOSE 5000

# Drop privileges
USER appuser:appuser

ENTRYPOINT ["/app/entrypoint.sh"]
# Run the Flask app
CMD ["/opt/venv/bin/python", "/app/app.py"]
