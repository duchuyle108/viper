import csv
import json
from argparse import ArgumentParser
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from scenarios.s1.simulation.config.build_observation_distribution import (
    ACTION_MAPPING_VERSION,
    DEFAULT_HOSTS,
    DEFAULT_PROCESS_PLC_MAP,
    SCHEMA_VERSION,
    make_key,
    parse_action,
    parse_int,
)


def _extract_observation_vector(
    row: dict[str, Any],
    hosts: tuple[str, ...],
    process_plc_map: dict[str, str],
    metric: str,
) -> tuple[int, ...]:
    values = [
        parse_int(row, (f"main_enterprise_supervisory_{metric}",)),
    ]

    for host in hosts:
        values.append(
            parse_int(
                row,
                (
                    f"main_supervisory_hosts_enterprise_{host}_{metric}",
                    f"main_supervisory_components_enterprise_{host}_{metric}",
                ),
            )
        )

    for process, plc in process_plc_map.items():
        values.append(
            parse_int(
                row,
                (f"main_plcs_supervisory_{plc}_{metric}",),
            )
        )

    return tuple(values)


def _make_feature_order(
    hosts: tuple[str, ...],
    processes: tuple[str, ...],
) -> list[str]:
    feature_order = ["global_traffic"]
    feature_order.extend(f"host:{host}" for host in hosts)
    feature_order.extend(f"process:{process}" for process in processes)
    return feature_order


def build_joint_distribution_json(
    input_dir: Path,
    output_json: Path,
    hosts: tuple[str, ...],
    process_plc_map: dict[str, str],
    metric: str,
    only_completed: bool,
) -> None:
    processes = tuple(process_plc_map.keys())
    feature_order = _make_feature_order(hosts=hosts, processes=processes)

    distributions: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "action": None,
            "sample_count": 0,
            "joint_counts": defaultdict(int),
        }
    )

    csv_files = sorted(input_dir.glob("*.csv"))
    total_row_count = 0

    for csv_path in csv_files:
        print(f"Processing: {csv_path}")
        with csv_path.open("r", newline="") as file:
            reader = csv.DictReader(file, restkey="_extra_columns")
            for row in reader:
                if only_completed and row.get("attacker_status") != "completed":
                    continue

                total_row_count += 1
                action = parse_action(row.get("action", "idle::"))
                key = make_key(action)
                vector = _extract_observation_vector(
                    row=row,
                    hosts=hosts,
                    process_plc_map=process_plc_map,
                    metric=metric,
                )

                entry = distributions[key]
                entry["action"] = action
                entry["sample_count"] += 1
                entry["joint_counts"][vector] += 1

    compiled_distributions: dict[str, dict[str, Any]] = {}
    for key, entry in distributions.items():
        sorted_support = sorted(entry["joint_counts"].keys())
        total = max(entry["sample_count"], 1)
        compiled_distributions[key] = {
            "action": entry["action"],
            "sample_count": entry["sample_count"],
            "support": [list(vector) for vector in sorted_support],
            "probs": [entry["joint_counts"][vector] / total for vector in sorted_support],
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
            "feature_order": feature_order,
            "format": "joint_support_probabilities",
            "generated_at_utc": datetime.now(UTC).isoformat(),
            "smoothing": {
                "type": "none",
                "alpha": 0.0,
            },
            "only_completed_status": only_completed,
        },
        "distributions": compiled_distributions,
    }

    output_json.parent.mkdir(parents=True, exist_ok=True)
    with output_json.open("w") as file:
        json.dump(output, file, indent=2)

    print(f"\nSaved to: {output_json}")


def main() -> None:
    parser = ArgumentParser(
        description=(
            "Compile watcher emulation CSVs into joint observation "
            "distributions with support vectors and probabilities."
        )
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("/Users/dhle/work/git_repos/viper/data/s1/emulation_2"),
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("/Users/dhle/work/git_repos/viper/data/s1/observation/joint_observation_distributions_full.json"),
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

    build_joint_distribution_json(
        input_dir=args.input_dir,
        output_json=args.output_json,
        hosts=DEFAULT_HOSTS,
        process_plc_map=DEFAULT_PROCESS_PLC_MAP,
        metric=args.metric,
        only_completed=not args.include_incomplete,
    )


if __name__ == "__main__":
    main()
