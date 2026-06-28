FROM kalilinux/kali-rolling

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    nmap \
    hydra \
    sshpass \
    curl \
    netcat-openbsd \
    iproute2 \
    net-tools \
    telnet \
    smbclient \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY attacker/attacker_v1/requirements.txt /app/requirements.txt

RUN pip3 install --break-system-packages -r requirements.txt

COPY attacker/attacker_v1/app /app/app
COPY common /app/common

EXPOSE 9999

CMD ["sh", "-c", "uvicorn app.main:app --host ${MGMT_API_HOST:-0.0.0.0} --port ${MGMT_API_PORT:-9999}"]
