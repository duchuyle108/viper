from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from viper_core.simulation.common.pomdp_gym import POMDPGymEnv
from viper_core.simulation.factored_ot_intrusion_response.mdp import (
    FactoredOTActionMapper,
    FactoredOTMDPEnv,
    FactoredOTMDPObservationMapper,
)


ATTACKER_STRATEGY = "opportunistic"


def make_env() -> FactoredOTMDPEnv:
    config = make_factored_ot_pomdp_config()
    return FactoredOTMDPEnv(
        config=config,
        attacker_strategy=ATTACKER_STRATEGY,
    )


def print_defender_actions(action_mapper: FactoredOTActionMapper) -> None:
    actions = action_mapper.actions

    print("\nAvailable defender actions:")
    for index, action in enumerate(actions):
        print(
            f"{index}: "
            f"target_host={action.target_host}, "
            f"target_process={action.target_process}"
        )


def make_gym_env() -> POMDPGymEnv:
    mdp_env = make_env()
    return POMDPGymEnv(
        env=mdp_env,
        action_mapper=FactoredOTActionMapper(config=mdp_env.config),
        observation_mapper=FactoredOTMDPObservationMapper(
            config=mdp_env.config,
            strategy_order=tuple(mdp_env.strategy_names),
        ),
    )


def main() -> None:
    gym_env = make_gym_env()
    mdp_env: FactoredOTMDPEnv = gym_env.env
    action_mapper = FactoredOTActionMapper(config=mdp_env.config)
    gym_observation, info = gym_env.reset()

    terminated = False
    truncated = False
    while not (terminated or truncated):
        print("\n" + "=" * 80)
        print(f"Step: {info['step_count']}")
        print(f"Gym observation vector: {gym_observation}")

        print("\nUnderlying MDP state table:")
        mdp_env.print_state_table()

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

        gym_observation, reward, terminated, truncated, info = gym_env.step(action)
        print(f"\nReward: {reward}")
        print(f"Cumulative reward: {info['cumulative_reward']}")

    print("\nFinal state")
    mdp_env.print_state_table()


if __name__ == "__main__":
    main()
