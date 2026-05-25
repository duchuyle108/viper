#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent))


from inventory import get_plc, load_plcs
from modbus_client import (
    KIND_ALIASES,
    check_modbus,
    modbus_client,
    print_result,
    read_tag,
)
from web_client import get_page, login, pseudo_upload, start_if_stopped


def list_plcs() -> None:
    for index, plc in enumerate(load_plcs()):
        name = plc.get("name", "unknown")
        ip = plc.get("ip", "unknown")

        web_port = plc.get("web_port", 8080)
        modbus_port = plc.get("modbus_port", 502)

        print(
            f"{index:<3} "
            f"{name:<20} "
            f"web={ip}:{web_port} "
            f"modbus={ip}:{modbus_port}"
        )


def web_command(args: list[str]) -> None:
    if len(args) < 2:
        raise SystemExit(
            "Usage: plcctl web <id> <page>"
        )

    _, plc = get_plc(args[0])

    page = args[1]

    if page == "login":
        cookie_file = login(plc)

        print(f"Authenticated to PLC {args[0]}")
        print(f"Cookie file: {cookie_file}")

        return

    if page == "pseudo-upload":
        if len(args) != 3:
            raise SystemExit("Usage: plcctl web <id> pseudo-upload <level>")

        pseudo_upload(plc, args[2])
        return

    if page == "start-if-stopped":
        start_if_stopped(plc)
        return

    get_page(plc, page)


def modbus_command(args: list[str]) -> None:
    plcs = load_plcs()

    if not args:
        for index, plc in enumerate(plcs):
            status = "ONLINE" if check_modbus(plc) else "OFFLINE"

            print(
                f"{index:<3} "
                f"{plc.get('name', 'unknown'):<20} "
                f"{status}"
            )

        return

    index, plc = get_plc(args[0])

    if len(args) == 1:
        status = "ONLINE" if check_modbus(plc) else "OFFLINE"

        print(
            f"{index:<3} "
            f"{plc.get('name', 'unknown'):<20} "
            f"{status}"
        )

        return

    selector = args[1]

    if selector not in KIND_ALIASES:
        valid = ", ".join(sorted(KIND_ALIASES))

        raise SystemExit(
            f"Unknown Modbus selector: {selector}. "
            f"Valid selectors: {valid}"
        )

    selected_kind = KIND_ALIASES[selector]

    tags = plc.get("tags", {})

    if not tags:
        raise SystemExit(
            f"No tags configured for PLC {index}: "
            f"{plc.get('name', 'unknown')}"
        )

    client = modbus_client(plc)

    try:
        if not client.connect():
            raise SystemExit(
                f"Could not connect to PLC {index}: "
                f"{plc['ip']}:{plc.get('modbus_port', 502)}"
            )

        for name, tag in tags.items():
            if selected_kind is not None:
                if tag.get("kind") != selected_kind:
                    continue

            result = read_tag(client, plc, tag)

            print_result(name, tag, result)

    finally:
        client.close()


def usage() -> None:
    print(
        """Usage:
  plcctl list

  plcctl web <id> login
  plcctl web <id> dashboard
  plcctl web <id> programs
  plcctl web <id> slaves
  plcctl web <id> monitoring
  plcctl web <id> hardware
  plcctl web <id> users
  plcctl web <id> settings
  plcctl web <id> pseudo-upload <level>
  plcctl web <id> start-if-stopped

  plcctl modbus
  plcctl modbus <id>
  plcctl modbus <id> all
  plcctl modbus <id> hr
  plcctl modbus <id> ir
  plcctl modbus <id> coil
  plcctl modbus <id> discrete

Pseudo upload levels:
  1, 2, 3, 4, 5
"""
    )


def main() -> None:
    if len(sys.argv) < 2:
        usage()
        raise SystemExit(1)

    command = sys.argv[1]

    if command == "list":
        list_plcs()
        return

    if command == "web":
        web_command(sys.argv[2:])
        return

    if command == "modbus":
        modbus_command(sys.argv[2:])
        return

    usage()

    raise SystemExit(1)


if __name__ == "__main__":
    main()