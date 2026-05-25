import random

from viper_core.estimation.belief.particle import (
    Particle,
)

from .base import BeliefUpdater


class ParticleFilterBeliefUpdater(
    BeliefUpdater
):
    def __init__(
        self,
        simulation_env,
        observation_model,
        particle_count: int,
        resample_threshold_ratio: float = 0.5,
        random_seed: int | None = None,
    ):
        super().__init__(
            simulation_env=simulation_env,
            observation_model=observation_model,
        )
        if particle_count <= 0:
            raise ValueError("particle_count must be positive")
        if not 0.0 < resample_threshold_ratio <= 1.0:
            raise ValueError("resample_threshold_ratio must be in (0, 1]")

        self.particle_count = particle_count
        self.resample_threshold_ratio = resample_threshold_ratio
        self._random = random.Random(random_seed)

        self.particles = []

    def reset(self):
        self.particles = []

        for _ in range(self.particle_count):
            state = (
                self.simulation_env.initial_state_sampler.sample()
            )

            self.particles.append(
                Particle(
                    state=state,
                    weight=1.0 / self.particle_count,
                )
            )

    def update(
        self,
        action,
        observation,
    ):
        updated_particles = []

        for particle in self.particles:
            next_state = (
                self.simulation_env.sample_transition(
                    state=particle.state,
                    action=action,
                )
            )

            observation_probability = self._observation_prob(
                    observation=observation,
                    state=next_state,
                    action=action,
                )
            weight = particle.weight * observation_probability

            updated_particles.append(
                Particle(
                    state=next_state,
                    weight=weight,
                )
            )

        self._normalise_in_place(updated_particles)
        self.particles = updated_particles

        if self.effective_sample_size() < (
            self.resample_threshold_ratio * self.particle_count
        ):
            self.particles = self._systematic_resample(self.particles)

    def get_belief(self):
        return self.particles

    def effective_sample_size(
        self,
    ) -> float:
        denominator = sum(
            particle.weight * particle.weight
            for particle in self.particles
        )
        if denominator <= 0.0:
            return 0.0
        return 1.0 / denominator

    def _normalise_in_place(
        self,
        particles,
    ) -> None:
        total_weight = sum(
            particle.weight
            for particle in particles
        )

        if total_weight <= 0.0:
            uniform_weight = 1.0 / len(particles)
            for particle in particles:
                particle.weight = uniform_weight
            return

        for particle in particles:
            particle.weight /= total_weight

    def _systematic_resample(
        self,
        particles,
    ):
        cumulative = []
        running = 0.0
        for particle in particles:
            running += particle.weight
            cumulative.append(running)
        cumulative[-1] = 1.0

        step = 1.0 / len(particles)
        start = self._random.random() * step
        points = [
            start + idx * step
            for idx in range(len(particles))
        ]

        selected_particles = []
        index = 0
        for point in points:
            while point > cumulative[index]:
                index += 1
            selected_particles.append(particles[index])

        particle_count = len(selected_particles)
        uniform_weight = 1.0 / particle_count
        return [
            Particle(
                state=particle.state,
                weight=uniform_weight,
            )
            for particle in selected_particles
        ]
