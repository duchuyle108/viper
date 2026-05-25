#!/usr/bin/env bash
set -euo pipefail

TOPO="viper-s1-{{emu_id}}.clab.yaml"
BR="viper-s1-{{emu_id}}-sw"          # OVS bridge datapath name (matches your switch node name)

# VLAN plan
VLAN_ENTERPRISE=10
VLAN_SUPERVISORY=20
VLAN_CONTROL=30
VLAN_SECURITY=99

TRUNKS="${VLAN_ENTERPRISE},${VLAN_SUPERVISORY},${VLAN_CONTROL},${VLAN_SECURITY}"

# Mirror mode: trunk|access
#   trunk  -> mirror only sw-router to sw-defender (recommended)
#   access -> mirror endpoint ports (duplicates likely)
MIRROR_MODE="${MIRROR_MODE:-trunk}"

need() { command -v "$1" >/dev/null 2>&1 || { echo "Missing required command: $1"; exit 1; }; }
need sudo
need clab
need ovs-vsctl

echo "[*] Pre-creating OVS bridge datapath: ${BR}"
sudo ovs-vsctl --may-exist add-br "${BR}"
sudo ovs-vsctl set-fail-mode "${BR}" standalone || true

echo "[*] Deploying topology: ${TOPO}"
sudo clab deploy -t "${TOPO}"

echo "[*] Ports on ${BR}:"
sudo ovs-vsctl list-ports "${BR}"

echo "[*] Configuring VLAN access ports + router trunk"
# Access ports
sudo ovs-vsctl set port sw-attacker  tag="${VLAN_ENTERPRISE}"
sudo ovs-vsctl set port sw-client-1  tag="${VLAN_ENTERPRISE}"
sudo ovs-vsctl set port sw-client-2  tag="${VLAN_ENTERPRISE}"
sudo ovs-vsctl set port sw-hmi       tag="${VLAN_SUPERVISORY}"
sudo ovs-vsctl set port sw-ews       tag="${VLAN_SUPERVISORY}"
sudo ovs-vsctl set port sw-plc       tag="${VLAN_CONTROL}"
sudo ovs-vsctl set port sw-defender tag="${VLAN_SECURITY}"

# Trunk to router
sudo ovs-vsctl set port sw-router trunks="${TRUNKS}"

echo "[*] Clearing mirrors on ${BR}"
sudo ovs-vsctl clear Bridge "${BR}" mirrors

if [[ "${MIRROR_MODE}" == "trunk" ]]; then
  echo "[*] SPAN trunk-only: sw-router -> sw-defender (both directions)"
  sudo ovs-vsctl \
    -- --id=@out   get Port sw-defender \
    -- --id=@trunk get Port sw-router \
    -- --id=@m create Mirror name=mirror-trunk \
         select_src_port=@trunk select_dst_port=@trunk output_port=@out \
    -- set Bridge "${BR}" mirrors=@m
elif [[ "${MIRROR_MODE}" == "access" ]]; then
  echo "[*] SPAN access ports -> sw-defender (both directions; duplicates likely)"
  sudo ovs-vsctl \
    -- --id=@out get Port sw-defender \
    -- --id=@p1  get Port sw-attacker \
    -- --id=@p2  get Port sw-client-1 \
    -- --id=@p3  get Port sw-client-2 \
    -- --id=@p4  get Port sw-hmi \
    -- --id=@p5  get Port sw-ews \
    -- --id=@p6  get Port sw-plc \
    -- --id=@m create Mirror name=mirror-access \
         select_src_port=@p1,@p2,@p3,@p4,@p5, @p6 \
         select_dst_port=@p1,@p2,@p3,@p4,@p5, @p6 \
         output_port=@out \
    -- set Bridge "${BR}" mirrors=@m
else
  echo "[!] Unknown MIRROR_MODE='${MIRROR_MODE}' (use trunk|access)"
  exit 1
fi

echo "[*] Verify (OVS):"
sudo ovs-vsctl list port sw-attacker | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw-hmi      | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw-plc      | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list port sw-router   | egrep 'name|tag|trunks' || true
sudo ovs-vsctl list Mirror || true
sudo ovs-vsctl get Bridge "${BR}" mirrors || true

echo "[+] Deploy complete."