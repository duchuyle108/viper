# ViPER HMI

Simple FastAPI-based HMI for OpenPLC water tank systems using ModbusTCP.

## Features

- Login page
- Multi-PLC support
- Polling of:
  - level
  - level_pct
  - min_level
  - max_level
- Runtime PLC configuration
- Update min/max levels
- Docker-ready

---

# Build

```bash
docker build -t viper-hmi .
```

---

# Run

```bash
docker run \
  -p 8000:8000 \
  -e PLC_CONFIG='[
    {
      "id":"tank-1",
      "name":"Tank 1",
      "ip":"10.0.0.11",
      "port":502,
      "unit_id":1
    }
  ]' \
  viper-hmi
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

# OpenPLC Mapping

| Variable     | Address |
|---------------|----------|
| level         | %IW100   |
| level_pct     | %IW101   |
| min_level     | %MW0     |
| max_level     | %MW1     |

---

# Notes

- Uses ModbusTCP
- Assumes OpenPLC register mapping
- Poll interval currently browser refresh based
- Intended for lab/simulation usage