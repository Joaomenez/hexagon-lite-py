"""
Hexagonal Framework
"""

__version__ = "1.0.0"

# Core interfaces
from .core.interfaces import IUseCaseExecutor
from .core.request import GenericRequest
from .core.response import GenericResponse
from .core.exceptions import ValidationError, DomainError

# Dependency Injection
from .di.container import DIContainer

# Main decorator
from .decorators.inbound import fired_from_inbound

# App runner
from .discovery.app import App

# Convenience imports
from .adapters.lambda_adapter import LambdaAdapter
from .adapters.sqs_lambda_adapter import SQSLambdaInboundAdapter

__all__ = [
    # Core
    'IUseCaseExecutor',
    'GenericRequest', 
    'GenericResponse',
    'ValidationError',
    'DomainError',
    
    # DI
    'DIContainer',
    
    # Decorators
    'fired_from_inbound',
    
    # App
    'App',
    
    # Adapters (advanced usage)
    'LambdaAdapter',
    'SQSLambdaInboundAdapter'
]