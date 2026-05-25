from pathlib import Path

from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from scenarios.s1.simulation.config.observation_model_loader import (
    load_factored_independent_observation_model,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.actions import DefenderAction
from viper_core.simulation.factored_ot_intrusion_response.pomdp.env import FactoredOTPOMDPEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.gym_mappers import (
    FactoredOTObservationMapper,
)
from viper_core.simulation.factored_ot_intrusion_response.pomdp.observation_model import (
    FactoredOTObservationModel,
)

ATTACKER_STRATEGY = "opportunistic"
MAX_TRAFFIC_VALUE = 10_000.0


def make_observation_model(
    hosts: tuple[str, ...],
    processes: tuple[str, ...],
    observation_distribution_path: Path,
) -> FactoredOTObservationModel:
    return load_factored_independent_observation_model(
        path=observation_distribution_path,
        hosts=hosts,
        processes=processes,
    )


def make_env() -> FactoredOTPOMDPEnv:
    config = make_factored_ot_pomdp_config()

    observation_model = make_observation_model(
        hosts=config.hosts,
        processes=config.processes,
        observation_distribution_path=Path(
            "/Users/dhle/work/git_repos/viper/data/s1/observation/observation_distributions.json"
        ),
    )

    return FactoredOTPOMDPEnv(
        config=config,
        observation_model=observation_model,
        attacker_strategy=ATTACKER_STRATEGY,
    )


def print_defender_actions(env: FactoredOTPOMDPEnv) -> list[DefenderAction]:
    actions = [DefenderAction()]

    for host in env.config.hosts:
        actions.append(DefenderAction(target_host=host))

    for process in env.config.processes:
        actions.append(DefenderAction(target_process=process))

    actions.append(
        DefenderAction(
            target_host="all",
            target_process="all",
        )
    )

    print("\nAvailable defender actions:")
    for index, action in enumerate(actions):
        print(
            f"{index}: "
            f"target_host={action.target_host}, "
            f"target_process={action.target_process}"
        )

    return actions


def main() -> None:
    env = make_env()
    observation_mapper = FactoredOTObservationMapper(
        config=env.config,
        max_traffic_value=MAX_TRAFFIC_VALUE,
    )

    observation, info = env.reset()

    terminated = False

    while not terminated:
        print("\n" + "=" * 80)
        print(f"Step: {info['step_count']}")
        print("\nSTATE")
        env.print_state_table()
        print(f"\nObservation vector: {observation_mapper.to_gym(observation)}")

        # print("\nOBSERVATION")
        # env.print_observation_table()

        actions = print_defender_actions(env)

        choice = input("\nChoose defender action index: ").strip()

        if choice.lower() in {"q", "quit", "exit"}:
            break

        try:
            action = actions[int(choice)]
        except (ValueError, IndexError):
            print("Invalid action. Using idle.")
            action = DefenderAction()

        observation, reward, terminated, truncated, info = env.step(action)

        print(f"\nReward: {reward}")
        print(f"Cumulative reward: {info['cumulative_reward']}")

        if truncated:
            break

    print("\nFinal state")
    env.print_state_table()


if __name__ == "__main__":
    main()
