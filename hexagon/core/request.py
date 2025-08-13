import dataclasses
import json
from typing import Any, Dict, Type, get_type_hints
from hexagon.core.interfaces import ValidationError


class GenericRequest:
    """Base class para requests que suporta auto-parsing"""

    @classmethod
    def from_flask_request(cls, request_data: Dict[str, Any]) -> 'GenericRequest':
        """Parse Flask request"""
        
        method = request_data.get('method', 'GET')
        path = request_data.get('path', '')
        
        if method == 'GET':
            # GET: usar query parameters + path parameters
            data = request_data.get('args', {}).copy()
            
            # Extrair path parameters (ex: /users/123 -> user_id=123)
            path_params = cls._extract_path_parameters(path)
            data.update(path_params)
            
            return cls._from_dict(data)
        
        else:
            # POST/PUT/DELETE: JSON primeiro, depois form, depois path params
            data = {}
            
            # Path parameters primeiro
            path_params = cls._extract_path_parameters(path)
            data.update(path_params)
            
            # JSON body (prioridade alta)
            if request_data.get('json'):
                data.update(request_data['json'])
            
            # Form data (fallback)
            elif request_data.get('form'):
                data.update(request_data['form'])
            
            # Query parameters (complemento)
            if request_data.get('args'):
                data.update(request_data['args'])
            
            return cls._from_dict(data)
    
    @classmethod
    def _extract_path_parameters(cls, path: str) -> Dict[str, Any]:
        """Extrai parâmetros do path (ex: /users/123 -> {user_id: '123'})"""
        
        path_parts = path.strip('/').split('/')
        path_params = {}
        
        # Lógica simples para extrair IDs
        # /users/123 -> user_id = 123
        # /users/123/orders/456 -> user_id = 123, order_id = 456
        
        for i, part in enumerate(path_parts):
            # Se é um número ou UUID, provavelmente é um ID
            if part.isdigit() or cls._is_uuid_like(part):
                # Determinar nome do parâmetro baseado na posição
                if i > 0:
                    resource_name = path_parts[i-1].rstrip('s')  # users -> user
                    param_name = f"{resource_name}_id"
                    path_params[param_name] = part
        
        return path_params
    
    @classmethod
    def _is_uuid_like(cls, value: str) -> bool:
        """Verifica se string parece um UUID"""
        return len(value) > 20 and '-' in value
    
    @classmethod
    def from_event(cls, event: Dict[str, Any]) -> 'GenericRequest':
        """Parse automático de event para request"""
        
        # Para GET - usar query parameters
        if event.get('httpMethod') == 'GET':
            params = event.get('queryStringParameters') or {}
            return cls._from_dict(params)
        
        # Para POST/PUT - usar body
        else:
            body = json.loads(event.get('body', '{}'))
            return cls._from_dict(body)
    
    @classmethod
    def _from_dict(cls, data: Dict[str, Any]) -> 'GenericRequest':
        """Converte dict para instância da classe usando type hints"""
        
        if hasattr(cls, '__dataclass_fields__'):
            # É dataclass - usar field types
            field_types = get_type_hints(cls)
            kwargs = {}
            
            for field_name, field_type in field_types.items():
                if field_name in data:
                    value = data[field_name]
                    kwargs[field_name] = cls._convert_value(value, field_type)
            
            return cls(**kwargs)
        else:
            # Classe regular
            return cls(**data)
    
    @classmethod
    def _convert_value(cls, value: Any, target_type: Type) -> Any:
        """Conversão automática de tipos"""
        
        if value is None:
            return None
        
        # Tipos básicos
        if target_type in (str, int, float, bool):
            if target_type == int and isinstance(value, str):
                return int(value) if value.isdigit() else 0
            elif target_type == bool and isinstance(value, str):
                return value.lower() in ('true', '1', 'yes', 'on')
            else:
                return target_type(value)
        
        # Listas (ex: ?tags=tag1,tag2,tag3)
        if hasattr(target_type, '__origin__') and target_type.__origin__ is list:
            if isinstance(value, str):
                return [item.strip() for item in value.split(',') if item.strip()]
            elif isinstance(value, list):
                return value
        
        return value
    
    def validate(self) -> None:
        """Validação automática baseada em annotations"""
        
        if hasattr(self.__class__, '__dataclass_fields__'):
            for field_name, field in self.__class__.__dataclass_fields__.items():
                # Verificar campos obrigatórios (sem default)
                if (field.default == dataclasses.MISSING and 
                    field.default_factory == dataclasses.MISSING):
                    
                    value = getattr(self, field_name)
                    if value is None or (isinstance(value, str) and not value.strip()):
                        raise ValidationError(f"{field_name} is required")
