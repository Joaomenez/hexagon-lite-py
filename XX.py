# =============================================================================
# DECORATOR-BASED HEXAGONAL FRAMEWORK - ULTRA SIMPLIFICADO
# =============================================================================
# Framework que permite criar centenas de lambdas com apenas decorators
# Mantém todos os princípios da arquitetura hexagonal com zero boilerplate

from abc import ABC, abstractmethod
from typing import TypeVar, Generic, Dict, Any, Type, List, Optional, Union, get_type_hints, get_origin, get_args
from dataclasses import dataclass, field, asdict
from enum import Enum
import json
import logging
import os
import inspect
from datetime import datetime

# =============================================================================
# CORE INTERFACES
# =============================================================================

class IUseCaseExecutor(ABC):
    """Interface base para use cases"""
    
    @abstractmethod
    def execute(self, command: Any) -> Any:
        pass

class ValidationError(Exception):
    """Erro de validação de input"""
    pass

class DomainError(Exception):
    """Erro de domínio (base class)"""
    pass

# =============================================================================
# GENERIC REQUEST COM AUTO-PARSING
# =============================================================================

class GenericRequest:
    """Base class para requests que suporta auto-parsing"""
    
    @classmethod
    def from_event(cls, event: Dict[str, Any]) -> 'GenericRequest':
        """Parse automático de event para request"""
        
        # Para GET - usar query parameters
        if event.get('httpMethod') == 'GET':
            params = event.get('queryStringParameters') or {}
            return cls._from_dict(params)
        
        # Para POST/PUT - usar body
        else:
            body = json.loads(event.get('body', '{}'))
            return cls._from_dict(body)
    
    @classmethod
    def _from_dict(cls, data: Dict[str, Any]) -> 'GenericRequest':
        """Converte dict para instância da classe usando type hints"""
        
        if hasattr(cls, '__dataclass_fields__'):
            # É dataclass - usar field types
            field_types = get_type_hints(cls)
            kwargs = {}
            
            for field_name, field_type in field_types.items():
                if field_name in data:
                    value = data[field_name]
                    kwargs[field_name] = cls._convert_value(value, field_type)
            
            return cls(**kwargs)
        else:
            # Classe regular
            return cls(**data)
    
    @classmethod
    def _convert_value(cls, value: Any, target_type: Type) -> Any:
        """Conversão automática de tipos"""
        
        if value is None:
            return None
        
        # Tipos básicos
        if target_type in (str, int, float, bool):
            if target_type == int and isinstance(value, str):
                return int(value) if value.isdigit() else 0
            elif target_type == bool and isinstance(value, str):
                return value.lower() in ('true', '1', 'yes', 'on')
            else:
                return target_type(value)
        
        # Listas (ex: ?tags=tag1,tag2,tag3)
        if hasattr(target_type, '__origin__') and target_type.__origin__ is list:
            if isinstance(value, str):
                return [item.strip() for item in value.split(',') if item.strip()]
            elif isinstance(value, list):
                return value
        
        return value
    
    def validate(self) -> None:
        """Validação automática baseada em annotations"""
        
        if hasattr(self.__class__, '__dataclass_fields__'):
            for field_name, field in self.__class__.__dataclass_fields__.items():
                # Verificar campos obrigatórios (sem default)
                if (field.default == dataclasses.MISSING and 
                    field.default_factory == dataclasses.MISSING):
                    
                    value = getattr(self, field_name)
                    if value is None or (isinstance(value, str) and not value.strip()):
                        raise ValidationError(f"{field_name} is required")

# =============================================================================
# GENERIC RESPONSE
# =============================================================================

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

# =============================================================================
# AUTO COMMAND CONVERTER
# =============================================================================

