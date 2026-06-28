from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from scenarios.s1.simulation.config.observation_model_loader import (
    load_factored_joint_observation_model,
)
from scenarios.s1.simulation.config.training_config import (
    ATTACKER_NAMES,
    CONFIDENCE_INTERVAL_PERCENTAGE,
    FSYNC_METRICS,
    JOINT_OBSERVATION_JSON,
    LOG_DIR,
    LSTM_ENABLE_CRITIC_LSTM,
    LSTM_HIDDEN_SIZE,
    LSTM_NUM_LAYERS,
    LSTM_SHARED,
    METRICS_JSONL_NAME,
    MODEL_DIR,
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
    TOTAL_TIMESTEPS,
    TRAINING_RANDOM_SEED,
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

MAX_TRAFFIC_VALUE = 10_000.0
JOINT_LOG_DIR = LOG_DIR / "joint_pomdp"
JOINT_MODEL_DIR = MODEL_DIR / "joint_pomdp"
METRICS_CSV_NAME = f"lstm_ppo_training_log_seed{TRAINING_RANDOM_SEED}.csv"
MODEL_NAME = f"lstm_ppo_multi_attacker_seed_{TRAINING_RANDOM_SEED}"


def make_env_with_attacker(attacker_name: str):
    config = make_factored_ot_pomdp_config()
    if attacker_name not in {"opportunistic", "explorative", "stealthy_adaptive"}:
        raise ValueError(f"Unknown attacker_name: {attacker_name}")

    observation_model = load_factored_joint_observation_model(
        path=JOINT_OBSERVATION_JSON,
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

    JOINT_LOG_DIR.mkdir(parents=True, exist_ok=True)
    JOINT_MODEL_DIR.mkdir(parents=True, exist_ok=True)

    train_envs = {
        name: make_env_with_attacker(attacker_name=name)
        for name in ATTACKER_NAMES
    }

    metrics_csv_path = JOINT_LOG_DIR / METRICS_CSV_NAME
    metrics_jsonl_path = (
        JOINT_LOG_DIR / METRICS_JSONL_NAME
        if METRICS_JSONL_NAME.strip()
        else None
    )

    config = RecurrentPPOConfig(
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
        lstm_hidden_size=LSTM_HIDDEN_SIZE,
        n_lstm_layers=LSTM_NUM_LAYERS,
        shared_lstm=LSTM_SHARED,
        enable_critic_lstm=LSTM_ENABLE_CRITIC_LSTM,
        model_checkpoint_dir=JOINT_MODEL_DIR,
        checkpoint_prefix=MODEL_NAME,
        save_periodic_every_rollouts=SAVE_PERIODIC_EVERY_ROLLOUTS,
        save_best_update=SAVE_BEST_UPDATE,
        metrics_csv_path=metrics_csv_path,
        metrics_jsonl_path=metrics_jsonl_path,
        print_metrics_to_cli=PRINT_METRICS_TO_CLI,
        fsync_metrics=FSYNC_METRICS,
    )

    print("RecurrentPPOConfig (joint POMDP):")
    for key, value in config.__dict__.items():
        print(f"  {key}: {value}")

    agent = RecurrentPPOAgent(config=config)
    policy = agent.train(train_envs=train_envs)

    final_model_path = JOINT_MODEL_DIR / f"{MODEL_NAME}.zip"
    policy.save(final_model_path)
    print(f"Saved model: {final_model_path}")

    for env in train_envs.values():
        env.close()


if __name__ == "__main__":
    main()
