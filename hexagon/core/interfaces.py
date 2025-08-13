
from abc import ABC, abstractmethod
from typing import Any, Dict, Type


class IUseCaseExecutor(ABC):
    """Interface base para use cases"""
    
    @abstractmethod
    def execute(self, command: Any) -> Any:
        pass


class InboundAdapter(ABC):
    """Interface base para inbound adapters"""
    
    @staticmethod
    @abstractmethod
    def handle(event: Dict[str, Any], context: Any, use_case_class: Type[IUseCaseExecutor]) -> Dict[str, Any]:
        """Handle event e executa use case"""
        pass
    
    @staticmethod
    @abstractmethod
    def get_adapter_type() -> str:
        """Retorna identificador do tipo de adapter"""
        pass

class MessageSerializer(ABC):
    """Interface para serialização de mensagens"""
    
    @abstractmethod
    def serialize(self, obj: Any) -> str:
        pass
