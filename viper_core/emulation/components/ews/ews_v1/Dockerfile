FROM debian:12-slim

ENV DEBIAN_FRONTEND=noninteractive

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

COPY requirements.txt /tmp/requirements.txt

RUN pip3 install --break-system-packages -r /tmp/requirements.txt

COPY config /opt/ews/config
COPY scripts /opt/ews/scripts
COPY apps /opt/ews/apps
COPY apps/sambacry_emulator /opt/ews/apps/sambacry_emulator
COPY artefacts /opt/ews/artefacts
COPY st_files /opt/ews/st_files

RUN chmod +x /opt/ews/scripts/*.sh \
    && chmod +x /opt/ews/apps/plcctl/plcctl.py

RUN useradd -m -s /bin/bash engineer \
    && echo "engineer:engineer" | chpasswd \
    && echo "root:root" | chpasswd \
    && usermod -aG sudo engineer

RUN mkdir -p /run/sshd /var/run/sshd

COPY config/sshd_config /etc/ssh/sshd_config
COPY config/inetd.conf /etc/inetd.conf
COPY config/motd /etc/motd
COPY config/bashrc_engineer /home/engineer/.bashrc
COPY config/sudoers_engineer /etc/sudoers.d/engineer
COPY config/smb.conf /etc/samba/smb.conf
COPY apps/benign_activity /opt/ews/apps/benign_activity

RUN chmod +x /opt/ews/apps/benign_activity/benign_activity.py

RUN chmod 440 /etc/sudoers.d/engineer \
    && chown engineer:engineer /home/engineer/.bashrc

RUN ln -sf /opt/ews/apps/plcctl/plcctl.py /usr/local/bin/plcctl

RUN mkdir -p /srv/ews/projects /srv/ews/backups \
    && chown -R engineer:engineer /srv/ews \
    && chmod -R 777 /srv/ews \
    && chmod +x /opt/ews/apps/sambacry_emulator/sambacry_watch.py

EXPOSE 22
EXPOSE 23
EXPOSE 139
EXPOSE 445

ENTRYPOINT ["/opt/ews/scripts/entrypoint.sh"]