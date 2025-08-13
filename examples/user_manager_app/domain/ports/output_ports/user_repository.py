from abc import ABC, abstractmethod


class UserRepository(ABC):
    @abstractmethod
    def save(self, user_data: dict) -> str:
        pass
