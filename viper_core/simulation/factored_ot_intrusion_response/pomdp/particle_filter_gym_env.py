import random
from dataclasses import dataclass

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from viper_core.estimation.belief.aggregators import FactoredOTBeliefAggregator

from ..mdp.actions import DefenderAction
from .gym_mappers import FactoredOTActionMapper
from .observation_model import FactoredOTObservation, FactoredOTObservationModel
from ..mdp.states import AttackerActionType, FactoredOTState, HostState, ProcessState


@dataclass
class _ParticleSet:
    states: list[FactoredOTState]
    weights: list[float]


class _FactoredOTParticleFilter:
    def __init__(
        self,
        env,
        filter_observation_model: FactoredOTObservationModel,
        num_particles: int,
        resample_threshold_ratio: float = 0.5,
        random_seed: int | None = None,
        reset_broad_belief_after_failures: int | None = None,
        broad_reset_prior_fraction: float = 0.2,
    ):
        if num_particles <= 0:
            raise ValueError("num_particles must be positive")
        if not 0.0 < resample_threshold_ratio <= 1.0:
            raise ValueError("resample_threshold_ratio must be in (0, 1]")
        if reset_broad_belief_after_failures is not None and reset_broad_belief_after_failures <= 0:
            raise ValueError("reset_broad_belief_after_failures must be positive when set")
        if not 0.0 <= broad_reset_prior_fraction <= 1.0:
            raise ValueError("broad_reset_prior_fraction must be in [0, 1]")

        self.env = env
        self.filter_observation_model = filter_observation_model
        self.num_particles = num_particles
        self.resample_threshold_ratio = resample_threshold_ratio
        self.random = random.Random(random_seed)
        self.particles = _ParticleSet(states=[], weights=[])
        self.reset_broad_belief_after_failures = reset_broad_belief_after_failures
        self.broad_reset_prior_fraction = broad_reset_prior_fraction
        self.consecutive_zero_likelihood_failures = 0
        self.last_update_mode = "exact"

    def reset(self, initial_observation: FactoredOTObservation) -> None:
        initial_states = [
            self.env.initial_state_sampler.sample()
            for _ in range(self.num_particles)
        ]

        uniform_weights = [1.0 / self.num_particles] * self.num_particles
        self.particles = _ParticleSet(states=initial_states, weights=uniform_weights)
        self.consecutive_zero_likelihood_failures = 0
        self.last_update_mode = "exact"
        self._weight_from_observation(
            defender_action=None,
            observation=initial_observation,
        )
        self._maybe_resample()

    def update(
        self,
        defender_action: DefenderAction,
        observation: FactoredOTObservation,
    ) -> None:
        propagated_states: list[FactoredOTState] = []
        propagated_weights: list[float] = []

        for particle_state, prior_weight in zip(
            self.particles.states,
            self.particles.weights,
            strict=True,
        ):
            # Propagate each particle using the env transition model, which
            # selects attacker action according to the particle's strategy.
            next_particle_state = self.env.transition_model.sample(
                state=particle_state,
                action=defender_action,
            )

            likelihood = self.filter_observation_model.prob(
                observation=observation,
                state=next_particle_state,
                action=defender_action,
            )

            propagated_states.append(next_particle_state)
            propagated_weights.append(prior_weight * likelihood)

        if any(weight > 0.0 for weight in propagated_weights):
            self.consecutive_zero_likelihood_failures = 0
            self.last_update_mode = "exact"
            next_particles = _ParticleSet(
                states=propagated_states,
                weights=self._normalise_weights(propagated_weights),
            )
        else:
            self.consecutive_zero_likelihood_failures += 1
            if (
                self.reset_broad_belief_after_failures is not None
                and self.consecutive_zero_likelihood_failures >= self.reset_broad_belief_after_failures
            ):
                next_particles = self._broad_reset_particles(
                    propagated_states=propagated_states,
                )
                self.consecutive_zero_likelihood_failures = 0
                self.last_update_mode = "broad_reset"
            else:
                next_particles = _ParticleSet(
                    states=propagated_states,
                    weights=list(self.particles.weights),
                )
                self.last_update_mode = "predict_only"

        self.particles = next_particles
        self._maybe_resample()

    def belief_vector(self, aggregator: FactoredOTBeliefAggregator) -> np.ndarray:
        return aggregator.aggregate(
            states=self.particles.states,
            weights=self.particles.weights,
        )

    def effective_sample_size(self) -> float:
        denominator = sum(weight * weight for weight in self.particles.weights)
        if denominator <= 0.0:
            return 0.0
        return 1.0 / denominator

    def _weight_from_observation(
        self,
        defender_action: DefenderAction | None,
        observation: FactoredOTObservation,
    ) -> None:
        weighted = []
        for particle_state, prior_weight in zip(
            self.particles.states,
            self.particles.weights,
            strict=True,
        ):
            likelihood = self.filter_observation_model.prob(
                observation=observation,
                state=particle_state,
                action=defender_action,
            )
            weighted.append(prior_weight * likelihood)
        if any(weight > 0.0 for weight in weighted):
            self.consecutive_zero_likelihood_failures = 0
            self.last_update_mode = "exact"
            self.particles.weights = self._normalise_weights(weighted)
            return

        self.consecutive_zero_likelihood_failures += 1
        if (
            self.reset_broad_belief_after_failures is not None
            and self.consecutive_zero_likelihood_failures >= self.reset_broad_belief_after_failures
        ):
            self.particles = self._broad_reset_particles(
                propagated_states=self.particles.states,
            )
            self.consecutive_zero_likelihood_failures = 0
            self.last_update_mode = "broad_reset"
            return

        self.last_update_mode = "predict_only"

    def _maybe_resample(self) -> None:
        ess = self.effective_sample_size()
        if ess >= self.resample_threshold_ratio * self.num_particles:
            return

        cumulative = []
        running = 0.0
        for weight in self.particles.weights:
            running += weight
            cumulative.append(running)
        cumulative[-1] = 1.0

        start = self.random.random() / self.num_particles
        step = 1.0 / self.num_particles
        points = [start + index * step for index in range(self.num_particles)]

        resampled_states: list[FactoredOTState] = []
        index = 0
        for point in points:
            while point > cumulative[index]:
                index += 1
            resampled_states.append(self.particles.states[index])

        self.particles = _ParticleSet(
            states=resampled_states,
            weights=[1.0 / self.num_particles] * self.num_particles,
        )

    def _normalise_weights(self, weights: list[float]) -> list[float]:
        total = sum(weights)
        if total <= 0.0:
            return [1.0 / len(weights)] * len(weights)
        return [weight / total for weight in weights]

    def _broad_reset_particles(
        self,
        propagated_states: list[FactoredOTState],
    ) -> _ParticleSet:
        prior_injections = round(self.num_particles * self.broad_reset_prior_fraction)
        propagated_count = self.num_particles - prior_injections

        reset_states: list[FactoredOTState] = []
        if propagated_states:
            reset_states.extend(
                self.random.choices(
                    propagated_states,
                    k=propagated_count,
                )
            )

        for _ in range(prior_injections):
            reset_states.append(self.env.initial_state_sampler.sample())

        if len(reset_states) < self.num_particles:
            reset_states.extend(
                self.random.choices(
                    propagated_states or [self.env.initial_state_sampler.sample()],
                    k=self.num_particles - len(reset_states),
                )
            )

        return _ParticleSet(
            states=reset_states,
            weights=[1.0 / self.num_particles] * self.num_particles,
        )


class ParticleFilterBeliefOTGymEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(
        self,
        env,
        filter_observation_model: FactoredOTObservationModel,
        num_particles: int = 500,
        resample_threshold_ratio: float = 0.5,
        random_seed: int | None = None,
        reset_broad_belief_after_failures: int | None = None,
        broad_reset_prior_fraction: float = 0.2,
    ):
        super().__init__()

        self.env = env
        self.action_mapper = FactoredOTActionMapper(config=self.env.config)
        self.action_space = self.action_mapper.action_space()

        self.belief_aggregator = FactoredOTBeliefAggregator(
            hosts=tuple(self.env.config.hosts),
            processes=tuple(self.env.config.processes),
            host_state_order=tuple(HostState),
            process_state_order=tuple(ProcessState),
            strategy_order=tuple(self.env.strategy_names),
            attacker_action_type_order=tuple(AttackerActionType),
            attacker_target_host_order=(None, "all", *tuple(self.env.config.hosts)),
            attacker_target_process_order=(None, *tuple(self.env.config.processes)),
        )

        observation_size = self.belief_aggregator.output_size()
        self.observation_space = spaces.Box(
            low=0.0,
            high=1.0,
            shape=(observation_size,),
            dtype=np.float32,
        )

        self.filter = _FactoredOTParticleFilter(
            env=self.env,
            filter_observation_model=filter_observation_model,
            num_particles=num_particles,
            resample_threshold_ratio=resample_threshold_ratio,
            random_seed=random_seed,
            reset_broad_belief_after_failures=reset_broad_belief_after_failures,
            broad_reset_prior_fraction=broad_reset_prior_fraction,
        )

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        observation, info = self.env.reset()
        self.filter.reset(initial_observation=observation)
        belief_vector = self.filter.belief_vector(
            aggregator=self.belief_aggregator,
        )
        return belief_vector, info

    def step(self, gym_action):
        defender_action = self.action_mapper.from_gym(gym_action)
        observation, reward, terminated, truncated, info = self.env.step(defender_action)
        self.filter.update(
            defender_action=defender_action,
            observation=observation,
        )

        belief_vector = self.filter.belief_vector(
            aggregator=self.belief_aggregator,
        )

        info = dict(info)
        info["belief_effective_sample_size"] = self.filter.effective_sample_size()
        info["belief_num_particles"] = self.filter.num_particles
        info["belief_update_mode"] = self.filter.last_update_mode
        info["belief_zero_likelihood_failures"] = (
            self.filter.consecutive_zero_likelihood_failures
        )
        return belief_vector, reward, terminated, truncated, info

    def render(self):
        if hasattr(self.env, "print_state_table"):
            self.env.print_state_table()

        print()

        if hasattr(self.env, "print_observation_table"):
            self.env.print_observation_table()

    def close(self):
        pass
