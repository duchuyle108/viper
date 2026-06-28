from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from scenarios.s1.simulation.config.observation_model_loader import (
    load_factored_joint_observation_model,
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
    PPO_CLIP_RANGE,
    PPO_ENT_COEF,
    PPO_GAE_LAMBDA,
    PPO_GAMMA,
    PPO_MAX_GRAD_NORM,
    PPO_POLICY_HIDDEN_SIZE,
    PPO_TENSORBOARD_LOG,
    PPO_VERBOSE,
    PPO_VF_COEF,
    PRINT_METRICS_TO_CLI,
    SAVE_BEST_UPDATE,
    SAVE_PERIODIC_EVERY_ROLLOUTS,
    LSTM_ENABLE_CRITIC_LSTM,
    LSTM_HIDDEN_SIZE,
    LSTM_NUM_LAYERS,
    LSTM_SHARED,
    TRAINING_RANDOM_SEED,
    TOTAL_TIMESTEPS,
    set_global_seed,
)
from stable_baselines3.common.monitor import Monitor

from viper_core.agents.recurrent_ppo import RecurrentPPOAgent, RecurrentPPOConfig
from viper_core.simulation.common.pomdp_gym import POMDPGymEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.env import FactoredOTPOMDPEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.gym_mappers import (
    FactoredOTActionMapper,
    FactoredOTObservationMapper,
)

# ============================================================================
# Tuned recurrent settings (kept separate from vanilla PPO config)
# ============================================================================
LSTM_PPO_LEARNING_RATE = 1e-4
LSTM_PPO_N_STEPS = 3000
LSTM_PPO_BATCH_SIZE = 100
LSTM_PPO_N_EPOCHS = 5
PPO_POLICY_HIDDEN_SIZE = 256

MAX_TRAFFIC_VALUE = 10_000.0
METRICS_CSV_NAME = f"lstm_ppo_tuned_training_log_seed{TRAINING_RANDOM_SEED}.csv"
USE_JOINT_OBSERVATION_MODEL = False


def make_env_with_attacker(attacker_name: str):
    config = make_factored_ot_pomdp_config()
    if attacker_name not in {"opportunistic", "explorative", "stealthy_adaptive"}:
        raise ValueError(f"Unknown attacker_name: {attacker_name}")

    if USE_JOINT_OBSERVATION_MODEL:
        observation_model = load_factored_joint_observation_model(
            path=JOINT_OBSERVATION_JSON,
            hosts=config.hosts,
            processes=config.processes,
        )
    else:
        observation_model = load_factored_independent_observation_model(
            path=OBSERVATION_JSON,
            hosts=config.hosts,
            processes=config.processes,
        )

    base_env = FactoredOTPOMDPEnv(
        config=config,
        observation_model=observation_model,
        attacker_strategy=attacker_name,
        strategy_names=(attacker_name,),
    )

    gym_env = POMDPGymEnv(
        env=base_env,
        action_mapper=FactoredOTActionMapper(config),
        observation_mapper=FactoredOTObservationMapper(
            config=config,
            max_traffic_value=MAX_TRAFFIC_VALUE,
        ),
    )

    return Monitor(gym_env)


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
    model_name = f"lstm_ppo_multi_attacker_tuned_seed_{TRAINING_RANDOM_SEED}"

    config = RecurrentPPOConfig(
        total_timesteps=TOTAL_TIMESTEPS,
        learning_rate=LSTM_PPO_LEARNING_RATE,
        n_steps=LSTM_PPO_N_STEPS,
        batch_size=LSTM_PPO_BATCH_SIZE,
        n_epochs=LSTM_PPO_N_EPOCHS,
        gamma=PPO_GAMMA,
        gae_lambda=PPO_GAE_LAMBDA,
        clip_range=PPO_CLIP_RANGE,
        ent_coef=PPO_ENT_COEF,
        vf_coef=PPO_VF_COEF,
        max_grad_norm=PPO_MAX_GRAD_NORM,
        seed=TRAINING_RANDOM_SEED,
        verbose=PPO_VERBOSE,
        tensorboard_log=PPO_TENSORBOARD_LOG,
        mlp_hidden_layers=[PPO_POLICY_HIDDEN_SIZE, PPO_POLICY_HIDDEN_SIZE, PPO_POLICY_HIDDEN_SIZE],
        confidence_interval_percentage=CONFIDENCE_INTERVAL_PERCENTAGE,
        lstm_hidden_size=LSTM_HIDDEN_SIZE,
        n_lstm_layers=LSTM_NUM_LAYERS,
        shared_lstm=LSTM_SHARED,
        enable_critic_lstm=LSTM_ENABLE_CRITIC_LSTM,
        model_checkpoint_dir=MODEL_DIR,
        checkpoint_prefix=model_name,
        save_periodic_every_rollouts=SAVE_PERIODIC_EVERY_ROLLOUTS,
        save_best_update=SAVE_BEST_UPDATE,
        metrics_csv_path=metrics_csv_path,
        metrics_jsonl_path=metrics_jsonl_path,
        print_metrics_to_cli=PRINT_METRICS_TO_CLI,
        fsync_metrics=FSYNC_METRICS,
    )

    print("RecurrentPPOConfig (tuned):")
    for key, value in config.__dict__.items():
        print(f"  {key}: {value}")

    agent = RecurrentPPOAgent(config=config)
    policy = agent.train(train_envs=train_envs)

    final_model_path = MODEL_DIR / f"{model_name}.zip"
    policy.save(final_model_path)
    print(f"Saved model: {final_model_path}")

    for env in train_envs.values():
        env.close()


if __name__ == "__main__":
    main()
