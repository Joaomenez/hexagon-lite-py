from dataclasses import asdict
from enum import Enum
import inspect
from typing import Any, Type, get_type_hints


class AutoCommandConverter:
    """Utilitário para conversão automática de Request para Command usando reflection"""
    
    @staticmethod
    def convert(request: Any, command_class: Type) -> Any:
        """Converte automaticamente request para command baseado nos atributos"""
        
        # Obter hints de tipo do command
        command_hints = get_type_hints(command_class)
        
        # Obter valores do request
        if hasattr(request, '__dataclass_fields__'):
            request_values = asdict(request)
        elif hasattr(request, '__dict__'):
            request_values = vars(request)
        else:
            raise ValueError(f"Request type {type(request)} not supported for auto conversion")
        
        # Preparar argumentos para o command
        command_args = {}
        
        for field_name, field_type in command_hints.items():
            if field_name in request_values:
                value = request_values[field_name]
                converted_value = AutoCommandConverter._convert_value(value, field_type)
                command_args[field_name] = converted_value
        
        return command_class(**command_args)
    
    @staticmethod
    def _convert_value(value: Any, target_type: Type) -> Any:
        """Converte valor individual para o tipo alvo"""
        
        if value is None:
            return None
        
        # Se já é do tipo correto, retorna direto
        if isinstance(value, target_type):
            return value
        
        # Obter origem do tipo (para generics como List, Optional)
        origin = get_origin(target_type)
        args = get_args(target_type)
        
        # Tratar Optional (Union[X, None])
        if origin is Union and len(args) == 2 and type(None) in args:
            # É Optional[X], pegar o tipo não-None
            actual_type = args[0] if args[1] is type(None) else args[1]
            return AutoCommandConverter._convert_value(value, actual_type)
        
        # Tratar List
        if origin is list and args:
            if isinstance(value, list):
                item_type = args[0]
                return [AutoCommandConverter._convert_value(item, item_type) for item in value]
        
        # Tratar enums
        if inspect.isclass(target_type) and issubclass(target_type, Enum):
            if isinstance(value, str):
                return target_type(value)
        
        # Conversões básicas
        try:
            return target_type(value)
        except (ValueError, TypeError):
            # Se não conseguir converter, retorna o valor original
            return value
