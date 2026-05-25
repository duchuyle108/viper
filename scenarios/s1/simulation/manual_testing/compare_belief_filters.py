import csv
import random
from dataclasses import dataclass
from pathlib import Path

from scenarios.s1.simulation.config.factored_ot_pomdp_config import (
    make_factored_ot_pomdp_config,
)
from scenarios.s1.simulation.config.observation_model_loader import (
    load_factored_independent_kde_observation_model,
    load_factored_independent_observation_model,
)
from viper_core.simulation.factored_ot_intrusion_response.pomdp.env import FactoredOTPOMDPEnv
from viper_core.simulation.factored_ot_intrusion_response.pomdp.gym_mappers import FactoredOTActionMapper
from viper_core.simulation.factored_ot_intrusion_response.mdp.states import HostState, ProcessState


OBSERVATION_JSON = Path("/Users/dhle/work/git_repos/viper/data/s1/observation/observation_distributions.json")
OUTPUT_DIR = Path("/Users/dhle/work/git_repos/viper/data/s1/evaluation")
PER_STEP_CSV = OUTPUT_DIR / "belief_filter_comparison_kde_bw_sweep_per_step.csv"
SUMMARY_CSV = OUTPUT_DIR / "belief_filter_comparison_kde_bw_sweep_summary.csv"

NUM_EPISODES = 100
NUM_PARTICLES = 200
RESAMPLE_THRESHOLD_RATIO = 0.5
KDE_BANDWIDTHS = [1, 2, 3]
GLOBAL_SEED = 42
ATTACKER_STRATEGY = "opportunistic"


@dataclass
class Particle:
    state: object
    weight: float


class ParticleFilterEstimator:
    def __init__(
        self,
        env: FactoredOTPOMDPEnv,
        filter_observation_model,
        num_particles: int,
        resample_threshold_ratio: float,
        resampling_method: str,
        seed: int,
    ):
        if resampling_method not in {"systematic", "multinomial"}:
            raise ValueError("resampling_method must be systematic or multinomial")

        self.env = env
        self.filter_observation_model = filter_observation_model
        self.num_particles = num_particles
        self.resample_threshold_ratio = resample_threshold_ratio
        self.resampling_method = resampling_method
        self.rng = random.Random(seed)
        self.particles: list[Particle] = []

    def reset(self, initial_observation):
        self.particles = [
            Particle(
                state=self.env.initial_state_sampler.sample(),
                weight=1.0 / self.num_particles,
            )
            for _ in range(self.num_particles)
        ]
        self._weight_from_observation(
            defender_action=None,
            observation=initial_observation,
        )
        self._maybe_resample()

    def update(self, defender_action, observation):
        updated: list[Particle] = []

        for particle in self.particles:
            next_state = self.env.transition_model.sample(
                state=particle.state,
                action=defender_action,
            )
            likelihood = self.filter_observation_model.prob(
                observation=observation,
                state=next_state,
                action=defender_action,
            )
            updated.append(
                Particle(
                    state=next_state,
                    weight=particle.weight * likelihood,
                )
            )

        self.particles = updated
        self._normalise_weights()
        self._maybe_resample()

    def effective_sample_size(self) -> float:
        denominator = sum(p.weight * p.weight for p in self.particles)
        if denominator <= 0.0:
            return 0.0
        return 1.0 / denominator

    def host_marginal(self, host: str) -> dict[HostState, float]:
        marginal = {state: 0.0 for state in HostState}
        for particle in self.particles:
            marginal[particle.state.host_states[host]] += particle.weight
        return marginal

    def process_marginal(self, process: str) -> dict[ProcessState, float]:
        marginal = {state: 0.0 for state in ProcessState}
        for particle in self.particles:
            marginal[particle.state.process_states[process]] += particle.weight
        return marginal

    def _weight_from_observation(self, defender_action, observation):
        for particle in self.particles:
            likelihood = self.filter_observation_model.prob(
                observation=observation,
                state=particle.state,
                action=defender_action,
            )
            particle.weight *= likelihood
        self._normalise_weights()

    def _normalise_weights(self):
        total = sum(p.weight for p in self.particles)
        if total <= 0.0:
            uniform = 1.0 / len(self.particles)
            for particle in self.particles:
                particle.weight = uniform
            return
        for particle in self.particles:
            particle.weight /= total

    def _maybe_resample(self):
        if self.effective_sample_size() >= self.resample_threshold_ratio * self.num_particles:
            return
        if self.resampling_method == "systematic":
            self._systematic_resample()
        else:
            self._multinomial_resample()

    def _systematic_resample(self):
        cumulative = []
        running = 0.0
        for particle in self.particles:
            running += particle.weight
            cumulative.append(running)
        cumulative[-1] = 1.0

        step = 1.0 / self.num_particles
        start = self.rng.random() * step
        points = [start + idx * step for idx in range(self.num_particles)]

        new_particles: list[Particle] = []
        index = 0
        for point in points:
            while point > cumulative[index]:
                index += 1
            new_particles.append(
                Particle(
                    state=self.particles[index].state,
                    weight=1.0 / self.num_particles,
                )
            )
        self.particles = new_particles

    def _multinomial_resample(self):
        weights = [particle.weight for particle in self.particles]
        chosen = self.rng.choices(self.particles, weights=weights, k=self.num_particles)
        self.particles = [
            Particle(state=particle.state, weight=1.0 / self.num_particles)
            for particle in chosen
        ]


def make_env() -> FactoredOTPOMDPEnv:
    config = make_factored_ot_pomdp_config()
    observation_model = load_factored_independent_observation_model(
        path=OBSERVATION_JSON,
        hosts=config.hosts,
        processes=config.processes,
    )
    return FactoredOTPOMDPEnv(
        config=config,
        observation_model=observation_model,
        attacker_strategy=ATTACKER_STRATEGY,
    )


