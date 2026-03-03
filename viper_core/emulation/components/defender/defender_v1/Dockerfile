FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

# libpcap is required for sniff(filter=...) with scapy; tcpdump/iproute2 are optional but handy
RUN apt-get update && apt-get install -y --no-install-recommends \
      libpcap0.8 \
      tcpdump \
      iproute2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps first for better layer caching
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy application code
COPY src/ /app/src/
COPY runtime.py /app/runtime.py

EXPOSE 8080

ENTRYPOINT ["python", "/app/runtime.py"]