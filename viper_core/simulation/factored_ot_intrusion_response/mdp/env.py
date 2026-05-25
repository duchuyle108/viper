from simulation.pomdp import POMDPEnv
from simulation.pomdp.termination_models import FixedHorizonTerminationModel

from viper_core.simulation.factored_ot_intrusion_response.attackers import (
    ExplorativeProgressPolicy,
    OpportunisticLearnerPolicy,
    StealthyAdaptivePolicy,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.config import (
    FactoredOTPOMDPConfig,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.initial_state_sampler import (
    FactoredOTInitialStateSampler,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.reward_model import (
    FactoredOTRewardModel,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.transition_model import (
    FactoredOTTransitionModel,
)
from viper_core.simulation.factored_ot_intrusion_response.utils.utils import state_to_table


class _IdentityStateObservationModel:
    def sample(self, state, action):
        return state

    def prob(self, observation, state, action):
        return float(observation == state)

    def log_prob(self, observation, state, action):
        return 0.0 if observation == state else float("-inf")


class FactoredOTMDPEnv(POMDPEnv):
    DEFAULT_STRATEGY_BUILDERS = {
        "opportunistic": OpportunisticLearnerPolicy,
        "explorative": ExplorativeProgressPolicy,
        "stealthy_adaptive": StealthyAdaptivePolicy,
    }

    def __init__(
        self,
        config: FactoredOTPOMDPConfig,
        attacker_strategy: str,
        strategy_names: tuple[str, ...] = (
            "opportunistic",
            "explorative",
            "stealthy_adaptive",
        ),
        strategy_switch_probability: float = 0.0,
        random_seed: int | None = None,
    ):
        strategy_policies = {
            strategy_name: self._build_strategy_policy(
                strategy_name=strategy_name,
                config=config,
            )
            for strategy_name in strategy_names
        }
        if attacker_strategy not in strategy_policies:
            valid_names = ", ".join(sorted(strategy_policies.keys()))
            raise ValueError(
                f"attacker_strategy must be one of: {valid_names}. "
                f"Got: {attacker_strategy}"
            )

        transition_model = FactoredOTTransitionModel(
            config=config,
            strategy_policies=strategy_policies,
            random_seed=random_seed,
        )
        reward_model = FactoredOTRewardModel(
            config=config.reward_config,
        )
        initial_state_sampler = FactoredOTInitialStateSampler(
            config=config,
            attacker_strategy=attacker_strategy,
        )
        termination_model = FixedHorizonTerminationModel(
            horizon=config.horizon,
        )

        super().__init__(
            transition_model=transition_model,
            observation_model=_IdentityStateObservationModel(),
            reward_model=reward_model,
            initial_state_sampler=initial_state_sampler,
            termination_model=termination_model,
            discount_factor=config.discount_factor,
        )

        self.config = config
        self.strategy_names = tuple(strategy_policies.keys())
        self.attacker_strategy = attacker_strategy
        self.strategy_switch_probability = strategy_switch_probability

    def _build_strategy_policy(
        self,
        strategy_name: str,
        config: FactoredOTPOMDPConfig,
    ):
        builder = self.DEFAULT_STRATEGY_BUILDERS.get(strategy_name)
        if builder is None:
            valid_names = ", ".join(sorted(self.DEFAULT_STRATEGY_BUILDERS.keys()))
            raise ValueError(
                f"Unknown strategy_name: {strategy_name}. "
                f"Valid names: {valid_names}"
            )
        return builder(config)

    def state_table(self) -> str:
        return state_to_table(self.state)

    def print_state_table(self) -> None:
        print(self.state_table())
