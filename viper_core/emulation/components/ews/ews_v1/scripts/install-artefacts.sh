#!/bin/sh

set -eu

cp /opt/ews/artefacts/notes.txt /home/engineer/notes.txt
cp /opt/ews/artefacts/maintenance.log /home/engineer/maintenance.log
cp /opt/ews/artefacts/operator-cheatsheet.txt /home/engineer/operator-cheatsheet.txt

if [ -f /opt/ews/artefacts/todo.txt ]; then
    cp /opt/ews/artefacts/todo.txt /home/engineer/todo.txt
fi

if [ -f /opt/ews/artefacts/plc_inventory.csv ]; then
    cp /opt/ews/artefacts/plc_inventory.csv /home/engineer/plc_inventory.csv
fi

mkdir -p /home/engineer/plc_tools

cat > /home/engineer/plc_tools/check_modbus.sh <<EOF
#!/bin/sh

plcctl modbus
EOF

chmod +x /home/engineer/plc_tools/check_modbus.sh

chown -R engineer:engineer \
    /home/engineer/notes.txt \
    /home/engineer/maintenance.log \
    /home/engineer/operator-cheatsheet.txt \
    /home/engineer/plc_tools

if [ -f /home/engineer/todo.txt ]; then
    chown engineer:engineer /home/engineer/todo.txt
fi

if [ -f /home/engineer/plc_inventory.csv ]; then
    chown engineer:engineer /home/engineer/plc_inventory.csv
fi