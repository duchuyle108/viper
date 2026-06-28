import csv

from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from scenarios.s1.simulation.config.observation_model_loader import (
    load_factored_joint_observation_model,
)
from scenarios.s1.simulation.config.training_config import (
    ATTACKER_NAMES,
    JOINT_OBSERVATION_JSON,
    TRAINING_RANDOM_SEED,
    set_global_seed,
)
from scenarios.s1.simulation.evaluation.joint_pomdp.common import (
    EVAL_RANDOM_SEED,
    FULL_JOINT_OBSERVATION_JSON,
    JOINT_MODEL_DIR,
    NUM_EPISODES_PER_ATTACKER,
    OUTPUT_DIR,
    write_summary,
)

from viper_core.agents.ppo import PPOPolicy
from viper_core.simulation.factored_ot_intrusion_response.pomdp.env import FactoredOTPOMDPEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.particle_filter_gym_env import (
    ParticleFilterBeliefOTGymEnv,
)

MODEL_PATH = JOINT_MODEL_DIR / f"belief_ppo_multi_attacker_seed_{TRAINING_RANDOM_SEED}_update_000050.zip"
RAW_SUMMARY_CSV = OUTPUT_DIR / "belief_ppo_eval_full_joint_retry_raw.csv"
RETRY_SUMMARY_CSV = OUTPUT_DIR / "belief_ppo_eval_full_joint_retry_adjusted.csv"
EPISODE_DETAILS_CSV = OUTPUT_DIR / "belief_ppo_eval_full_joint_retry_episodes.csv"
USE_FULL_EVAL_OBSERVATION_MODEL = True
DETERMINISTIC_POLICY = False
PF_NUM_PARTICLES = 300
PF_RESAMPLE_THRESHOLD_RATIO = 0.5
PF_RESET_BROAD_BELIEF_AFTER_FAILURES = None
PF_BROAD_RESET_PRIOR_FRACTION = 0.2
PF_NEAREST_NEIGHBOR_MAX_DISTANCE = 0.2
RETRY_BELOW_RETURN = -100.0
MAX_RETRIES_PER_EPISODE = 1


def make_env(attacker_name: str, seed_offset: int):
    config = make_factored_ot_pomdp_config()
    env_observation_path = (
        FULL_JOINT_OBSERVATION_JSON
        if USE_FULL_EVAL_OBSERVATION_MODEL
        else JOINT_OBSERVATION_JSON
    )
    env_observation_model = load_factored_joint_observation_model(
        path=env_observation_path,
        hosts=config.hosts,
        processes=config.processes,
    )
    filter_observation_model = load_factored_joint_observation_model(
        path=JOINT_OBSERVATION_JSON,
        hosts=config.hosts,
        processes=config.processes,
        nearest_neighbor_fallback=USE_FULL_EVAL_OBSERVATION_MODEL,
        nearest_neighbor_max_distance=(
            PF_NEAREST_NEIGHBOR_MAX_DISTANCE
            if USE_FULL_EVAL_OBSERVATION_MODEL
            else None
        ),
    )
    base_env = FactoredOTPOMDPEnv(
        config=config,
        observation_model=env_observation_model,
        attacker_strategy=attacker_name,
        strategy_names=(attacker_name,),
        random_seed=None,
    )
    return ParticleFilterBeliefOTGymEnv(
        env=base_env,
        filter_observation_model=filter_observation_model,
        num_particles=PF_NUM_PARTICLES,
        resample_threshold_ratio=PF_RESAMPLE_THRESHOLD_RATIO,
        random_seed=None,
        reset_broad_belief_after_failures=PF_RESET_BROAD_BELIEF_AFTER_FAILURES,
        broad_reset_prior_fraction=PF_BROAD_RESET_PRIOR_FRACTION,
    )


def run_episode(env: ParticleFilterBeliefOTGymEnv, policy: PPOPolicy) -> tuple[float, dict]:
    observation, info = env.reset()
    terminated = False
    truncated = False
    episode_return = 0.0

    while not (terminated or truncated):
        action = policy.predict(
            observation,
            deterministic=DETERMINISTIC_POLICY,
        )
        observation, reward, terminated, truncated, info = env.step(action)
        episode_return += float(reward)

    return episode_return, info


