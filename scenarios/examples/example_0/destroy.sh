#!/usr/bin/env bash
set -euo pipefail

TOPO="example_0.clab.yaml"
SW1="example-0-sw1"
SW2="example-0-sw2"

need() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1"
    exit 1
  }
}

need sudo
need clab
need ovs-vsctl

echo "[*] Destroying topology: ${TOPO}"
sudo clab destroy -t "${TOPO}" --cleanup || true

echo "[*] Removing OVS bridges"
sudo ovs-vsctl --if-exists del-br "${SW1}" || true
sudo ovs-vsctl --if-exists del-br "${SW2}" || true

echo "[*] OVS state"
sudo ovs-vsctl show || true

echo "[+] Destroy complete."
