from examples.user_manager_app.application.commands.create_user_command import CreateUserCommand
from examples.user_manager_app.application.events.user_created_event import UserCreatedEvent
from examples.user_manager_app.application.results.user_created_result import UserCreatedResult
from examples.user_manager_app.domain.ports.output_ports.user_repository import UserRepository
from examples.user_manager_app.infrasctructure.data.create_user_request import CreateUserRequest
from hexagon.adapters.inbound.lambda_adapter import LambdaAdapter
from hexagon.adapters.outbound.sqs_producer.producer import SQSProducer
from hexagon.core.interfaces import IUseCaseExecutor
from hexagon.decorators.inbound import fired_from_inbound


@fired_from_inbound(
    adapter_config =LambdaAdapter,
    request_type = CreateUserRequest,
    command_type = CreateUserCommand,
    result_type = UserCreatedResult,
    auto_wire = True)
class CreateUserUseCase(IUseCaseExecutor):
    def __init__(self, 
                user_repository: UserRepository,
                producer: SQSProducer[UserCreatedEvent],
                ):
        self._user_repository = user_repository
        self.producer = producer
    
    def execute(self, command: CreateUserCommand) -> UserCreatedResult:
        user_id = self._user_repository.save({
            "name": command.name,
            "email": command.email,
            "department": command.department
        })

        self.producer.send(UserCreatedEvent(user_id=user_id))
        return UserCreatedResult(user_id=user_id, message="User created successfully")
