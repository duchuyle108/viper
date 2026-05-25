#!/usr/bin/env bash
set -euo pipefail

TOPO="viper-s1-{{emu_id}}.clab.yaml"

SW1="viper-s1-{{emu_id}}-sw1"
SW2="viper-s1-{{emu_id}}-sw2"

need() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1"
    exit 1
  }
}

need sudo
need clab
need ovs-vsctl

echo "[*] Destroying lab: ${TOPO}"
sudo clab destroy -t "${TOPO}" --cleanup || true

echo "[*] Cleaning OVS mirrors"

sudo ovs-vsctl --if-exists clear Bridge "${SW1}" mirrors || true
sudo ovs-vsctl --if-exists clear Bridge "${SW2}" mirrors || true

for uuid in $(sudo ovs-vsctl --format=csv --no-heading --columns=_uuid list mirror 2>/dev/null | tr -d '\r'); do
  [ -n "$uuid" ] && sudo ovs-vsctl -- --if-exists destroy mirror "$uuid" || true
done

echo "[*] Deleting OVS bridges"

sudo ovs-vsctl --if-exists del-br "${SW1}" || true
sudo ovs-vsctl --if-exists del-br "${SW2}" || true

echo "[*] Post-clean OVS state:"
sudo ovs-vsctl show || true

echo "[+] Destroy complete."