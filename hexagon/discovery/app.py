import os
from typing import Any, Dict, Type
from hexagon.adapters.lambda_adapter import GenericLambdaInboundAdapter
from hexagon.adapters.sqs_lambda_adapter import GenericSQSInboundAdapter
from hexagon.core.interfaces import IUseCaseExecutor
from hexagon.discovery.registry import UseCaseRegistry


class App:
    """Aplicação principal com auto-discovery"""
    
    @staticmethod
    def run(adapter_type: str, event: Dict[str, Any], context: Any) -> Dict[str, Any]:
        """
        Executa app com auto-discovery de use cases
        
        Args:
            adapter_type: Tipo do adapter ("lambda", "sqs", etc.)
            event: Event do Lambda
            context: Context do Lambda
        """
        
        # Descobrir use case baseado no path/método
        use_case_class = App._discover_use_case(adapter_type, event)
        
        # Executar com adapter apropriado
        if adapter_type == "lambda":
            return GenericLambdaInboundAdapter.handle(event, context, use_case_class)
        elif adapter_type == "sqs":
            return GenericSQSInboundAdapter.handle(event, context, use_case_class)
        else:
            raise ValueError(f"Unsupported adapter type: {adapter_type}")
    
    @staticmethod
    def _discover_use_case(adapter_type: str, event: Dict[str, Any]) -> Type[IUseCaseExecutor]:
        """Descobre qual use case usar baseado no event"""
        
        # Para Lambda API Gateway - usar path
        if adapter_type == "lambda" and 'path' in event:
            path = event['path'].strip('/')
            
            # Tentar mapear path para use case
            # Ex: /search -> SearchUseCase, /assets/register -> RegisterAssetsUseCase
            use_case_name = path.replace('/', '_').replace('-', '_')
            
            try:
                return UseCaseRegistry.get_by_name(use_case_name)
            except ValueError:
                pass
        
        # Para SQS - usar environment variable ou primeiro use case encontrado
        if adapter_type == "sqs":
            use_case_name = os.getenv('USE_CASE_NAME')
            if use_case_name:
                return UseCaseRegistry.get_by_name(use_case_name.lower())
        
        # Fallback: usar primeiro use case compatível com adapter
        compatible_use_cases = UseCaseRegistry.get_by_adapter_type(adapter_type)
        if compatible_use_cases:
            return compatible_use_cases[0]
        
        raise ValueError(f"No use case found for adapter type: {adapter_type}")
