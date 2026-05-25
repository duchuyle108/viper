# ViPER Client

Containerised benign client simulator for ViPER cyberdefence emulation.

The client generates realistic engineering/operator traffic towards:

- EWS systems over SSH
- HMI systems over HTTP

Behaviour is stochastic and driven using an exponential inter-arrival process.

---

# Features

- Weighted EWS/HMI target selection
- SSH-based EWS interactions
- HTTP-based HMI interactions
- Minimal stdout logging
- Long-running lightweight execution
- Configurable randomness

---

# Environment Variables

## CLIENT_ID

Logical client identifier.

Example:

```text
CLIENT_ID=client-01
```

---

## CLIENT_CONFIG_JSON

JSON configuration describing targets and randomness.

Example:

```json
{
  "hosts": [
    {
      "id": "ews-01",
      "type": "ews",
      "ip": "10.10.0.10",
      "ssh_port": 22,
      "username": "engineer",
      "password": "engineer"
    }
  ],
  "randomness": {
    "seed": 1337,
    "lambda_per_hour": 12,
    "host_weights": {
      "ews": 1.0
    }
  }
}
```

---

# Behaviour

## EWS

The client connects over SSH and executes benign plcctl commands such as:

```text
plcctl web 0 dashboard
plcctl modbus 0 all
plcctl web 0 users
```

---

## HMI

The client performs browser-like HTTP activity including:

```text
GET  /login
POST /login
GET  /
POST /plcs/{id}/parameters
POST /logout
GET  /static/*
```

---

# Logging

The client emits minimal stdout logs only.

Example:

```text
2026-05-14T12:00:00+00:00 client=client-01 target=ews-01 type=ews action=dashboard result=ok detail=ok
```

No persistent logs are written inside the container.

---

# Build

```bash
make build
```

---

# Run

Example:

```bash
docker run --rm \
  -e CLIENT_ID=client-01 \
  -e CLIENT_CONFIG_JSON="$(cat config/example-env.json)" \
  viper-client:latest
```