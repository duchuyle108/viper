from viper_core.simulation.factored_ot_intrusion_response.mdp.env import FactoredOTMDPEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.observation_model import (
    FactoredOTObservationModel,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.config import (
    FactoredOTPOMDPConfig,
)
from viper_core.simulation.factored_ot_intrusion_response.utils.utils import (
    observation_to_table,
)


class FactoredOTPOMDPEnv(FactoredOTMDPEnv):
    def __init__(
        self,
        config: FactoredOTPOMDPConfig,
        observation_model: FactoredOTObservationModel,
        attacker_strategy: str,
        strategy_names: tuple[str, ...] = (
            "opportunistic",
            "explorative",
            "stealthy_adaptive",
        ),
        strategy_switch_probability: float = 0.0,
        random_seed: int | None = None,
    ):
        super().__init__(
            config=config,
            attacker_strategy=attacker_strategy,
            strategy_names=strategy_names,
            strategy_switch_probability=strategy_switch_probability,
            random_seed=random_seed,
        )
        self.observation_model = observation_model

    def observation_table(self) -> str:
        return observation_to_table(self.observation)

    def print_observation_table(self) -> None:
        print(self.observation_table())
