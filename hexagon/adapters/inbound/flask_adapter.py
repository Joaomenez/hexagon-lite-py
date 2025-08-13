from typing import Any, Dict, Type
from hexagon.core.converter import AutoCommandConverter
from hexagon.core.exceptions import ValidationError
from hexagon.core.interfaces import IUseCaseExecutor, InboundAdapter
from hexagon.di.container import DIContainer


class FlaskAdapter(InboundAdapter):
    """Adapter universal para Flask - roteia para qualquer use case"""
    
    @staticmethod
    def handle(request_data: Dict[str, Any], context: Any, use_case_class: Type[IUseCaseExecutor]) -> Dict[str, Any]:
        """Handle universal que funciona com qualquer use case"""
        
        try:
            # Descobrir tipos do use case
            request_type, command_type, result_type = FlaskAdapter._discover_types(use_case_class)
            
            # Parse Flask request baseado no tipo esperado
            request = request_type.from_flask_request(request_data)
            request.validate()
            
            # Convert to command
            command = AutoCommandConverter.convert(request, command_type)
            
            # Criar use case com dependency injection
            config = getattr(use_case_class, '_inbound_config', {})
            if config.get('auto_wire', True):
                use_case_instance = DIContainer.auto_wire(use_case_class)
            else:
                use_case_instance = use_case_class()
            
            # Execute use case
            result = use_case_instance.execute(command)
            
            # Return result for Flask
            return {
                'success': True,
                'data': result,
                'status_code': 200
            }
            
        except ValidationError as e:
            return {
                'success': False,
                'error': str(e),
                'status_code': 400
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"Internal error: {str(e)}",
                'status_code': 500
            }
    
    @staticmethod
    def get_adapter_type() -> str:
        return "flask"
    
    @staticmethod
    def _discover_types(use_case_class: Type) -> tuple:
        """Descobre tipos do decorator fired_from_inbound"""
        
        if hasattr(use_case_class, '_inbound_config'):
            config = use_case_class._inbound_config
            return config['request_type'], config['command_type'], config['result_type']
        
        raise ValueError(f"Could not discover types for {use_case_class}")
