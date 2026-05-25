#!/bin/sh

set -eu

: "${PLCS_JSON:=[]}"

CONFIG_DIR="/home/engineer/.config/openplc"
CONFIG_FILE="${CONFIG_DIR}/plcs.json"

mkdir -p "$CONFIG_DIR"

echo "$PLCS_JSON" | jq '.' > "$CONFIG_FILE"

chown -R engineer:engineer /home/engineer/.config
chmod 600 "$CONFIG_FILE"