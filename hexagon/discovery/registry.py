from typing import Dict, List, Type
from hexagon.core.interfaces import IUseCaseExecutor


class UseCaseRegistry:
    """Registry que descobre use cases automaticamente"""
    
    _use_cases: Dict[str, Type[IUseCaseExecutor]] = {}
    
    @classmethod
    def register(cls, use_case_class: Type[IUseCaseExecutor]):
        """Registra use case automaticamente"""
        name = use_case_class.__name__.lower().replace('usecase', '')
        cls._use_cases[name] = use_case_class
    
    @classmethod
    def get_by_name(cls, name: str) -> Type[IUseCaseExecutor]:
        """Recupera use case por nome"""
        if name in cls._use_cases:
            return cls._use_cases[name]
        raise ValueError(f"Use case '{name}' not found")
    
    @classmethod
    def get_by_adapter_type(cls, adapter_type: str) -> List[Type[IUseCaseExecutor]]:
        """Recupera use cases por tipo de adapter"""
        result = []
        for use_case_class in cls._use_cases.values():
            if hasattr(use_case_class, '_inbound_config'):
                config = use_case_class._inbound_config
                if config['adapter_config'] == adapter_type:
                    result.append(use_case_class)
        return result
    
    @classmethod
    def list_all(cls) -> Dict[str, Type[IUseCaseExecutor]]:
        """Lista todos os use cases registrados"""
        return cls._use_cases.copy()
