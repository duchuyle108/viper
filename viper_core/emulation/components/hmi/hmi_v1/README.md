# ViPER HMI

FastAPI-based HMI for process/PLC supervision with shared management API support.

## Features

- Login page
- Multi-process support driven by runtime config
- Process-type dispatch, currently `basic_water_tank`
- Shared management API endpoints under `/info`, `/config`, `/debug`, and `/network`
- Runtime parameter updates for supported process types
- Docker-ready

---

# Build

```bash
docker build -f hmi/hmi_v1/Dockerfile -t viper/hmi_v1:latest ../..
```

---

# Run

```bash
docker run \
  -p 8000:8000 \
  -e IMMUTABLE_CONFIG_JSON='{"component_type":"hmi","component_name":"hmi-0"}' \
  -e RUNTIME_CONFIG_JSON='{
    "common":{"log_level":"INFO"},
    "dynamic":{"poll_interval_seconds":2.0,"lambda_per_min":0.0},
    "processes":[
      {
        "name":"water-tank-0",
        "type":"basic_water_tank",
        "plc_ip":"10.0.0.11",
        "plc_modbus_port":502
      }
    ]
  }' \
  viper/hmi_v1:latest
```

---

# Access

```text
http://localhost:8000
```

Default credentials:

```text
admin
admin123
```

---

# Basic Water Tank Mapping

| Variable     | Address |
|---------------|----------|
| level         | %IW100   |
| level_pct     | %IW101   |
| min_level     | %MW0     |
| max_level     | %MW1     |

---

# Notes

- Uses ModbusTCP
- `basic_water_tank` register mapping is hardcoded in the handler
- Browser refresh interval follows `dynamic.poll_interval_seconds`
- Intended for lab/simulation usage
