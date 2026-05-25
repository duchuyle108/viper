from abc import ABC, abstractmethod


class ActionMapper(ABC):
    @abstractmethod
    def action_space(self):
        raise NotImplementedError

    @abstractmethod
    def from_gym(self, gym_action):
        raise NotImplementedError

    @abstractmethod
    def to_gym(self, action):
        raise NotImplementedError


class ObservationMapper(ABC):
    @abstractmethod
    def observation_space(self):
        raise NotImplementedError

    @abstractmethod
    def from_gym(self, gym_observation):
        raise NotImplementedError

    @abstractmethod
    def to_gym(self, observation):
        raise NotImplementedError