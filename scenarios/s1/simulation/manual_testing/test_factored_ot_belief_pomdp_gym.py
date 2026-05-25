from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from scenarios.s1.simulation.config.observation_model_loader import (
    load_factored_independent_kde_observation_model,
    load_factored_independent_observation_model,
)
from scenarios.s1.simulation.config.training_config import OBSERVATION_JSON
from viper_core.simulation.factored_ot_intrusion_response.pomdp.env import FactoredOTPOMDPEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.gym_mappers import FactoredOTActionMapper
from viper_core.simulation.factored_ot_intrusion_response.pomdp.particle_filter_gym_env import (
    ParticleFilterBeliefOTGymEnv,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.states import AttackerActionType, HostState, ProcessState

ATTACKER_STRATEGY = "opportunistic"
KDE_BANDWIDTH = 1
PF_NUM_PARTICLES = 500
PF_RESAMPLE_THRESHOLD_RATIO = 0.5
PF_RANDOM_SEED = None


def make_env() -> ParticleFilterBeliefOTGymEnv:
    config = make_factored_ot_pomdp_config()
    env_observation_model = load_factored_independent_observation_model(
        path=OBSERVATION_JSON,
        hosts=config.hosts,
        processes=config.processes,
    )
    filter_observation_model = load_factored_independent_kde_observation_model(
        path=OBSERVATION_JSON,
        hosts=config.hosts,
        processes=config.processes,
        bandwidth=KDE_BANDWIDTH,
    )

    base_env = FactoredOTPOMDPEnv(
        config=config,
        observation_model=env_observation_model,
        attacker_strategy=ATTACKER_STRATEGY,
        strategy_names=(ATTACKER_STRATEGY,),
    )

    return ParticleFilterBeliefOTGymEnv(
        env=base_env,
        filter_observation_model=filter_observation_model,
        num_particles=PF_NUM_PARTICLES,
        resample_threshold_ratio=PF_RESAMPLE_THRESHOLD_RATIO,
        random_seed=PF_RANDOM_SEED,
    )


def print_defender_actions(action_mapper: FactoredOTActionMapper) -> None:
    print("\nAvailable defender actions:")
    for index, action in enumerate(action_mapper.actions):
        print(
            f"{index}: target_host={action.target_host}, "
            f"target_process={action.target_process}"
        )


def print_readable_belief(
    belief_vector,
    base_env: FactoredOTPOMDPEnv,
) -> None:
    hosts = tuple(base_env.config.hosts)
    processes = tuple(base_env.config.processes)
    strategy_names = tuple(base_env.strategy_names)
    action_types = tuple(action_type.value for action_type in AttackerActionType)
    target_hosts = (None, "all", *hosts)
    target_processes = (None, *processes)

    host_state_names = [state.value for state in HostState]
    process_state_names = [state.value for state in ProcessState]

    values = list(map(float, belief_vector))
    offset = 0

    print("Belief observation (readable):")

    for host in hosts:
        n = len(host_state_names)
        probs = values[offset:offset + n]
        offset += n
        print(f"  host {host} ({host_state_names}): {probs}")

    for process in processes:
        n = len(process_state_names)
        probs = values[offset:offset + n]
        offset += n
        print(f"  process {process} ({process_state_names}): {probs}")

    n = len(strategy_names)
    probs = values[offset:offset + n]
    offset += n
    print(f"  attacker_strategy {list(strategy_names)}: {probs}")

    n = len(action_types)
    probs = values[offset:offset + n]
    offset += n
    print(f"  attacker_action_type {list(action_types)}: {probs}")

    n = len(target_hosts)
    probs = values[offset:offset + n]
    offset += n
    print(f"  attacker_target_host {list(target_hosts)}: {probs}")

    n = len(target_processes)
    probs = values[offset:offset + n]
    offset += n
    print(f"  attacker_target_process {list(target_processes)}: {probs}")


def main() -> None:
    belief_env = make_env()
    base_env: FactoredOTPOMDPEnv = belief_env.env
    action_mapper = FactoredOTActionMapper(base_env.config)

    gym_observation, info = belief_env.reset()

    terminated = False
    truncated = False

    while not (terminated or truncated):
        print("\n" + "=" * 80)
        print(f"Step: {info['step_count']}")
        print_readable_belief(gym_observation, base_env=base_env)
        print(f"POMDP observation object: {base_env.observation}")

        print("\nUnderlying state table:")
        base_env.print_state_table()

        print_defender_actions(action_mapper)
        choice = input("\nChoose defender action index (q to quit): ").strip()
        if choice.lower() in {"q", "quit", "exit"}:
            break
        try:
            action = int(choice)
            if action < 0 or action >= belief_env.action_space.n:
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
        ) = belief_env.step(action)

        print(f"Reward: {reward}")
        print(f"Cumulative reward: {info['cumulative_reward']}")
        print(f"Belief ESS: {info.get('belief_effective_sample_size')}")

    print("\nEpisode ended.")


if __name__ == "__main__":
    main()
