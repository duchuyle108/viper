from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from scenarios.s1.simulation.config.observation_model_loader import (
    load_factored_joint_observation_model,
)
from scenarios.s1.simulation.config.training_config import (
    ATTACKER_NAMES,
    JOINT_OBSERVATION_JSON,
    PPO_GAMMA,
    TRAINING_RANDOM_SEED,
    set_global_seed,
)

from viper_core.agents.monte_carlo_value_iteration import (
    MonteCarloValueIterationAgent,
    MonteCarloValueIterationConfig,
)
from viper_core.simulation.factored_ot_intrusion_response.pomdp.env import FactoredOTPOMDPEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.particle_filter_gym_env import (
    ParticleFilterBeliefOTGymEnv,
)

from scenarios.s1.simulation.training.joint_pomdp.train_belief_ppo_multi_attacker import (
    JOINT_LOG_DIR,
    JOINT_MODEL_DIR,
    PF_NUM_PARTICLES,
    PF_RANDOM_SEED,
    PF_RESAMPLE_THRESHOLD_RATIO,
)

MCVI_NUM_EPISODES = 30_000
MCVI_EPSILON_START = 0.25
MCVI_EPSILON_END = 0.02
MCVI_OBSERVATION_BIN_WIDTH = 0.05


def make_env_with_attacker(attacker_name: str):
    config = make_factored_ot_pomdp_config()
    if attacker_name not in {"opportunistic", "explorative", "stealthy_adaptive"}:
        raise ValueError(f"Unknown attacker_name: {attacker_name}")

    env_observation_model = load_factored_joint_observation_model(
        path=JOINT_OBSERVATION_JSON,
        hosts=config.hosts,
        processes=config.processes,
    )
    filter_observation_model = load_factored_joint_observation_model(
        path=JOINT_OBSERVATION_JSON,
        hosts=config.hosts,
        processes=config.processes,
    )

    base_env = FactoredOTPOMDPEnv(
        config=config,
        observation_model=env_observation_model,
        attacker_strategy=attacker_name,
        strategy_names=(attacker_name,),
    )

    return ParticleFilterBeliefOTGymEnv(
        env=base_env,
        filter_observation_model=filter_observation_model,
        num_particles=PF_NUM_PARTICLES,
        resample_threshold_ratio=PF_RESAMPLE_THRESHOLD_RATIO,
        random_seed=PF_RANDOM_SEED,
    )


def main() -> None:
    set_global_seed(TRAINING_RANDOM_SEED)
    JOINT_LOG_DIR.mkdir(parents=True, exist_ok=True)
    JOINT_MODEL_DIR.mkdir(parents=True, exist_ok=True)

    train_envs = {
        attacker_name: make_env_with_attacker(attacker_name=attacker_name)
        for attacker_name in ATTACKER_NAMES
    }

    config = MonteCarloValueIterationConfig(
        num_episodes=MCVI_NUM_EPISODES,
        gamma=PPO_GAMMA,
        epsilon_start=MCVI_EPSILON_START,
        epsilon_end=MCVI_EPSILON_END,
        observation_bin_width=MCVI_OBSERVATION_BIN_WIDTH,
        default_action=0,
        seed=TRAINING_RANDOM_SEED,
        model_checkpoint_dir=JOINT_MODEL_DIR,
    )

    print("MonteCarloValueIterationConfig:")
    for key, value in config.__dict__.items():
        print(f"  {key}: {value}")

    agent = MonteCarloValueIterationAgent(config=config)
    policy = agent.train(train_envs=train_envs)

    final_model_path = JOINT_MODEL_DIR / "mc_value_iteration_policy.json"
    policy.save(final_model_path)
    print(f"Saved policy: {final_model_path}")

    for env in train_envs.values():
        env.close()


if __name__ == "__main__":
    main()