def l1_one_hot_error(probabilities: list[float], true_index: int) -> float:
    return sum(
        abs(prob - (1.0 if index == true_index else 0.0))
        for index, prob in enumerate(probabilities)
    )


def evaluate_filter_step(estimator: ParticleFilterEstimator, true_state, config):
    host_errors = []
    for host in config.hosts:
        marginal = estimator.host_marginal(host)
        probs = [marginal[host_state] for host_state in HostState]
        true_index = list(HostState).index(true_state.host_states[host])
        host_errors.append(l1_one_hot_error(probs, true_index))

    process_errors = []
    for process in config.processes:
        marginal = estimator.process_marginal(process)
        probs = [marginal[process_state] for process_state in ProcessState]
        true_index = list(ProcessState).index(true_state.process_states[process])
        process_errors.append(l1_one_hot_error(probs, true_index))

    mean_host_error = sum(host_errors) / len(host_errors)
    mean_process_error = sum(process_errors) / len(process_errors)
    mean_total_error = (sum(host_errors) + sum(process_errors)) / (
        len(host_errors) + len(process_errors)
    )
    return mean_host_error, mean_process_error, mean_total_error


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    random.seed(GLOBAL_SEED)
    env = make_env()
    config = env.config
    action_mapper = FactoredOTActionMapper(config=config)
    gym_action_count = action_mapper.action_space().n

    per_step_rows: list[dict] = []

    for bandwidth in KDE_BANDWIDTHS:
        filter_observation_model = load_factored_independent_kde_observation_model(
            path=OBSERVATION_JSON,
            hosts=config.hosts,
            processes=config.processes,
            bandwidth=bandwidth,
        )

        for episode in range(NUM_EPISODES):
            observation, info = env.reset()
            method_to_filter = {
                "sir_systematic": ParticleFilterEstimator(
                    env=env,
                    filter_observation_model=filter_observation_model,
                    num_particles=NUM_PARTICLES,
                    resample_threshold_ratio=RESAMPLE_THRESHOLD_RATIO,
                    resampling_method="systematic",
                    seed=GLOBAL_SEED + (episode * 7) + 1,
                ),
                "multinomial": ParticleFilterEstimator(
                    env=env,
                    filter_observation_model=filter_observation_model,
                    num_particles=NUM_PARTICLES,
                    resample_threshold_ratio=RESAMPLE_THRESHOLD_RATIO,
                    resampling_method="multinomial",
                    seed=GLOBAL_SEED + (episode * 7) + 2,
                ),
            }

            for estimator in method_to_filter.values():
                estimator.reset(initial_observation=observation)

            done = False
            while not done:
                gym_action = random.randrange(gym_action_count)
                defender_action = action_mapper.from_gym(gym_action)
                observation, reward, terminated, truncated, info = env.step(defender_action)
                true_state = info["state"]
                step_index = info["step_count"]

                for method_name, estimator in method_to_filter.items():
                    estimator.update(defender_action=defender_action, observation=observation)
                    host_err, process_err, total_err = evaluate_filter_step(
                        estimator=estimator,
                        true_state=true_state,
                        config=config,
                    )
                    per_step_rows.append(
                        {
                            "episode": episode,
                            "step": step_index,
                            "method": method_name,
                            "reward": round(float(reward), 4),
                            "host_l1_error": round(host_err, 6),
                            "process_l1_error": round(process_err, 6),
                            "total_l1_error": round(total_err, 6),
                            "ess": round(estimator.effective_sample_size(), 6),
                            "num_particles": NUM_PARTICLES,
                            "resample_threshold_ratio": RESAMPLE_THRESHOLD_RATIO,
                            "kde_bandwidth": bandwidth,
                        }
                    )

                done = terminated or truncated

            print(
                f"Completed bandwidth={bandwidth} episode "
                f"{episode + 1}/{NUM_EPISODES}"
            )

    write_csv(PER_STEP_CSV, per_step_rows)

    summary = {}
    for row in per_step_rows:
        method = row["method"]
        bandwidth = int(row["kde_bandwidth"])
        summary_key = (method, bandwidth)
        summary.setdefault(
            summary_key,
            {
                "count": 0,
                "host_l1_error_sum": 0.0,
                "process_l1_error_sum": 0.0,
                "total_l1_error_sum": 0.0,
                "ess_sum": 0.0,
            },
        )
        summary[summary_key]["count"] += 1
        summary[summary_key]["host_l1_error_sum"] += row["host_l1_error"]
        summary[summary_key]["process_l1_error_sum"] += row["process_l1_error"]
        summary[summary_key]["total_l1_error_sum"] += row["total_l1_error"]
        summary[summary_key]["ess_sum"] += row["ess"]

    summary_rows = []
    for (method, bandwidth), values in summary.items():
        count = max(1, values["count"])
        summary_rows.append(
            {
                "method": method,
                "kde_bandwidth": bandwidth,
                "num_episodes": NUM_EPISODES,
                "num_steps": values["count"],
                "mean_host_l1_error": round(values["host_l1_error_sum"] / count, 6),
                "mean_process_l1_error": round(values["process_l1_error_sum"] / count, 6),
                "mean_total_l1_error": round(values["total_l1_error_sum"] / count, 6),
                "mean_ess": round(values["ess_sum"] / count, 6),
                "num_particles": NUM_PARTICLES,
                "resample_threshold_ratio": RESAMPLE_THRESHOLD_RATIO,
            }
        )

    write_csv(SUMMARY_CSV, summary_rows)
    print(f"Wrote per-step comparison: {PER_STEP_CSV}")
    print(f"Wrote summary comparison: {SUMMARY_CSV}")


if __name__ == "__main__":
    main()
