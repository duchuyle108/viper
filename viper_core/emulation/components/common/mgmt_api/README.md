# Common Management API

Shared FastAPI management API for emulation components.

This package provides:

- a common route layout for host and component management
- a base provider class that components subclass to supply behavior
- optional component-specific `/agent/*` routes

## Route Groups

- `/info`
- `/config`
- `/network`
- `/control`
- `/debug`
- `/agent` (optional)

## Shared Endpoints

### Info

- `GET /info`
  - aggregate component information
- `GET /info/health`
  - liveness-style signal
- `GET /info/status`
  - operational status
- `GET /info/capabilities`
  - supported feature groups and options

### Config

- `GET /config`
  - returns component config exposed through the common provider
- `PATCH /config`
  - applies runtime config updates
- `POST /config/reset`
  - clears persisted runtime overrides and restores runtime defaults from `RUNTIME_CONFIG_JSON`

### Network

- `GET /network/interfaces`
  - returns interface data from `ip -j addr`
- `POST /network/interface-ip`
  - flushes existing addresses on one interface, assigns a CIDR, then brings the link up

Request body:

```json
{
  "interface": "eth1",
  "cidr": "10.1.1.10/24"
}
```

### Control

- `POST /control/restart`
  - component-defined restart behavior
- `POST /control/disconnect`
  - brings specified interfaces down without flushing IP addresses
- `POST /control/connect`
  - brings specified interfaces back up
- `POST /control/reset`
  - component-defined reset behavior

Disconnect and connect request body:

```json
{
  "interfaces": ["eth1"]
}
```

### Debug

- `GET /debug/logs`
  - tails a configured log file
- `POST /debug/exec`
  - runs an arbitrary command in argv form when command execution is enabled

Logs query parameters:

- `lines`
  - optional
  - example: `/debug/logs?lines=10`

Exec request body:

```json
{
  "argv": ["ip", "addr"],
  "timeout_s": 10
}
```

## Optional Agent Endpoints

These routes are mounted only when the provider exposes an agent API.

- `GET /agent/config`
- `GET /agent/status`
- `POST /agent/act`

Act request body:

```json
{
  "action": "some-action",
  "params": {}
}
```

## Environment Variables

- `MGMT_API_HOST`
  - default: `0.0.0.0`
- `MGMT_API_PORT`
  - default: `9999`
- `MGMT_API_ENABLE_COMMAND_EXEC`
  - default: `1`
- `MGMT_API_DEFAULT_COMMAND_TIMEOUT_S`
  - default: `10`
- `MGMT_API_MAX_COMMAND_TIMEOUT_S`
  - default: `60`
- `MGMT_API_LOG_FILE_PATH`
  - default: `/viper_tmp/viper.log`
- `MGMT_API_DEFAULT_LOG_LINES`
  - default: `200`
- `MGMT_API_MAX_LOG_LINES`
  - default: `5000`

## Provider Model

Components usually extend the API by subclassing `MgmtProvider`.

Use provider overrides when:

- the endpoint path stays the same
- the request and response shape stay the same
- only the behavior changes

Typical methods to override:

- `health()`
- `status()`
- `get_info()`
- `get_capabilities()`
- `get_common_config()`
- `update_common_config()`
- `reset_common_config()`
- `restart_component()`
- `disconnect_component(interfaces)`
- `reconnect_component(interfaces)`
- `reset_component()`
- `get_agent_config()`
- `get_agent_status()`
- `act_on_agent()`

## Router Extension Model

The common API mounts route groups through provider hooks.

Default hooks:

- `build_info_router()`
- `build_config_router()`
- `build_network_router()`
- `build_control_router()`
- `build_debug_router(config)`
- `build_agent_router()`

A component can:

- keep the default common router for a group
- override provider logic only
- replace a whole route group by overriding one of the router hook methods
- add extra routes separately with `include_router(...)`

## Config Integration

This API works well with `common.config.ConfigManager`.

Typical runtime model:

- immutable config from `IMMUTABLE_CONFIG_JSON`
- runtime defaults from `RUNTIME_CONFIG_JSON`
- runtime overrides persisted to file
- effective runtime config = defaults + overrides

`POST /config/reset` is intended to clear the persisted runtime overrides layer only.

## Operational Notes

- network endpoints require the `ip` command to be available in the image, usually via `iproute2`
- `/control/disconnect` and `/control/connect` use link down/up semantics so existing interface IP configuration is preserved in normal Linux behavior
- `/debug/exec` is intentionally sensitive and should only be enabled in trusted environments
