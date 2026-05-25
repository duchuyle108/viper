from pathlib import Path

from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from scenarios.s1.simulation.config.observation_model_loader import (
    load_factored_independent_observation_model,
)
from viper_core.simulation.common.pomdp_gym import POMDPGymEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.env import FactoredOTPOMDPEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.gym_mappers import (
    FactoredOTActionMapper,
    FactoredOTObservationMapper,
)
from viper_core.simulation.factored_ot_intrusion_response.pomdp.observation_model import FactoredOTObservation

ATTACKER_STRATEGY = "opportunistic"


def make_factored_env() -> FactoredOTPOMDPEnv:
    config = make_factored_ot_pomdp_config()

    observation_model = load_factored_independent_observation_model(
        path=Path(
            "/Users/dhle/work/git_repos/viper/data/s1/observation/observation_distributions.json"
        ),
        hosts=config.hosts,
        processes=config.processes,
    )

    return FactoredOTPOMDPEnv(
        config=config,
        observation_model=observation_model,
        attacker_strategy=ATTACKER_STRATEGY,
    )


def make_gym_env() -> POMDPGymEnv:
    factored_env = make_factored_env()

    return POMDPGymEnv(
        env=factored_env,
        action_mapper=FactoredOTActionMapper(factored_env.config),
        observation_mapper=FactoredOTObservationMapper(
            config=factored_env.config,
            max_traffic_value=10_000.0,
        ),
    )


def print_factored_observation_components(
    observation: FactoredOTObservation,
) -> None:
    print("Factored observation components:")
    print(f"  global_traffic: {observation.global_traffic}")

    for host, value in observation.host_traffic.items():
        print(f"  host_traffic[{host}]: {value}")

    for process, value in observation.process_traffic.items():
        print(f"  process_traffic[{process}]: {value}")


def print_defender_actions(action_mapper: FactoredOTActionMapper) -> None:
    print("\nAvailable defender actions:")
    for index, action in enumerate(action_mapper.actions):
        print(
            f"{index}: target_host={action.target_host}, "
            f"target_process={action.target_process}"
        )


def main() -> None:
    gym_env = make_gym_env()
    factored_env: FactoredOTPOMDPEnv = gym_env.env
    action_mapper = FactoredOTActionMapper(factored_env.config)

    gym_observation, info = gym_env.reset()

    terminated = False
    truncated = False

    while not (terminated or truncated):
        print("\n" + "=" * 80)
        print(f"Step: {info['step_count']}")
        print(f"Gym observation vector: {gym_observation}")
        print(f"POMDP observation object: {factored_env.observation}")

        print("\nUnderlying state table:")
        factored_env.print_state_table()

        print()
        print_factored_observation_components(factored_env.observation)

        print_defender_actions(action_mapper)
        choice = input("\nChoose defender action index (q to quit): ").strip()
        if choice.lower() in {"q", "quit", "exit"}:
            break
        try:
            action = int(choice)
            if action < 0 or action >= gym_env.action_space.n:
                raise ValueError
        except ValueError:
            print("Invalid action. Using idle (0).")
            action = 0

        (
            gym_observation,
            reward,
            terminated,
            truncated,
            info,
        ) = gym_env.step(action)

        print(f"Reward: {reward}")
        print(f"Cumulative reward: {info['cumulative_reward']}")

    print("\nEpisode ended.")


if __name__ == "__main__":
    main()
