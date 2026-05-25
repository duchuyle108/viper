from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.actions import DefenderAction
from viper_core.simulation.factored_ot_intrusion_response.mdp.env import FactoredOTMDPEnv


ATTACKER_STRATEGY = "opportunistic"


def make_env() -> FactoredOTMDPEnv:
    config = make_factored_ot_pomdp_config()
    return FactoredOTMDPEnv(
        config=config,
        attacker_strategy=ATTACKER_STRATEGY,
    )


def print_defender_actions(env: FactoredOTMDPEnv) -> list[DefenderAction]:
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
    observation, info = env.reset()

    terminated = False
    while not terminated:
        print("\n" + "=" * 80)
        print(f"Step: {info['step_count']}")
        print("\nSTATE")
        env.print_state_table()

        print("\nOBSERVATION (MDP = fully observable state)")
        env.print_observation_table()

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
