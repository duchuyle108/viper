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

MODEL_PATH = JOINT_MODEL_DIR / f"belief_ppo_multi_attacker_seed_{TRAINING_RANDOM_SEED}_update_000500.zip"
SUMMARY_CSV = OUTPUT_DIR / "belief_ppo_eval_full_joint.csv"
USE_FULL_EVAL_OBSERVATION_MODEL = True
DETERMINISTIC_POLICY = False
PF_NUM_PARTICLES = 300
PF_RESAMPLE_THRESHOLD_RATIO = 0.5
PF_RESET_BROAD_BELIEF_AFTER_FAILURES = None
PF_BROAD_RESET_PRIOR_FRACTION = 0.2
PF_NEAREST_NEIGHBOR_MAX_DISTANCE = 0.3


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


def evaluate_attacker(attacker_name: str, seed_offset: int, policy: PPOPolicy) -> list[float]:
    env = make_env(attacker_name=attacker_name, seed_offset=seed_offset)
    returns: list[float] = []

    for episode_idx in range(NUM_EPISODES_PER_ATTACKER):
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

        returns.append(episode_return)
        print(
            f"[{attacker_name}] episode {episode_idx + 1}/{NUM_EPISODES_PER_ATTACKER} "
            f"return={episode_return:.2f}, "
            f"last_update_mode={info.get('belief_update_mode')}, "
            f"zero_likelihood_failures={info.get('belief_zero_likelihood_failures')}"
        )

    env.close()
    return returns


def main() -> None:
    set_global_seed(EVAL_RANDOM_SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(
        "Belief PPO eval settings: "
        f"use_full_eval_observation_model={USE_FULL_EVAL_OBSERVATION_MODEL}, "
        f"deterministic_policy={DETERMINISTIC_POLICY}, "
        f"num_particles={PF_NUM_PARTICLES}, "
        f"resample_threshold_ratio={PF_RESAMPLE_THRESHOLD_RATIO}, "
        f"reset_broad_belief_after_failures={PF_RESET_BROAD_BELIEF_AFTER_FAILURES}, "
        f"nearest_neighbor_max_distance={PF_NEAREST_NEIGHBOR_MAX_DISTANCE}"
    )
    policy = PPOPolicy.load(MODEL_PATH)

    returns_by_scope = {
        attacker_name: evaluate_attacker(
            attacker_name=attacker_name,
            seed_offset=index * 1000,
            policy=policy,
        )
        for index, attacker_name in enumerate(ATTACKER_NAMES)
    }
    write_summary(summary_csv=SUMMARY_CSV, returns_by_scope=returns_by_scope)


if __name__ == "__main__":
    main()
