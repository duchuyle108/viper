import csv
import json
from argparse import ArgumentParser
from collections import defaultdict
from collections.abc import Iterable
from datetime import datetime, UTC
from pathlib import Path
from typing import Any


DEFAULT_HOSTS = (
    "hmi-0",
    "hmi-1",
    "ews-0",
)

DEFAULT_PROCESS_PLC_MAP = {
    "process-0": "plc-0",
    "process-1": "plc-1",
}

SCHEMA_VERSION = "2.0.0"
ACTION_MAPPING_VERSION = "v1"


ACTION_ALIASES = {
    "manipulate": "tamper_process",
}


def _normalise_process(process_raw: str | None) -> str | None:
    if process_raw is None or process_raw == "":
        return None

    if process_raw.startswith("process-"):
        return process_raw

    if process_raw.isdigit():
        return f"process-{process_raw}"

    return process_raw


def parse_action(raw_action: str) -> dict[str, str | None]:
    parts = raw_action.split(":")

    raw_action_type = parts[0] if len(parts) > 0 and parts[0] else "idle"
    action_type = ACTION_ALIASES.get(
        raw_action_type,
        raw_action_type,
    )
    target_host = parts[1] if len(parts) > 1 and parts[1] else None
    target_process = _normalise_process(
        parts[2] if len(parts) > 2 and parts[2] else None
    )

    if action_type == "scan_network":
        target_host = "all"
        target_process = None

    elif action_type in {
        "idle",
        "scan_host",
        "exploit_host",
        "inspect_host",
    }:
        target_process = None

    return {
        "action_type": action_type,
        "target_host": target_host,
        "target_process": target_process,
    }


def make_key(action: dict) -> str:
    return "|".join(
        [
            action["action_type"],
            action["target_host"] or "",
            action["target_process"] or "",
        ]
    )


def parse_int(
    row: dict[str, Any],
    columns: Iterable[str],
) -> int:
    value = None

    for column in columns:
        value = row.get(column)
        if value not in (None, ""):
            break

    if value in (None, ""):
        return 0

    return int(float(value))


def make_empty_distribution() -> dict[str, Any]:
    return {
        "action": None,
        "sample_count": 0,
        "global_traffic": defaultdict(int),
        "host_traffic": defaultdict(lambda: defaultdict(int)),
        "process_traffic": defaultdict(lambda: defaultdict(int)),
    }


def append_observation(
    distribution: dict[str, Any],
    row: dict[str, Any],
    hosts: tuple[str, ...],
    process_plc_map: dict[str, str],
    metric: str,
) -> None:
    distribution["sample_count"] += 1

    global_value = parse_int(
        row,
        (
            f"main_enterprise_supervisory_{metric}",
        ),
    )
    distribution["global_traffic"][global_value] += 1

    for host in hosts:
        host_value = parse_int(
            row,
            (
                f"main_supervisory_hosts_enterprise_{host}_{metric}",
                f"main_supervisory_components_enterprise_{host}_{metric}",
            ),
        )
        distribution["host_traffic"][host][host_value] += 1

    for process, plc in process_plc_map.items():
        process_value = parse_int(
            row,
            (
                f"main_plcs_supervisory_{plc}_{metric}",
            ),
        )
        distribution["process_traffic"][process][process_value] += 1


def to_support_distribution(counter: dict[int, int]) -> dict[str, list[int] | list[float]]:
    if not counter:
        return {"support": [0], "probs": [1.0]}

    support = sorted(counter.keys())
    total = sum(counter[value] for value in support)

    return {
        "support": support,
        "probs": [counter[value] / total for value in support],
    }


def compile_distribution(
    distribution: dict[str, Any],
    hosts: tuple[str, ...],
    processes: tuple[str, ...],
) -> dict[str, Any]:
    host_traffic = {
        host: to_support_distribution(distribution["host_traffic"][host])
        for host in hosts
    }

    process_traffic = {
        process: to_support_distribution(distribution["process_traffic"][process])
        for process in processes
    }

    return {
        "action": distribution["action"],
        "sample_count": distribution["sample_count"],
        "global_traffic": to_support_distribution(distribution["global_traffic"]),
        "host_traffic": host_traffic,
        "process_traffic": process_traffic,
    }


def process_csv_file(
    csv_path: Path,
    distributions: dict[str, dict[str, Any]],
    hosts: tuple[str, ...],
    process_plc_map: dict[str, str],
    metric: str,
    only_completed: bool,
) -> int:
    row_count = 0

    with csv_path.open("r", newline="") as file:
        reader = csv.DictReader(
            file,
            restkey="_extra_columns",
        )

        for row in reader:
            if only_completed and row.get("attacker_status") != "completed":
                continue

            row_count += 1

            action = parse_action(row.get("action", "idle::"))
            key = make_key(action)

            distributions[key]["action"] = action

            append_observation(
                distribution=distributions[key],
                row=row,
                hosts=hosts,
                process_plc_map=process_plc_map,
                metric=metric,
            )

    return row_count


def build_distribution_json(
    input_dir: Path,
    output_json: Path,
    hosts: tuple[str, ...],
    process_plc_map: dict[str, str],
    metric: str,
    only_completed: bool,
) -> None:
    processes = tuple(process_plc_map.keys())

    distributions = defaultdict(
        make_empty_distribution
    )

    csv_files = sorted(
        input_dir.glob("*.csv")
    )

    total_row_count = 0

    for csv_file in csv_files:
        print(f"Processing: {csv_file}")

        total_row_count += process_csv_file(
            csv_path=csv_file,
            distributions=distributions,
            hosts=hosts,
            process_plc_map=process_plc_map,
            metric=metric,
            only_completed=only_completed,
        )

    compiled_distributions = {
        key: compile_distribution(
            distribution=distribution,
            hosts=hosts,
            processes=processes,
        )
        for key, distribution in distributions.items()
    }

    output = {
        "metadata": {
            "schema_version": SCHEMA_VERSION,
            "action_mapping_version": ACTION_MAPPING_VERSION,
            "source_directory": str(input_dir),
            "csv_file_count": len(csv_files),
            "row_count": total_row_count,
            "metric": metric,
            "hosts": list(hosts),
            "process_plc_map": process_plc_map,
            "format": "factored_support_probabilities",
            "generated_at_utc": datetime.now(UTC).isoformat(),
            "smoothing": {
                "type": "none",
                "alpha": 0.0,
            },
            "only_completed_status": only_completed,
        },
        "distributions": compiled_distributions,
    }

    output_json.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_json.open("w") as file:
        json.dump(
            output,
            file,
            indent=2,
        )

    print(f"\nSaved to: {output_json}")


def main() -> None:
    parser = ArgumentParser(
        description=(
            "Compile watcher emulation CSVs into factored observation "
            "distributions with support values and probabilities."
        )
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("/Users/dhle/work/git_repos/viper/data/s1/emulation"),
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path(
            "/Users/dhle/work/git_repos/viper/data/s1/observation/observation_distributions.json"
        ),
    )
    parser.add_argument(
        "--metric",
        choices=("packets", "bytes"),
        default="packets",
    )
    parser.add_argument(
        "--include-incomplete",
        action="store_true",
        help="Include rows where attacker_status is not completed.",
    )
    args = parser.parse_args()

    build_distribution_json(
        input_dir=args.input_dir,
        output_json=args.output_json,
        hosts=DEFAULT_HOSTS,
        process_plc_map=DEFAULT_PROCESS_PLC_MAP,
        metric=args.metric,
        only_completed=not args.include_incomplete,
    )


if __name__ == "__main__":
    main()
