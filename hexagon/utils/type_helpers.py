import inspect
from typing import Type, get_type_hints
from hexagon.core.request import GenericRequest


def _infer_types_from_usecase(use_case_class: Type) -> tuple:
    """Infere tipos do método execute do use case"""
    
    execute_method = getattr(use_case_class, 'execute', None)
    if not execute_method:
        raise ValueError(f"Use case {use_case_class} must have execute method")
    
    type_hints = get_type_hints(execute_method)
    
    # Assumir: execute(self, command: CommandType) -> ResultType
    params = list(inspect.signature(execute_method).parameters.items())
    
    command_type = None
    result_type = None
    
    # Pegar command type (segundo parâmetro, depois de self)
    if len(params) >= 2:
        command_param = params[1][0]  # Nome do parâmetro
        command_type = type_hints.get(command_param)
    
    # Pegar result type
    result_type = type_hints.get('return')
    
    # Request type por convenção (Command -> Request)
    request_type = None
    if command_type and hasattr(command_type, '__name__'):
        request_name = command_type.__name__.replace('Command', 'Request').replace('Query', 'Request')
        # Tentar encontrar no módulo atual
        current_module = inspect.getmodule(use_case_class)
        if hasattr(current_module, request_name):
            request_type = getattr(current_module, request_name)
    
    return request_type or GenericRequest, command_type, result_type
