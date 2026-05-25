from typing import Any

from viper_mgmt.emulation.emulation import Emulation
from viper_mgmt.emulation.emulation_config import Endpoint


class EmulationManager:
    """
    Thin facade over Emulation objects.

    This is the integration point for CLI, API, DB, or experiment scripts.
    """

    def get_emulation(self, scenario_id: int, emulation_id: int) -> Emulation:
        return Emulation(int(scenario_id), int(emulation_id))

    def render(self, scenario_id: int, emulation_id: int, force: bool = False) -> None:
        self.get_emulation(scenario_id, emulation_id).render(force=force)

    def deploy(self, scenario_id: int, emulation_id: int) -> None:
        self.get_emulation(scenario_id, emulation_id).deploy()

    def destroy(self, scenario_id: int, emulation_id: int) -> None:
        self.get_emulation(scenario_id, emulation_id).destroy()

    def delete(self, scenario_id: int, emulation_id: int) -> None:
        self.get_emulation(scenario_id, emulation_id).delete()

    def execute(
        self,
        scenario_id: int,
        emulation_id: int,
        n_steps: int,
        step_duration: float,
    ) -> None:
        self.get_emulation(scenario_id, emulation_id).execute(
            n_steps=n_steps,
            step_duration=step_duration,
        )

    def get_metadata(self, scenario_id: int, emulation_id: int) -> dict[str, Any]:
        return self.get_emulation(scenario_id, emulation_id).load_metadata()

    def get_endpoint(
        self,
        scenario_id: int,
        emulation_id: int,
        name: str,
    ) -> Endpoint | None:
        return self.get_emulation(scenario_id, emulation_id).config.endpoints.get(name)

    def get_extra(
        self,
        scenario_id: int,
        emulation_id: int,
        name: str,
    ) -> Endpoint | None:
        return self.get_emulation(scenario_id, emulation_id).config.extras.get(name)