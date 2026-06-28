from viper_mgmt.emulation.emulation_manager import EmulationManager


def main() -> None:
    manager = EmulationManager()
    manager.render(scenario_id=1, emulation_id=1, force=False)
    print("Rendered scenario s1 (id=1), emulation id=1")


if __name__ == "__main__":
    main()
