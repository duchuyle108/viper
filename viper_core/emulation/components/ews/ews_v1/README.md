# EWS OpenPLC Image

Containerised Engineering Workstation for OpenPLC-based ICS lab environments.

## Features

- Weak SSH authentication
- Telnet enabled
- OpenPLC web UI interaction using curl
- PLC inventory from environment variables
- Read-only Modbus health checks
- Realistic engineering artefacts and notes

## Default Credentials

```text
engineer:engineer
root:root

## plcctl commands
plcctl Overview
---------------
plcctl is the internal EWS utility for interacting with PLCs.

General format:
    plcctl <mode> <plc_index> <command> [args]

PLC Definitions
---------------
PLCs are indexed from configuration:
    0
    1
    2
    ...

Modes
=====

1. WEB MODE
------------
Interacts with OpenPLC web interface using curl + session cookies.

Usage:
    plcctl web <plc_index> <command>

Implemented Commands
--------------------

start-if-stopped
    Safely starts PLC only if dashboard status == stopped

Example:
    plcctl web 0 start-if-stopped

pseudo-upload <level>
    Uploads ST file from:
        /opt/ews/st_files/

Levels:
    level1
    level2
    level3
    level4
    level5

Example:
    plcctl web 0 pseudo-upload level3

Behaviour:
    - login
    - upload file
    - parse prog_file + epoch_time
    - finalise upload
    - wait briefly
    - ensure PLC running

pseudo-delete
    Finds uploaded pseudo programs and removes them.

Example:
    plcctl web 0 pseudo-delete

Web Mode Internals
------------------
Endpoints:
    /login
    /dashboard
    /upload-program
    /upload-program-action
    /programs
    /remove-program
    /start_plc

Features:
    - session cookie reuse
    - HTML parsing
    - timeout handling
    - upload throttling
    - runtime status parsing

2. MODBUS MODE
---------------
Interacts directly with PLC Modbus service.

Usage:
    plcctl modbus <plc_index> <command>

Purpose
-------
Used for:
    - register reads
    - coil writes
    - process simulation
    - attacker traffic
    - client process interaction

Typical Future Commands
-----------------------
read-coil
write-coil
read-register
write-register
burst-write
random-read

Example Structure
-----------------
plcctl modbus 0 read-register 40001
plcctl modbus 0 write-coil 1 true

Architecture Intent
-------------------
WEB mode:
    Administrative/operator behaviour

MODBUS mode:
    Industrial process/network behaviour

Future Behaviour Simulation
---------------------------
Clients:
    - periodic monitoring
    - uploads
    - modbus polling
    - maintenance actions

Attackers:
    - malicious uploads
    - register tampering
    - coil manipulation
    - delete programs
    - flooding/race conditions