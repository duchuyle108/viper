from pathlib import Path

from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from scenarios.s1.simulation.config.observation_model_loader import (
    load_factored_joint_observation_model,
    load_factored_independent_kde_observation_model,
    load_factored_independent_observation_model,
)
from scenarios.s1.simulation.config.training_config import (
    ATTACKER_NAMES,
    CONFIDENCE_INTERVAL_PERCENTAGE,
    FSYNC_METRICS,
    LOG_DIR,
    METRICS_JSONL_NAME,
    MODEL_DIR,
    JOINT_OBSERVATION_JSON,
    OBSERVATION_JSON,
    PPO_BATCH_SIZE,
    PPO_CLIP_RANGE,
    PPO_ENT_COEF,
    PPO_GAE_LAMBDA,
    PPO_GAMMA,
    PPO_LEARNING_RATE,
    PPO_MAX_GRAD_NORM,
    PPO_N_EPOCHS,
    PPO_N_STEPS,
    PPO_POLICY_HIDDEN_SIZE,
    PPO_TENSORBOARD_LOG,
    PPO_VERBOSE,
    PPO_VF_COEF,
    PRINT_METRICS_TO_CLI,
    SAVE_BEST_UPDATE,
    SAVE_PERIODIC_EVERY_ROLLOUTS,
    TRAINING_RANDOM_SEED,
    TOTAL_TIMESTEPS,
    set_global_seed,
)

from viper_core.agents.ppo import PPOAgent, PPOConfig
from viper_core.simulation.factored_ot_intrusion_response.pomdp.env import FactoredOTPOMDPEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.particle_filter_gym_env import (
    ParticleFilterBeliefOTGymEnv,
)

# ============================================================================
# Editable experiment settings
# ============================================================================

# Belief filter config
PF_NUM_PARTICLES = 300
PF_RESAMPLE_THRESHOLD_RATIO = 0.5
PF_RANDOM_SEED = TRAINING_RANDOM_SEED
KDE_BANDWIDTH = 3
ENV_OBSERVATION_MODEL_KIND = "joint_empirical"
FILTER_OBSERVATION_MODEL_KIND = "factored_kde"

# Metrics / monitor / checkpoint
METRICS_CSV_NAME = f"bf_ppo_training_log_seed{TRAINING_RANDOM_SEED}.csv"


def make_env_with_attacker(attacker_name: str):
    config = make_factored_ot_pomdp_config()
    if attacker_name not in {"opportunistic", "explorative", "stealthy_adaptive"}:
        raise ValueError(f"Unknown attacker_name: {attacker_name}")

    if ENV_OBSERVATION_MODEL_KIND == "joint_empirical":
        env_observation_model = load_factored_joint_observation_model(
            path=JOINT_OBSERVATION_JSON,
            hosts=config.hosts,
            processes=config.processes,
        )
    elif ENV_OBSERVATION_MODEL_KIND == "factored_empirical":
        env_observation_model = load_factored_independent_observation_model(
            path=OBSERVATION_JSON,
            hosts=config.hosts,
            processes=config.processes,
        )
    else:
        raise ValueError(
            "ENV_OBSERVATION_MODEL_KIND must be one of: "
            "'joint_empirical', 'factored_empirical'."
        )

    if FILTER_OBSERVATION_MODEL_KIND == "joint_empirical":
        filter_observation_model = load_factored_joint_observation_model(
            path=JOINT_OBSERVATION_JSON,
            hosts=config.hosts,
            processes=config.processes,
        )
    elif FILTER_OBSERVATION_MODEL_KIND == "factored_empirical":
        filter_observation_model = load_factored_independent_observation_model(
            path=OBSERVATION_JSON,
            hosts=config.hosts,
            processes=config.processes,
        )
    elif FILTER_OBSERVATION_MODEL_KIND == "factored_kde":
        filter_observation_model = load_factored_independent_kde_observation_model(
            path=OBSERVATION_JSON,
            hosts=config.hosts,
            processes=config.processes,
            bandwidth=KDE_BANDWIDTH,
        )
    else:
        raise ValueError(
            "FILTER_OBSERVATION_MODEL_KIND must be one of: "
            "'joint_empirical', 'factored_empirical', 'factored_kde'."
        )

    base_env = FactoredOTPOMDPEnv(
        config=config,
        observation_model=env_observation_model,
        attacker_strategy=attacker_name,
        strategy_names=(attacker_name,),
    )

    # Belief observation env for PPO: obs = aggregated belief vector.
    env = ParticleFilterBeliefOTGymEnv(
        env=base_env,
        filter_observation_model=filter_observation_model,
        num_particles=PF_NUM_PARTICLES,
        resample_threshold_ratio=PF_RESAMPLE_THRESHOLD_RATIO,
        random_seed=PF_RANDOM_SEED,
    )
    return env


def main() -> None:
    set_global_seed(TRAINING_RANDOM_SEED)

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    train_envs = {
        name: make_env_with_attacker(attacker_name=name)
        for name in ATTACKER_NAMES
    }

    metrics_csv_path = LOG_DIR / METRICS_CSV_NAME
    metrics_jsonl_path = (
        LOG_DIR / METRICS_JSONL_NAME
        if METRICS_JSONL_NAME.strip()
        else None
    )
    model_name = f"belief_ppo_multi_attacker_seed_{TRAINING_RANDOM_SEED}"

    ppo_config = PPOConfig(
        total_timesteps=TOTAL_TIMESTEPS,
        learning_rate=PPO_LEARNING_RATE,
        n_steps=PPO_N_STEPS,
        batch_size=PPO_BATCH_SIZE,
        n_epochs=PPO_N_EPOCHS,
        gamma=PPO_GAMMA,
        gae_lambda=PPO_GAE_LAMBDA,
        clip_range=PPO_CLIP_RANGE,
        ent_coef=PPO_ENT_COEF,
        vf_coef=PPO_VF_COEF,
        max_grad_norm=PPO_MAX_GRAD_NORM,
        seed=TRAINING_RANDOM_SEED,
        verbose=PPO_VERBOSE,
        tensorboard_log=PPO_TENSORBOARD_LOG,
        mlp_hidden_layers=[PPO_POLICY_HIDDEN_SIZE, PPO_POLICY_HIDDEN_SIZE],
        confidence_interval_percentage=CONFIDENCE_INTERVAL_PERCENTAGE,
        model_checkpoint_dir=MODEL_DIR,
        checkpoint_prefix=model_name,
        save_periodic_every_rollouts=SAVE_PERIODIC_EVERY_ROLLOUTS,
        save_best_update=SAVE_BEST_UPDATE,
        metrics_csv_path=metrics_csv_path,
        metrics_jsonl_path=metrics_jsonl_path,
        print_metrics_to_cli=PRINT_METRICS_TO_CLI,
        fsync_metrics=FSYNC_METRICS,
    )

    print("PPOConfig:")
    for key, value in ppo_config.__dict__.items():
        print(f"  {key}: {value}")
    print(f"  env_observation_model_kind: {ENV_OBSERVATION_MODEL_KIND}")
    print(f"  filter_observation_model_kind: {FILTER_OBSERVATION_MODEL_KIND}")
    print(f"  kde_bandwidth: {KDE_BANDWIDTH}")

    agent = PPOAgent(config=ppo_config)
    policy = agent.train(train_envs=train_envs)

    final_model_path = MODEL_DIR / f"{model_name}.zip"
    policy.save(final_model_path)
    print(f"Saved model: {final_model_path}")

    for env in train_envs.values():
        env.close()


if __name__ == "__main__":
    main()