class AutoCommandConverter:
    """Utilitário para conversão automática de Request para Command usando reflection"""
    
    @staticmethod
    def convert(request: Any, command_class: Type) -> Any:
        """Converte automaticamente request para command baseado nos atributos"""
        
        # Obter hints de tipo do command
        command_hints = get_type_hints(command_class)
        
        # Obter valores do request
        if hasattr(request, '__dataclass_fields__'):
            request_values = asdict(request)
        elif hasattr(request, '__dict__'):
            request_values = vars(request)
        else:
            raise ValueError(f"Request type {type(request)} not supported for auto conversion")
        
        # Preparar argumentos para o command
        command_args = {}
        
        for field_name, field_type in command_hints.items():
            if field_name in request_values:
                value = request_values[field_name]
                converted_value = AutoCommandConverter._convert_value(value, field_type)
                command_args[field_name] = converted_value
        
        return command_class(**command_args)
    
    @staticmethod
    def _convert_value(value: Any, target_type: Type) -> Any:
        """Converte valor individual para o tipo alvo"""
        
        if value is None:
            return None
        
        # Se já é do tipo correto, retorna direto
        if isinstance(value, target_type):
            return value
        
        # Obter origem do tipo (para generics como List, Optional)
        origin = get_origin(target_type)
        args = get_args(target_type)
        
        # Tratar Optional (Union[X, None])
        if origin is Union and len(args) == 2 and type(None) in args:
            # É Optional[X], pegar o tipo não-None
            actual_type = args[0] if args[1] is type(None) else args[1]
            return AutoCommandConverter._convert_value(value, actual_type)
        
        # Tratar List
        if origin is list and args:
            if isinstance(value, list):
                item_type = args[0]
                return [AutoCommandConverter._convert_value(item, item_type) for item in value]
        
        # Tratar enums
        if inspect.isclass(target_type) and issubclass(target_type, Enum):
            if isinstance(value, str):
                return target_type(value)
        
        # Conversões básicas
        try:
            return target_type(value)
        except (ValueError, TypeError):
            # Se não conseguir converter, retorna o valor original
            return value

# =============================================================================
# DEPENDENCY INJECTION CONTAINER
# =============================================================================

class DIContainer:
    """Container de Dependency Injection"""
    
    _instances: Dict[Type, Any] = {}
    _factories: Dict[Type, callable] = {}
    _singletons: Dict[Type, Any] = {}
    
    @classmethod
    def register(cls, interface: Type, implementation: Any = None, factory: callable = None, singleton: bool = True):
        """Registra dependência no container"""
        if factory:
            cls._factories[interface] = factory
        else:
            cls._instances[interface] = implementation
        
        if singleton:
            cls._singletons[interface] = None
    
    @classmethod
    def get(cls, interface: Type) -> Any:
        """Resolve dependência do container"""
        
        # Verificar se é singleton já criado
        if interface in cls._singletons and cls._singletons[interface] is not None:
            return cls._singletons[interface]
        
        # Usar factory se disponível
        if interface in cls._factories:
            instance = cls._factories[interface]()
            if interface in cls._singletons:
                cls._singletons[interface] = instance
            return instance
        
        # Usar instância registrada
        if interface in cls._instances:
            instance = cls._instances[interface]
            if hasattr(instance, '__call__') and not hasattr(instance, '__dict__'):
                # É uma classe, instanciar
                instance = instance()
            
            if interface in cls._singletons:
                cls._singletons[interface] = instance
            return instance
        
        raise ValueError(f"No registration found for {interface}")
    
    @classmethod
    def auto_wire(cls, target_class: Type) -> Any:
        """Injeta dependências automaticamente baseado no construtor"""
        
        # Obter type hints do construtor
        init_method = getattr(target_class, '__init__', None)
        if not init_method:
            return target_class()
        
        type_hints = get_type_hints(init_method)
        
        # Resolver dependências
        kwargs = {}
        for param_name, param_type in type_hints.items():
            if param_name == 'return':  # Skip return type hint
                continue
                
            try:
                dependency = cls.get(param_type)
                kwargs[param_name] = dependency
            except ValueError:
                # Dependência não registrada, ignorar (pode ter valor padrão)
                pass
        
        return target_class(**kwargs)
    
    @classmethod
    def clear(cls):
        """Limpa container (útil para testes)"""
        cls._instances.clear()
        cls._factories.clear()
        cls._singletons.clear()

# =============================================================================
# DECORATOR PARA CONFIGURAR INBOUND ADAPTERS
# =============================================================================

