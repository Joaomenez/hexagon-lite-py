from dataclasses import dataclass


@dataclass  
class UserCreatedResult:
    user_id: str
    message: str
