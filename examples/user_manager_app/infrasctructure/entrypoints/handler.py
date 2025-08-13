# Setup de dependências
from typing import Any
from examples.user_manager_app.domain.ports.output_ports.user_repository import UserRepository
from examples.user_manager_app.infrasctructure.adapters.outbound.dynamo_user_repository import MockUserRepository
from hexagon.di.container import DIContainer
from hexagon.discovery.app import App


def setup_dependencies():
    """Configura todas as dependências"""
    DIContainer.register(UserRepository, MockUserRepository)

# Entrypoint ultra-simples
def lambda_handler(event: dict, context: Any) -> dict:
    """Entrypoint"""
    
    # Setup dependencies
    setup_dependencies()
    
    # Execute app
    return App.run("lambda", event, context)