def fired_from_inbound(
    adapter_config: str,
    request_type: Type = None,
    command_type: Type = None,
    result_type: Type = None,
    auto_wire: bool = True
):
    """
    Decorator que configura use case para ser executado por inbound adapter
    
    Args:
        adapter_config: Tipo do adapter ("lambda", "sqs", "eventbridge")
        request_type: Tipo do request (opcional, pode ser inferido)
        command_type: Tipo do command (opcional, pode ser inferido) 
        result_type: Tipo do resultado (opcional, pode ser inferido)
        auto_wire: Se deve injetar dependências automaticamente
    """
    
    def decorator(use_case_class: Type[IUseCaseExecutor]):
        
        # Inferir tipos se não fornecidos
        if not all([request_type, command_type, result_type]):
            inferred = _infer_types_from_usecase(use_case_class)
            final_request_type = request_type or inferred[0]
            final_command_type = command_type or inferred[1] 
            final_result_type = result_type or inferred[2]
        else:
            final_request_type = request_type
            final_command_type = command_type
            final_result_type = result_type
        
        # Configurar metadata no use case
        use_case_class._inbound_config = {
            'adapter_config': adapter_config,
            'request_type': final_request_type,
            'command_type': final_command_type,
            'result_type': final_result_type,
            'auto_wire': auto_wire
        }
        
        # Registrar no app discovery
        UseCaseRegistry.register(use_case_class)
        
        return use_case_class
    
    return decorator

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

# =============================================================================
# USE CASE REGISTRY
# =============================================================================

class UseCaseRegistry:
    """Registry que descobre use cases automaticamente"""
    
    _use_cases: Dict[str, Type[IUseCaseExecutor]] = {}
    
    @classmethod
    def register(cls, use_case_class: Type[IUseCaseExecutor]):
        """Registra use case automaticamente"""
        name = use_case_class.__name__.lower().replace('usecase', '')
        cls._use_cases[name] = use_case_class
    
    @classmethod
    def get_by_name(cls, name: str) -> Type[IUseCaseExecutor]:
        """Recupera use case por nome"""
        if name in cls._use_cases:
            return cls._use_cases[name]
        raise ValueError(f"Use case '{name}' not found")
    
    @classmethod
    def get_by_adapter_type(cls, adapter_type: str) -> List[Type[IUseCaseExecutor]]:
        """Recupera use cases por tipo de adapter"""
        result = []
        for use_case_class in cls._use_cases.values():
            if hasattr(use_case_class, '_inbound_config'):
                config = use_case_class._inbound_config
                if config['adapter_config'] == adapter_type:
                    result.append(use_case_class)
        return result
    
    @classmethod
    def list_all(cls) -> Dict[str, Type[IUseCaseExecutor]]:
        """Lista todos os use cases registrados"""
        return cls._use_cases.copy()

# =============================================================================
# GENERIC ADAPTERS
# =============================================================================

class GenericLambdaInboundAdapter:
    """Adapter genérico para Lambda com dependency injection"""
    
    @staticmethod
    def handle(event: Dict[str, Any], context: Any, use_case_class: Type[IUseCaseExecutor]) -> Dict[str, Any]:
        """Handle genérico com DI automática"""
        
        try:
            # 1. Descobrir tipos do use case
            request_type, command_type, result_type = GenericLambdaInboundAdapter._discover_types(use_case_class)
            
            # 2. Parse request
            request = request_type.from_event(event)
            request.validate()
            
            # 3. Convert to command
            command = AutoCommandConverter.convert(request, command_type)
            
            # 4. Criar use case com dependency injection
            config = getattr(use_case_class, '_inbound_config', {})
            if config.get('auto_wire', True):
                use_case_instance = DIContainer.auto_wire(use_case_class)
            else:
                use_case_instance = use_case_class()
            
            # 5. Execute use case
            result = use_case_instance.execute(command)
            
            # 6. Build response
            response = GenericResponse(data=result)
            return response.to_lambda_response()
            
        except ValidationError as e:
            error_response = GenericResponse(data=None, success=False, message=str(e))
            return error_response.to_lambda_response(400)
        except Exception as e:
            error_response = GenericResponse(data=None, success=False, message=f"Internal error: {str(e)}")
            return error_response.to_lambda_response(500)
    
    @staticmethod
    def _discover_types(use_case_class: Type) -> tuple:
        """Descobre tipos do decorator fired_from_inbound"""
        
        if hasattr(use_case_class, '_inbound_config'):
            config = use_case_class._inbound_config
            return config['request_type'], config['command_type'], config['result_type']
        
        raise ValueError(f"Could not discover types for {use_case_class}")

class GenericSQSInboundAdapter:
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
                result = GenericLambdaInboundAdapter.handle(message_event, context, use_case_class)
                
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

