#!/usr/bin/env bash
set -euo pipefail

TOPO="example_0.clab.yaml"
SW1="example-0-sw1"
SW2="example-0-sw2"
VLAN_CONTROL=10

need() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1"
    exit 1
  }
}

need sudo
need clab
need docker
need ovs-vsctl

echo "[*] Pre-creating OVS bridges"
sudo ovs-vsctl --may-exist add-br "${SW1}"
sudo ovs-vsctl --may-exist add-br "${SW2}"
sudo ovs-vsctl set-fail-mode "${SW1}" standalone || true
sudo ovs-vsctl set-fail-mode "${SW2}" standalone || true

echo "[*] Deploying topology: ${TOPO}"
sudo clab deploy -t "${TOPO}"

echo "[*] Configuring ${SW1}"
sudo ovs-vsctl set port sw1-router vlan_mode=native-untagged trunks="${VLAN_CONTROL}"
sudo ovs-vsctl set port sw1-plc-0 tag="${VLAN_CONTROL}"
sudo ovs-vsctl set port sw1-plc-1 tag="${VLAN_CONTROL}"

echo "[*] ${SW2} is plain L2 process switch; no VLAN configuration needed"

echo "[*] Restarting application containers after OVS port configuration"
sleep 2
sudo docker restart \
  clab-example-0-plc-0 \
  clab-example-0-plc-1 \
  clab-example-0-hmi-0 \
  clab-example-0-ews-0 \
  >/dev/null

echo "[*] OVS state"
sudo ovs-vsctl show || true

echo "[+] Deploy complete."
