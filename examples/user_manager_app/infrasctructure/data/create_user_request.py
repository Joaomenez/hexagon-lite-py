from dataclasses import dataclass
from typing import Optional

from hexagon.core.request import GenericRequest


@dataclass
class CreateUserRequest(GenericRequest):
    name: str
    email: str
    department: Optional[str] = None