# =============================================================================
# APP DISCOVERY E EXECUÇÃO
# =============================================================================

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

# =============================================================================
# EXEMPLO COMPLETO DE USO
# =============================================================================

# Definir outbound ports (interfaces)
class UserRepository(ABC):
    @abstractmethod
    def find_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        pass
    
    @abstractmethod
    def save(self, user_data: Dict[str, Any]) -> str:
        pass

class EmailService(ABC):
    @abstractmethod
    def send_notification(self, email: str, message: str) -> bool:
        pass

# Implementações (adapters)
class DynamoDBUserRepository(UserRepository):
    def find_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        # Simular busca no DynamoDB
        return {"id": user_id, "name": f"User {user_id}", "email": f"user{user_id}@example.com"}
    
    def save(self, user_data: Dict[str, Any]) -> str:
        # Simular save no DynamoDB
        user_id = f"user_{hash(str(user_data)) % 10000}"
        return user_id

class SESEmailService(EmailService):
    def send_notification(self, email: str, message: str) -> bool:
        # Simular envio via SES
        print(f"Sending email to {email}: {message}")
        return True

# Definir requests, commands e results
@dataclass
class CreateUserRequest(GenericRequest):
    name: str
    email: str
    department: Optional[str] = None

@dataclass(frozen=True)
class CreateUserCommand:
    name: str
    email: str
    department: Optional[str]

@dataclass
class UserCreatedData:
    user_id: str
    name: str
    email: str
    message: str

# Use case com dependency injection automática
@fired_from_inbound("lambda", CreateUserRequest, CreateUserCommand, UserCreatedData)
class CreateUserUseCase(IUseCaseExecutor):
    """Use case que usa outbound ports injetados automaticamente"""
    
    def __init__(
        self, 
        user_repository: UserRepository,
        email_service: EmailService
    ):
        self._user_repository = user_repository
        self._email_service = email_service
    
    def execute(self, command: CreateUserCommand) -> UserCreatedData:
        # 1. Criar usuário
        user_data = {
            "name": command.name,
            "email": command.email,
            "department": command.department,
            "created_at": datetime.utcnow().isoformat()
        }
        
        user_id = self._user_repository.save(user_data)
        
        # 2. Enviar email de boas-vindas
        welcome_message = f"Welcome {command.name}! Your account has been created."
        self._email_service.send_notification(command.email, welcome_message)
        
        return UserCreatedData(
            user_id=user_id,
            name=command.name,
            email=command.email,
            message="User created successfully"
        )

# Setup de dependências
def setup_dependencies():
    """Configura todas as dependências"""
    DIContainer.register(UserRepository, DynamoDBUserRepository, singleton=True)
    DIContainer.register(EmailService, SESEmailService, singleton=True)

# Entrypoint ultra-simples
def lambda_handler(event: dict, context: Any) -> dict:
    """Entrypoint que descobre tudo automaticamente!"""
    
    # Setup dependencies
    setup_dependencies()
    
    # Execute app
    return App.run("lambda", event, context)

def sqs_handler(event: dict, context: Any) -> dict:
    """Entrypoint para SQS"""
    
    setup_dependencies()
    return App.run("sqs", event, context)

# =============================================================================
# RESUMO DO FRAMEWORK
# =============================================================================

"""
FRAMEWORK DECORATOR-BASED PARA ARQUITETURA HEXAGONAL:

CARACTERÍSTICAS:
✅ Zero boilerplate para use cases
✅ Dependency injection automática
✅ Auto-parsing de requests (GET/POST)
✅ Auto-conversion Request → Command
✅ Auto-serialization de responses
✅ Auto-validation baseada em type hints
✅ Auto-discovery de use cases por path
✅ Suporte a Lambda API Gateway e SQS
✅ Arquitetura hexagonal preservada
✅ Type safety completa

USO:
1. Defina use case com decorator:
   @fired_from_inbound("lambda", RequestType, CommandType, ResultType)
   class MyUseCase(IUseCaseExecutor):
       def __init__(self, repo: Repository): ...
       def execute(self, command: Command) -> Result: ...

2. Entrypoint de uma linha:
   def lambda_handler(event, context):
       setup_dependencies()
       return App.run("lambda", event, context)

RESULTADO: Centenas de lambdas com ~10 linhas de código cada!
"""