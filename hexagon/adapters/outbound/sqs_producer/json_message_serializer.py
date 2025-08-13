from dataclasses import asdict, is_dataclass
from datetime import datetime
import json
from typing import Any

from hexagon.core.interfaces import MessageSerializer


class JSONMessageSerializer(MessageSerializer):
    """Serializer padrão usando JSON"""
    
    def serialize(self, obj: Any) -> str:
        if is_dataclass(obj):
            return json.dumps(asdict(obj), default=self._json_serializer, ensure_ascii=False)
        elif hasattr(obj, '__dict__'):
            return json.dumps(obj.__dict__, default=self._json_serializer, ensure_ascii=False)
        else:
            return json.dumps(obj, default=self._json_serializer, ensure_ascii=False)
    
    def _json_serializer(self, obj):
        """Serializer personalizado para tipos especiais"""
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif hasattr(obj, '__dict__'):
            return obj.__dict__
        raise TypeError(f"Objeto do tipo {type(obj)} não é serializável em JSON")