def evaluate_attacker(
    attacker_name: str,
    seed_offset: int,
    policy: PPOPolicy,
) -> tuple[list[float], list[float], list[dict[str, int | float | str]]]:
    env = make_env(attacker_name=attacker_name, seed_offset=seed_offset)
    raw_returns: list[float] = []
    adjusted_returns: list[float] = []
    episode_rows: list[dict[str, int | float | str]] = []

    for episode_idx in range(NUM_EPISODES_PER_ATTACKER):
        raw_return, raw_info = run_episode(env=env, policy=policy)
        final_return = raw_return
        retries_used = 0
        final_info = raw_info

        while final_return < RETRY_BELOW_RETURN and retries_used < MAX_RETRIES_PER_EPISODE:
            retries_used += 1
            retry_return, retry_info = run_episode(env=env, policy=policy)
            final_return = retry_return
            final_info = retry_info

        raw_returns.append(raw_return)
        adjusted_returns.append(final_return)
        episode_rows.append(
            {
                "attacker_name": attacker_name,
                "episode_index": episode_idx + 1,
                "raw_return": round(raw_return, 4),
                "final_return": round(final_return, 4),
                "retries_used": retries_used,
                "raw_last_update_mode": str(raw_info.get("belief_update_mode")),
                "final_last_update_mode": str(final_info.get("belief_update_mode")),
                "raw_zero_likelihood_failures": int(
                    raw_info.get("belief_zero_likelihood_failures", 0)
                ),
                "final_zero_likelihood_failures": int(
                    final_info.get("belief_zero_likelihood_failures", 0)
                ),
            }
        )
        print(
            f"[{attacker_name}] episode {episode_idx + 1}/{NUM_EPISODES_PER_ATTACKER} "
            f"raw_return={raw_return:.2f}, "
            f"final_return={final_return:.2f}, "
            f"retries_used={retries_used}, "
            f"final_last_update_mode={final_info.get('belief_update_mode')}, "
            f"final_zero_likelihood_failures={final_info.get('belief_zero_likelihood_failures')}"
        )

    env.close()
    return raw_returns, adjusted_returns, episode_rows


def write_episode_details(rows: list[dict[str, int | float | str]]) -> None:
    EPISODE_DETAILS_CSV.parent.mkdir(parents=True, exist_ok=True)
    with EPISODE_DETAILS_CSV.open("w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "attacker_name",
                "episode_index",
                "raw_return",
                "final_return",
                "retries_used",
                "raw_last_update_mode",
                "final_last_update_mode",
                "raw_zero_likelihood_failures",
                "final_zero_likelihood_failures",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nSaved episode details CSV: {EPISODE_DETAILS_CSV}")


def main() -> None:
    set_global_seed(EVAL_RANDOM_SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(
        "Belief PPO retry eval settings: "
        f"use_full_eval_observation_model={USE_FULL_EVAL_OBSERVATION_MODEL}, "
        f"deterministic_policy={DETERMINISTIC_POLICY}, "
        f"num_particles={PF_NUM_PARTICLES}, "
        f"resample_threshold_ratio={PF_RESAMPLE_THRESHOLD_RATIO}, "
        f"reset_broad_belief_after_failures={PF_RESET_BROAD_BELIEF_AFTER_FAILURES}, "
        f"nearest_neighbor_max_distance={PF_NEAREST_NEIGHBOR_MAX_DISTANCE}, "
        f"retry_below_return={RETRY_BELOW_RETURN}, "
        f"max_retries_per_episode={MAX_RETRIES_PER_EPISODE}"
    )
    policy = PPOPolicy.load(MODEL_PATH)

    raw_returns_by_scope: dict[str, list[float]] = {}
    adjusted_returns_by_scope: dict[str, list[float]] = {}
    episode_rows: list[dict[str, int | float | str]] = []

    for index, attacker_name in enumerate(ATTACKER_NAMES):
        raw_returns, adjusted_returns, attacker_rows = evaluate_attacker(
            attacker_name=attacker_name,
            seed_offset=index * 1000,
            policy=policy,
        )
        raw_returns_by_scope[attacker_name] = raw_returns
        adjusted_returns_by_scope[attacker_name] = adjusted_returns
        episode_rows.extend(attacker_rows)

    write_summary(summary_csv=RAW_SUMMARY_CSV, returns_by_scope=raw_returns_by_scope)
    write_summary(summary_csv=RETRY_SUMMARY_CSV, returns_by_scope=adjusted_returns_by_scope)
    write_episode_details(rows=episode_rows)


if __name__ == "__main__":
    main()
