#!/bin/sh

set -eu

/opt/ews/scripts/render-plc-config.sh
/opt/ews/scripts/install-artefacts.sh
/opt/ews/scripts/setup-services.sh

service smbd start
service nmbd start
service openbsd-inetd start


python3 /opt/ews/apps/sambacry_emulator/sambacry_watch.py &
python3 /opt/ews/apps/benign_activity/benign_activity.py &

exec /usr/sbin/sshd -D
