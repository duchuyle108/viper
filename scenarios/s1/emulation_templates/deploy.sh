#!/usr/bin/env bash
set -euo pipefail

TOPO="viper-s1-{{emu_id}}.clab.yaml"

SW1="viper-s1-{{emu_id}}-sw1"
SW2="viper-s1-{{emu_id}}-sw2"

VLAN_CONTROL=10
VLAN_SUPERVISORY=20
VLAN_ENTERPRISE=30
VLAN_SECURITY=99

TRUNKS="${VLAN_CONTROL},${VLAN_SUPERVISORY},${VLAN_ENTERPRISE},${VLAN_SECURITY}"

need() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1"
    exit 1
  }
}

need sudo
need clab
need ovs-vsctl

echo "[*] Pre-creating OVS bridges"
sudo ovs-vsctl --may-exist add-br "${SW1}"
sudo ovs-vsctl --may-exist add-br "${SW2}"

sudo ovs-vsctl set-fail-mode "${SW1}" standalone || true
sudo ovs-vsctl set-fail-mode "${SW2}" standalone || true

echo "[*] Deploying topology: ${TOPO}"
sudo clab deploy -t "${TOPO}"

echo "[*] Configuring ${SW1} VLAN ports"

# Router trunk
sudo ovs-vsctl set port sw1-router trunks="${TRUNKS}"

# Control VLAN
sudo ovs-vsctl set port sw1-plc-0 tag="${VLAN_CONTROL}"
sudo ovs-vsctl set port sw1-plc-1 tag="${VLAN_CONTROL}"

# Supervisory VLAN
sudo ovs-vsctl set port sw1-hmi-0 tag="${VLAN_SUPERVISORY}"
sudo ovs-vsctl set port sw1-hmi-1 tag="${VLAN_SUPERVISORY}"
sudo ovs-vsctl set port sw1-ews-0 tag="${VLAN_SUPERVISORY}"

# Enterprise VLAN
sudo ovs-vsctl set port sw1-client-0 tag="${VLAN_ENTERPRISE}"
sudo ovs-vsctl set port sw1-client-1 tag="${VLAN_ENTERPRISE}"
sudo ovs-vsctl set port sw1-attacker tag="${VLAN_ENTERPRISE}"

# Security / watcher VLAN
sudo ovs-vsctl set port sw1-watcher tag="${VLAN_SECURITY}"

echo "[*] Clearing existing mirrors on ${SW1}"
sudo ovs-vsctl clear Bridge "${SW1}" mirrors || true

for uuid in $(sudo ovs-vsctl --format=csv --no-heading --columns=_uuid list mirror 2>/dev/null | tr -d '\r'); do
  [ -n "$uuid" ] && sudo ovs-vsctl -- --if-exists destroy mirror "$uuid" || true
done

echo "[*] Configuring watcher mirror on ${SW1}"

sudo ovs-vsctl \
  -- --id=@out get Port sw1-watcher \
  -- --id=@router get Port sw1-router \
  -- --id=@m create Mirror name=mirror-sw1-router \
       select_src_port=@router select_dst_port=@router output_port=@out \
  -- set Bridge "${SW1}" mirrors=@m

echo "[*] ${SW2} is plain L2 process switch; no VLAN or mirror configured"

echo "[*] Verifying ${SW1}"
sudo ovs-vsctl list-ports "${SW1}"
sudo ovs-vsctl list port sw1-router | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw1-plc-0 | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw1-plc-1 | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw1-hmi-0 | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw1-hmi-1 | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw1-ews-0 | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw1-client-0 | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw1-client-1 | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw1-attacker | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw1-watcher | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list Mirror || true
sudo ovs-vsctl get Bridge "${SW1}" mirrors || true

echo "[*] Verifying ${SW2}"
sudo ovs-vsctl list-ports "${SW2}"
sudo ovs-vsctl show || true

echo "[+] Deploy complete."