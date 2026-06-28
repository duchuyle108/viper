FROM debian:12-slim

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /opt/ews

RUN apt-get update && apt-get install -y \
    openssh-server \
    openbsd-inetd \
    telnetd \
    inetutils-telnetd \
    curl \
    jq \
    sudo \
    python3 \
    python3-pip \
    net-tools \
    iproute2 \
    iputils-ping \
    procps \
    vim-tiny \
    less \
    ca-certificates \
    samba \
    smbclient \
    iproute2\
    && rm -rf /var/lib/apt/lists/*

COPY ews/ews_v1/requirements.txt /tmp/requirements.txt

RUN pip3 install --break-system-packages -r /tmp/requirements.txt

COPY common ./common
COPY ews/ews_v1/config ./config
COPY ews/ews_v1/scripts ./scripts
COPY ews/ews_v1/app ./app
COPY ews/ews_v1/artefacts ./artefacts
COPY ews/ews_v1/st_files ./st_files

RUN chmod +x /opt/ews/scripts/*.sh \
    && chmod +x /opt/ews/scripts/plcctl

RUN useradd -m -s /bin/bash engineer \
    && echo "engineer:engineer" | chpasswd \
    && echo "root:root" | chpasswd \
    && usermod -aG sudo engineer

RUN mkdir -p /run/sshd /var/run/sshd

COPY ews/ews_v1/config/sshd_config /etc/ssh/sshd_config
COPY ews/ews_v1/config/inetd.conf /etc/inetd.conf
COPY ews/ews_v1/config/motd /etc/motd
COPY ews/ews_v1/config/bashrc_engineer /home/engineer/.bashrc
COPY ews/ews_v1/config/sudoers_engineer /etc/sudoers.d/engineer
COPY ews/ews_v1/config/smb.conf /etc/samba/smb.conf

RUN chmod 440 /etc/sudoers.d/engineer \
    && chown engineer:engineer /home/engineer/.bashrc

RUN ln -sf /opt/ews/scripts/plcctl /usr/local/bin/plcctl

RUN mkdir -p /srv/ews/projects /srv/ews/backups \
    && chown -R engineer:engineer /srv/ews \
    && chmod -R 777 /srv/ews

EXPOSE 22
EXPOSE 23
EXPOSE 139
EXPOSE 445
EXPOSE 9999

CMD ["python3", "-m", "app.main"]
