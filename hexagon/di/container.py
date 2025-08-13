from typing import Any, Dict, Type, get_type_hints


class DIContainer:
    """Container de Dependency Injection"""
    
    _instances: Dict[Type, Any] = {}
    _factories: Dict[Type, callable] = {}
    _singletons: Dict[Type, Any] = {}
    
    @classmethod
    def register(cls, interface: Type, implementation: Any = None, factory: callable = None, singleton: bool = True):
        """Registra dependência no container"""
        if factory:
            cls._factories[interface] = factory
        else:
            cls._instances[interface] = implementation
        
        if singleton:
            cls._singletons[interface] = None
    
    @classmethod
    def get(cls, interface: Type) -> Any:
        """Resolve dependência do container"""
        
        # Verificar se é singleton já criado
        if interface in cls._singletons and cls._singletons[interface] is not None:
            return cls._singletons[interface]
        
        # Usar factory se disponível
        if interface in cls._factories:
            instance = cls._factories[interface]()
            if interface in cls._singletons:
                cls._singletons[interface] = instance
            return instance
        
        # Usar instância registrada
        if interface in cls._instances:
            instance = cls._instances[interface]
            if hasattr(instance, '__call__') and not hasattr(instance, '__dict__'):
                # É uma classe, instanciar
                instance = instance()
            
            if interface in cls._singletons:
                cls._singletons[interface] = instance
            return instance
        
        raise ValueError(f"No registration found for {interface}")
    
    @classmethod
    def auto_wire(cls, target_class: Type) -> Any:
        """Injeta dependências automaticamente baseado no construtor"""
        
        # Obter type hints do construtor
        init_method = getattr(target_class, '__init__', None)
        if not init_method:
            return target_class()
        
        type_hints = get_type_hints(init_method)
        
        # Resolver dependências
        kwargs = {}
        for param_name, param_type in type_hints.items():
            if param_name == 'return':  # Skip return type hint
                continue
                
            try:
                dependency = cls.get(param_type)
                kwargs[param_name] = dependency
            except ValueError:
                # Dependência não registrada, ignorar (pode ter valor padrão)
                pass
        
        return target_class(**kwargs)
    
    @classmethod
    def clear(cls):
        """Limpa container (útil para testes)"""
        cls._instances.clear()
        cls._factories.clear()
        cls._singletons.clear()
