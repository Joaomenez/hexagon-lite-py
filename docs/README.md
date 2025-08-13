# Hexagonal Framework

## Features

## Quick Start

### Installation


```bash
pip install hexagonal-framework
```

# Exemplos


## Exemplo basico

```python
from hexlambda import fired_from_inbound, IUseCaseExecutor, App

@fired_from_inbound(LambdaAdapter)
class HelloUseCase(IUseCaseExecutor):
    def execute(self, command) -> dict:
        return {"message": "Hello World!"}

def lambda_handler(event, context):
    return App.run(LambdaAdapter, event, context)
```


## Exemplo com Flask

```python
app = create_flask_app()

# Múltiplos use cases registrados
@fired_from_inbound(FlaskAdapter, ...)
class CreateUserUseCase(IUseCaseExecutor): pass

@fired_from_inbound(FlaskAdapter, ...)  
class GetUserUseCase(IUseCaseExecutor): pass

@fired_from_inbound(FlaskAdapter, ...)
class SearchUsersUseCase(IUseCaseExecutor): pass



# Framework mapeia automaticamente:
POST /users        → CreateUserUseCase
GET /users/123     → GetUserUseCase  
GET /users/search  → SearchUsersUseCase
DELETE /users/123  → DeleteUserUseCase


### Parsing inteligente 
# GET /users/123
# Framework extrai automaticamente: user_id = "123"

# POST /users com JSON body
# Framework usa JSON + path parameters

# GET /users/search?query=joão&limit=10  
# Framework usa query parameters



### Fluxo completo

POST /users
{"name": "João", "email": "joao@email.com"}

# Framework Processa:
# URL Discovery: /users → createuser → CreateUserUseCase
# Type Discovery: CreateUserRequest, CreateUserCommand, UserCreatedResult
# Parse Request: JSON body → CreateUserRequest object
# Auto Convert: CreateUserRequest → CreateUserCommand
# DI: Injeta UserRepository, EmailService no use case
# Execute: Roda lógica de negócio
# Response: UserCreatedResult → JSON response
```


## Reutilizacao de useCases

```python

# MESMO use case funciona em Lambda E Flask
@fired_from_inbound(LambdaAdapter)  # Para serverless
# OU
@fired_from_inbound(FlaskAdapter)   # Para containers
class CreateUserUseCase(IUseCaseExecutor):
    # Mesma lógica de negócio

```


## Exemplo detalhado no diretorio Examples