FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y \
    openssh-client \
    sshpass \
    iproute2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/viper-client

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY apps ./apps
COPY scripts ./scripts
COPY config ./config

RUN chmod +x ./scripts/entrypoint.sh

CMD ["./scripts/entrypoint.sh"]