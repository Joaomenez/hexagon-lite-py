from typing import Any, Dict, Type
from hexagon.core.converter import AutoCommandConverter
from hexagon.core.exceptions import ValidationError
from hexagon.core.interfaces import IUseCaseExecutor, InboundAdapter
from hexagon.core.response import GenericResponse
from hexagon.di.container import DIContainer


class LambdaAdapter(InboundAdapter):
    """Adapter built-in para Lambda API Gateway"""
    
    @staticmethod
    def handle(event: Dict[str, Any], context: Any, use_case_class: Type[IUseCaseExecutor]) -> Dict[str, Any]:
        """Handle genérico com DI automática"""
        
        try:
            # Descobrir tipos do use case
            request_type, command_type, result_type = LambdaAdapter._discover_types(use_case_class)
            
            # Parse request
            request = request_type.from_event(event)
            request.validate()
            
            # Converte para command
            command = AutoCommandConverter.convert(request, command_type)
            
            # Cria use case com dependency injection
            config = getattr(use_case_class, '_inbound_config', {})
            if config.get('auto_wire', True):
                use_case_instance = DIContainer.auto_wire(use_case_class)
            else:
                use_case_instance = use_case_class()
            
            # Executa use case
            result = use_case_instance.execute(command)
            
            # Build response
            response = GenericResponse(data=result)
            return response.to_lambda_response()
            
        except ValidationError as e:
            error_response = GenericResponse(data=None, success=False, message=str(e))
            return error_response.to_lambda_response(400)
        except Exception as e:
            error_response = GenericResponse(data=None, success=False, message=f"Internal error: {str(e)}")
            return error_response.to_lambda_response(500)
    
    @staticmethod
    def get_adapter_type() -> str:
        return "lambda"
    
    @staticmethod
    def _discover_types(use_case_class: Type) -> tuple:
        """Descobre tipos do decorator fired_from_inbound"""
        
        if hasattr(use_case_class, '_inbound_config'):
            config = use_case_class._inbound_config
            return config['request_type'], config['command_type'], config['result_type']
        
        raise ValueError(f"Could not discover types for {use_case_class}")
