from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from scenarios.s1.simulation.config.observation_model_loader import (
    load_factored_joint_observation_model,
)
from scenarios.s1.simulation.config.training_config import (
    ATTACKER_NAMES,
    STACKED_PPO_N_OBS,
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
from stable_baselines3.common.monitor import Monitor

from viper_core.agents.ppo import PPOPolicy
from viper_core.simulation.common.pomdp_gym import ObservationStackingEnv, POMDPGymEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.env import FactoredOTPOMDPEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.gym_mappers import (
    FactoredOTActionMapper,
    FactoredOTObservationMapper,
)

MAX_TRAFFIC_VALUE = 10_000.0
MODEL_PATH = (
    JOINT_MODEL_DIR
    / f"observation_stacked_ppo_n{STACKED_PPO_N_OBS}_seed_{TRAINING_RANDOM_SEED}.zip"
)
SUMMARY_CSV = OUTPUT_DIR / f"observation_stacked_ppo_n{STACKED_PPO_N_OBS}_eval_full_joint.csv"


def make_env(attacker_name: str, seed_offset: int):
    config = make_factored_ot_pomdp_config()
    observation_model = load_factored_joint_observation_model(
        path=FULL_JOINT_OBSERVATION_JSON,
        hosts=config.hosts,
        processes=config.processes,
    )
    base_env = FactoredOTPOMDPEnv(
        config=config,
        observation_model=observation_model,
        attacker_strategy=attacker_name,
        strategy_names=(attacker_name,),
        random_seed=EVAL_RANDOM_SEED + seed_offset,
    )
    gym_env = POMDPGymEnv(
        env=base_env,
        action_mapper=FactoredOTActionMapper(config),
        observation_mapper=FactoredOTObservationMapper(
            config=config,
            max_traffic_value=MAX_TRAFFIC_VALUE,
        ),
    )
    stacked_env = ObservationStackingEnv(
        env=gym_env,
        n_obs=STACKED_PPO_N_OBS,
    )
    return Monitor(stacked_env)


def evaluate_attacker(attacker_name: str, seed_offset: int, policy: PPOPolicy) -> list[float]:
    env = make_env(attacker_name=attacker_name, seed_offset=seed_offset)
    returns: list[float] = []

    for episode_idx in range(NUM_EPISODES_PER_ATTACKER):
        observation, info = env.reset()
        terminated = False
        truncated = False
        episode_return = 0.0

        while not (terminated or truncated):
            action = policy.predict(observation, deterministic=True)
            observation, reward, terminated, truncated, info = env.step(action)
            episode_return += float(reward)

        returns.append(episode_return)
        print(
            f"[{attacker_name}] episode {episode_idx + 1}/{NUM_EPISODES_PER_ATTACKER} "
            f"return={episode_return:.2f}"
        )

    env.close()
    return returns


def main() -> None:
    set_global_seed(EVAL_RANDOM_SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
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
