import csv
import json
from pathlib import Path

from scenarios.s1.simulation.config.training_config import ATTACKER_NAMES, TRAINING_RANDOM_SEED


FULL_JOINT_OBSERVATION_JSON = Path(
    "/Users/dhle/work/git_repos/viper/data/s1/observation/joint_observation_distributions_full.json"
)
JOINT_MODEL_DIR = Path("/Users/dhle/work/git_repos/viper/data/s1/training/model/joint_pomdp")
OUTPUT_DIR = Path("/Users/dhle/work/git_repos/viper/data/s1/evaluation/joint_pomdp")
NUM_EPISODES_PER_ATTACKER = 20
EVAL_RANDOM_SEED = TRAINING_RANDOM_SEED


def write_summary(summary_csv: Path, returns_by_scope: dict[str, list[float]]) -> None:
    summary_csv.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, int | str]] = []
    all_returns: list[float] = []

    for attacker_name in ATTACKER_NAMES:
        returns = returns_by_scope[attacker_name]
        all_returns.extend(returns)
        rows.append(
            {
                "scope": attacker_name,
                "episodes": len(returns),
                "episode_rewards": json.dumps([round(value, 4) for value in returns]),
            }
        )

    rows.append(
        {
            "scope": "overall",
            "episodes": len(all_returns),
            "episode_rewards": json.dumps([round(value, 4) for value in all_returns]),
        }
    )

    with summary_csv.open("w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "scope",
                "episodes",
                "episode_rewards",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\nEvaluation Rewards:")
    for row in rows:
        rewards = json.loads(str(row["episode_rewards"]))
        print(
            f"{row['scope']}: episodes={row['episodes']}, "
            f"episode_rewards={rewards}"
        )
    print(f"\nSaved summary CSV: {summary_csv}")
