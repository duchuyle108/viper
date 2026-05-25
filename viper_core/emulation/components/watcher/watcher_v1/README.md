# ViPER Watcher

Traffic observation service for ViPER OT/ICS emulation.

The watcher listens on a mirrored interface and aggregates:
- Enterprise ↔ Supervisory traffic
- Supervisory ↔ Control traffic
- Enterprise ↔ HMI/EWS traffic
- PLC ↔ HMI/EWS traffic
- PLC ↔ Supervisory subnet traffic

---

# API

## Status

```http
GET /status
```

## Start Collection

```http
POST /start-collecting
```

## Stop Collection

```http
POST /stop-collecting
```

Returns aggregated observation statistics.

---

# Environment Variables

## Basic

| Variable | Description |
|---|---|
| LISTEN_IFACE | Interface connected to mirrored switch port |
| BPF_FILTER | Optional libpcap filter |
| SLICE_TIMEOUT_S | Sniff timeout |

---

## Topology

### SUBNETS_JSON

```json
{
  "enterprise": "10.10.10.0/24",
  "supervisory": "10.10.20.0/24",
  "control": "10.10.30.0/24"
}
```

### HOSTS_JSON

```json
{
  "enterprise": {
    "clients": {
      "client-01": "10.10.10.11"
    },
    "attackers": {
      "attacker-01": "10.10.10.100"
    }
  },
  "supervisory": {
    "hmis": {
      "hmi-01": "10.10.20.10"
    },
    "ewss": {
      "ews-01": "10.10.20.20"
    }
  },
  "control": {
    "plcs": {
      "plc-01": "10.10.30.10"
    }
  }
}
```

---

# Run

```bash
docker build -t viper-watcher .
```

```bash
docker run --rm \
  --network host \
  --cap-add NET_RAW \
  --cap-add NET_ADMIN \
  -e LISTEN_IFACE=eth1 \
  -e SUBNETS_JSON='...' \
  -e HOSTS_JSON='...' \
  viper-watcher
```

---

# Notes

The watcher requires:
- mirrored/SPAN traffic
- raw packet capture permissions
- IPv4 traffic