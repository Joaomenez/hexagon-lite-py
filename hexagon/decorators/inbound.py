from typing import Type
from hexagon.core.interfaces import IUseCaseExecutor
from hexagon.discovery.registry import UseCaseRegistry
from hexagon.utils.type_helpers import _infer_types_from_usecase


def fired_from_inbound(
    adapter_config: str,
    request_type: Type = None,
    command_type: Type = None,
    result_type: Type = None,
    auto_wire: bool = True
):
    """
    Decorator que configura use case para ser executado por inbound adapter
    
    Args:
        adapter_config: Tipo do adapter ("lambda", "sqs", "eventbridge")
        request_type: Tipo do request (opcional, pode ser inferido)
        command_type: Tipo do command (opcional, pode ser inferido) 
        result_type: Tipo do resultado (opcional, pode ser inferido)
        auto_wire: Se deve injetar dependências automaticamente
    """
    
    def decorator(use_case_class: Type[IUseCaseExecutor]):
        
        # Inferir tipos se não fornecidos
        if not all([request_type, command_type, result_type]):
            inferred = _infer_types_from_usecase(use_case_class)
            final_request_type = request_type or inferred[0]
            final_command_type = command_type or inferred[1] 
            final_result_type = result_type or inferred[2]
        else:
            final_request_type = request_type
            final_command_type = command_type
            final_result_type = result_type
        
        # Configurar metadata no use case
        use_case_class._inbound_config = {
            'adapter_config': adapter_config,
            'request_type': final_request_type,
            'command_type': final_command_type,
            'result_type': final_result_type,
            'auto_wire': auto_wire
        }
        
        # Registrar no app discovery
        UseCaseRegistry.register(use_case_class)
        
        return use_case_class
    
    return decorator
