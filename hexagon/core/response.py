from dataclasses import asdict
import json
from typing import Any


TResult = TypeVar('TResult')

@dataclass
class GenericResponse(Generic[TResult]):
    """Response genérico com metadata"""
    data: TResult
    success: bool = True
    message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_lambda_response(self, status_code: int = 200) -> Dict[str, Any]:
        """Converte para response do Lambda"""
        
        response_body = {
            'success': self.success,
            'data': self._serialize_data(self.data),
            'message': self.message,
            'metadata': self.metadata
        }
        
        return {
            'statusCode': status_code,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type,Authorization',
                'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS'
            },
            'body': json.dumps(response_body, default=str)
        }
    
    def _serialize_data(self, data: Any) -> Any:
        """Serializa data para JSON"""
        if hasattr(data, '__dataclass_fields__'):
            return asdict(data)
        elif isinstance(data, list):
            return [self._serialize_data(item) for item in data]
        elif isinstance(data, dict):
            return {k: self._serialize_data(v) for k, v in data.items()}
        else:
            return data
