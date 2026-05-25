# ViPER Custom OpenPLC v3 Image

This document describes how to create a reusable OpenPLC v3 image for ViPER with:

- Preloaded PLC program
- Preconfigured Modbus TCP slave device
- Persistent baked runtime state
- Automatic PLC startup
- Runtime device IP/port injection through environment variables

---

# 1. Start Base OpenPLC Container

Run a temporary OpenPLC v3 container:

```bash
docker run -it --name openplc-builder \
    -p 8080:8080 \
    openplc/openplc_v3
```

---

# 2. Configure OpenPLC Through Web UI

Open:

```text
http://localhost:8080
```

Default credentials:

```text
openplc / openplc
```

---

# 3. Upload PLC Program

Upload and compile:

```text
basic_water_tank.st
```

Start the PLC once to verify compilation and execution.

---

# 4. Configure Modbus Device

Navigate to:

```text
Settings -> Slave Devices
```

Add device:

| Field | Value |
|---|---|
| Name | WaterTank |
| Type | Modbus TCP Server |
| IP Address | 172.20.20.2 |
| Port | 5020 |
| Coils | 0-2 |
| Input Registers | 0-2 |
| Holding Registers | 0-0 |
| Discrete Inputs | 0-0 |

Save configuration.

---

# 5. Disable Unnecessary Services

Navigate to:

```text
Settings
```

Disable unused services

- DNP3
- Siemens S7

---

# 6. Create Dedicated User

Create a new runtime user if desired.

Example:

```text
viper / viper
```

---

# 7. Persist OpenPLC Runtime State

Enter container shell:

```bash
docker exec -it openplc-builder bash
```

Create persistent state directory:

```bash
mkdir -p /workdir/viper-state/st_files
```

Copy runtime state:

```bash
cp /docker_persistent/openplc.db \
   /workdir/viper-state/openplc.db

cp /docker_persistent/mbconfig.cfg \
   /workdir/viper-state/mbconfig.cfg

cp /docker_persistent/active_program \
   /workdir/viper-state/active_program

cp -r /docker_persistent/st_files/* \
      /workdir/viper-state/st_files/
```

---

# 8. Replace `start_openplc.sh`

Replace:

```text
/workdir/start_openplc.sh
```

with:

```bash
#!/bin/bash
set -e

WATER_TANK_IP="${WATER_TANK_IP:-172.20.20.2}"
WATER_TANK_PORT="${WATER_TANK_PORT:-5020}"
WATER_TANK_DEVICE_NAME="${WATER_TANK_DEVICE_NAME:-WaterTank}"

PERSISTENT_DIR="/docker_persistent"
VIPER_STATE_DIR="/workdir/viper-state"
DB_FILE="${PERSISTENT_DIR}/openplc.db"
MBCONFIG_FILE="${PERSISTENT_DIR}/mbconfig.cfg"

if [ -d "${PERSISTENT_DIR}" ]; then
    echo "[INFO] Restoring ViPER baked OpenPLC state"

    mkdir -p "${PERSISTENT_DIR}/st_files"

    cp -f "${VIPER_STATE_DIR}/openplc.db" \
          "${DB_FILE}"

    cp -f "${VIPER_STATE_DIR}/active_program" \
          "${PERSISTENT_DIR}/active_program"

    cp -f "${VIPER_STATE_DIR}/mbconfig.cfg" \
          "${MBCONFIG_FILE}"

    rm -rf "${PERSISTENT_DIR}/st_files"
    mkdir -p "${PERSISTENT_DIR}/st_files"

    cp -r "${VIPER_STATE_DIR}/st_files/"* \
          "${PERSISTENT_DIR}/st_files/"

    touch "${PERSISTENT_DIR}/persistent.file"

    echo "[INFO] Updating WaterTank device in openplc.db"

    sqlite3 "${DB_FILE}" "
UPDATE Slave_dev
SET
    ip_address = '${WATER_TANK_IP}',
    ip_port = '${WATER_TANK_PORT}'
WHERE
    dev_name = '${WATER_TANK_DEVICE_NAME}';
"

    echo "[INFO] Updating WaterTank device in mbconfig.cfg"

    sed -i \
        "s/172.20.20.4/${WATER_TANK_IP}/g" \
        "${MBCONFIG_FILE}"

    sed -i \
        "s/5020/${WATER_TANK_PORT}/g" \
        "${MBCONFIG_FILE}"

    echo "[INFO] Current Slave_dev table:"

    sqlite3 -header -column "${DB_FILE}" \
        "SELECT dev_id, dev_name, dev_type, slave_id, ip_address, ip_port FROM Slave_dev;"

    echo "[INFO] Current mbconfig.cfg:"
    cat "${MBCONFIG_FILE}"

    echo "[INFO] Restored baked state into ${PERSISTENT_DIR}"
fi

cd "/workdir/webserver"

/workdir/.venv/bin/python3 webserver.py &

WEB_PID=$!

echo "[INFO] Waiting for webserver startup"
sleep 2

echo "[INFO] Logging into OpenPLC"

LOGIN_STATUS="$(curl -s -o /tmp/login.out -w "%{http_code}" \
    -c /tmp/openplc.cookies \
    -d "username=admin&password=admin" \
    -X POST \
    http://127.0.0.1:8080/login)"

if [ "${LOGIN_STATUS}" != "200" ] && [ "${LOGIN_STATUS}" != "302" ]; then
    echo "[ERROR] OpenPLC login failed. HTTP status: ${LOGIN_STATUS}"
    cat /tmp/login.out
    exit 1
fi

echo "[INFO] Starting PLC program"

START_STATUS="$(curl -s -o /tmp/start_plc.out -w "%{http_code}" \
    -b /tmp/openplc.cookies \
    http://127.0.0.1:8080/start_plc)"

if [ "${START_STATUS}" != "200" ] && [ "${START_STATUS}" != "302" ]; then
    echo "[ERROR] Failed to start PLC program. HTTP status: ${START_STATUS}"
    cat /tmp/start_plc.out
    exit 1
fi

echo "[INFO] PLC start request accepted"

wait "${WEB_PID}"
```

Make executable:

```bash
chmod +x /workdir/start_openplc.sh
```

---

# 9. Commit New Image

Exit shell and commit container:

```bash
docker commit openplc-builder viper-openplc:latest
```

---

# 10. Run Custom Image

Example:

```bash
docker run -it \
    -p 8080:8080 \
    -e WATER_TANK_IP=172.20.20.10 \
    -e WATER_TANK_PORT=5020 \
    viper-openplc:latest
```

---

# 11. Containerlab Example

```yaml
name: viper-lab

topology:
  nodes:

    plc1:
      kind: linux
      image: viper-openplc:latest
      env:
        WATER_TANK_IP: watertank
        WATER_TANK_PORT: "5020"

    watertank:
      kind: linux
      image: viper-watertank:latest
```

---

# Result

The final image:

- Automatically restores PLC runtime state
- Automatically updates target Modbus device
- Automatically starts OpenPLC
- Automatically starts the PLC runtime
- Requires no manual WebUI interaction after deployment