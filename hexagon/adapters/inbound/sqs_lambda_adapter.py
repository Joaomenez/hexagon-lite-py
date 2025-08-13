from typing import Any, Dict, Type
from hexagon.adapters.inbound.lambda_adapter import LambdaAdapter
from hexagon.core.interfaces import IUseCaseExecutor


class SQSLambdaInboundAdapter:
    """Adapter genérico para SQS"""
    
    @staticmethod
    def handle(event: Dict[str, Any], context: Any, use_case_class: Type[IUseCaseExecutor]) -> Dict[str, Any]:
        """Handle SQS messages"""
        
        records = event.get('Records', [])
        processed = 0
        failed = 0
        batch_failures = []
        
        for record in records:
            try:
                # Parse message como se fosse request
                message_event = {'body': record['body'], 'httpMethod': 'POST'}
                
                # Usar mesmo fluxo do Lambda adapter
                result = LambdaAdapter.handle(message_event, context, use_case_class)
                
                if result['statusCode'] == 200:
                    processed += 1
                else:
                    failed += 1
                    batch_failures.append({'itemIdentifier': record['messageId']})
                    
            except Exception as e:
                failed += 1
                batch_failures.append({'itemIdentifier': record['messageId']})
        
        return {
            'batchItemFailures': batch_failures,
            'processed': processed,
            'failed': failed
        }
