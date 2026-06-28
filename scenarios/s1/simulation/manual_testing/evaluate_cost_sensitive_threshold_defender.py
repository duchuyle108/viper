import csv
import math
from pathlib import Path

from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from scenarios.s1.simulation.config.observation_model_loader import (
    load_factored_independent_kde_observation_model,
    load_factored_independent_observation_model,
)
from scenarios.s1.simulation.config.training_config import (
    ATTACKER_NAMES,
    OBSERVATION_JSON,
    TRAINING_RANDOM_SEED,
    set_global_seed,
)
from viper_core.simulation.factored_ot_intrusion_response.defenders import (
    CostSensitiveThresholdDefenderPolicy,
)
from viper_core.simulation.factored_ot_intrusion_response.pomdp.env import FactoredOTPOMDPEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.gym_mappers import (
    FactoredOTActionMapper,
)
from viper_core.simulation.factored_ot_intrusion_response.pomdp.particle_filter_gym_env import (
    ParticleFilterBeliefOTGymEnv,
)


NUM_EPISODES_PER_ATTACKER = 100
KDE_BANDWIDTH = 1
PF_NUM_PARTICLES = 500
PF_RESAMPLE_THRESHOLD_RATIO = 0.5

OUTPUT_DIR = Path("/Users/dhle/work/git_repos/viper/data/s1/evaluation")
SUMMARY_CSV = OUTPUT_DIR / "cost_sensitive_threshold_defender_eval.csv"


def make_env(attacker_name: str, seed_offset: int) -> ParticleFilterBeliefOTGymEnv:
    config = make_factored_ot_pomdp_config()
    env_observation_model = load_factored_independent_observation_model(
        path=OBSERVATION_JSON,
        hosts=config.hosts,
        processes=config.processes,
    )
    filter_observation_model = load_factored_independent_kde_observation_model(
        path=OBSERVATION_JSON,
        hosts=config.hosts,
        processes=config.processes,
        bandwidth=KDE_BANDWIDTH,
    )
    base_env = FactoredOTPOMDPEnv(
        config=config,
        observation_model=env_observation_model,
        attacker_strategy=attacker_name,
        strategy_names=(attacker_name,),
        random_seed=TRAINING_RANDOM_SEED + seed_offset,
    )
    return ParticleFilterBeliefOTGymEnv(
        env=base_env,
        filter_observation_model=filter_observation_model,
        num_particles=PF_NUM_PARTICLES,
        resample_threshold_ratio=PF_RESAMPLE_THRESHOLD_RATIO,
        random_seed=TRAINING_RANDOM_SEED + seed_offset,
    )


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else float("nan")


def _std_sample(values: list[float]) -> float:
    if len(values) <= 1:
        return 0.0
    mean = _mean(values)
    variance = sum((x - mean) ** 2 for x in values) / (len(values) - 1)
    return math.sqrt(variance)


def _ci95(values: list[float]) -> tuple[float, float]:
    if not values:
        return float("nan"), float("nan")
    mean = _mean(values)
    std = _std_sample(values)
    half_width = 1.96 * std / math.sqrt(len(values))
    return mean - half_width, mean + half_width


def evaluate_attacker(attacker_name: str, seed_offset: int) -> list[float]:
    env = make_env(attacker_name=attacker_name, seed_offset=seed_offset)
    base_env: FactoredOTPOMDPEnv = env.env
    action_mapper = FactoredOTActionMapper(base_env.config)
    defender = CostSensitiveThresholdDefenderPolicy(
        config=base_env.config,
        strategy_names=tuple(base_env.strategy_names),
    )

    episode_returns: list[float] = []

    for episode_idx in range(NUM_EPISODES_PER_ATTACKER):
        belief_obs, info = env.reset()
        terminated = False
        truncated = False

        while not (terminated or truncated):
            defender_action = defender.action_from_belief(belief_obs)
            gym_action = action_mapper.to_gym(defender_action)
            belief_obs, reward, terminated, truncated, info = env.step(gym_action)

        episode_returns.append(float(info["cumulative_reward"]))
        print(
            f"[{attacker_name}] episode {episode_idx + 1}/{NUM_EPISODES_PER_ATTACKER} "
            f"return={info['cumulative_reward']:.2f}"
        )

    env.close()
    return episode_returns


def main() -> None:
    set_global_seed(TRAINING_RANDOM_SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, float | int | str]] = []
    all_returns: list[float] = []

    for attacker_idx, attacker_name in enumerate(ATTACKER_NAMES):
        returns = evaluate_attacker(attacker_name=attacker_name, seed_offset=attacker_idx * 1000)
        all_returns.extend(returns)

        mean_val = _mean(returns)
        std_val = _std_sample(returns)
        ci_low, ci_high = _ci95(returns)

        rows.append(
            {
                "scope": attacker_name,
                "episodes": len(returns),
                "mean_reward": round(mean_val, 4),
                "std_reward": round(std_val, 4),
                "ci95_low": round(ci_low, 4),
                "ci95_high": round(ci_high, 4),
            }
        )

    overall_mean = _mean(all_returns)
    overall_std = _std_sample(all_returns)
    overall_low, overall_high = _ci95(all_returns)
    rows.append(
        {
            "scope": "overall",
            "episodes": len(all_returns),
            "mean_reward": round(overall_mean, 4),
            "std_reward": round(overall_std, 4),
            "ci95_low": round(overall_low, 4),
            "ci95_high": round(overall_high, 4),
        }
    )

    with SUMMARY_CSV.open("w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "scope",
                "episodes",
                "mean_reward",
                "std_reward",
                "ci95_low",
                "ci95_high",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\nEvaluation Summary:")
    for row in rows:
        print(
            f"{row['scope']}: episodes={row['episodes']}, "
            f"mean={row['mean_reward']}, std={row['std_reward']}, "
            f"95%CI=[{row['ci95_low']}, {row['ci95_high']}]"
        )
    print(f"\nSaved summary CSV: {SUMMARY_CSV}")


if __name__ == "__main__":
    main()
