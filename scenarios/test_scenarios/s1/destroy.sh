#!/usr/bin/env bash
set -euo pipefail

TOPO="viper-s1-{{emu_id}}.clab.yaml"
BR="viper-s1-{{emu_id}}-sw"   # OVS bridge datapath name

need() { command -v "$1" >/dev/null 2>&1 || { echo "Missing required command: $1"; exit 1; }; }
need sudo
need clab
need ovs-vsctl

echo "[*] Destroying lab: ${TOPO}"
sudo clab destroy -t "${TOPO}" --cleanup || true

echo "[*] Cleaning OVS bridge datapath: ${BR}"

# Detach mirrors
sudo ovs-vsctl --if-exists clear Bridge "${BR}" mirrors || true

# Delete all Mirror rows (safe if empty)
for uuid in $(sudo ovs-vsctl --format=csv --no-heading --columns=_uuid list mirror 2>/dev/null | tr -d '\r'); do
  [[ -n "$uuid" ]] && sudo ovs-vsctl -- --if-exists destroy mirror "$uuid" || true
done

# Delete the bridge (removes ports from OVSDB)
sudo ovs-vsctl --if-exists del-br "${BR}" || true

echo "[*] Post-clean OVS:"
sudo ovs-vsctl show || true

echo "[+] Destroy complete."