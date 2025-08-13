from abc import ABC, abstractmethod
from typing import Any, Protocol


class MessageSerializer(ABC):
    """Interface para serialização de mensagens"""
    
    @abstractmethod
    def serialize(self, obj: Any) -> str:
        pass

class Serializable(Protocol):
    """Protocol para objetos que podem ser serializados para JSON"""
    pass
