# Basic Water Tank

## Description

A basic water tank model with **binary actuators**, linear dynamics, and simple  physical constraints. 
While the dynamics are not physically accurate, they are sufficient for the scope of the project.
---

## State

| Name  | Description    | Units |
|------|----------------|-------|
| level | Water level    | m     |

---

## Actuators (Binary)

| Name  | Values | Description |
|------|--------|-------------|
| pump | 0 / 1  | Inflow pump command |
| valve | 0 / 1 | Drain valve command |

Any non-zero value is interpreted as $1$.

---

## Parameters

| Name        | Units | Description |
|-------------|-------|-------------|
| min_level   | m     | Minimum allowed water level |
| max_level   | m     | Maximum allowed water level |
| fill_rate   | m/s   | Level increase rate when pump is ON |
| drain_rate  | m/s   | Level decrease rate when valve is OPEN |

---

## Dynamics

At each simulation step, the water level is updated according to:

$$
h_{k+1} = h_k + \left( u_p \, r_{fill} - u_v \, r_{drain} \right)\Delta_t
$$

where:
- $h_k$ is the water level at time step $k$
- $u_p \in \{0,1\}$ is the pump command
- $u_v ∈ {0,1}$ is the valve command
- $r_{fill}$ is the fill rate [m/s]
- $r_{drain}$ is the drain rate [m/s]
- $\Delta_t = \text{time_interval} / 1000$ seconds

After the update, the level is clamped to:

$$
h_{k+1} \in [h_{\min}, h_{\max}]
$$

Pump and valve effects are **independent**.

---

## Sensors

| Name       | Description |
|------------|-------------|
| level      | Current water level |
| level_pct  | Normalized level in [0, 1] |


