"""
CLI tool for generating boilerplate code
"""
import click
import os
from pathlib import Path

@click.group()
def main():
    """Hexagonal Lambda Framework CLI"""
    pass

@main.command()
@click.argument('name')
@click.option('--adapter', default='lambda', help='Adapter type (lambda/sqs)')
def generate_usecase(name, adapter):
    """Generate a new use case with boilerplate"""
    
    use_case_template = f'''
from hexlambda import fired_from_inbound, IUseCaseExecutor, GenericRequest
from dataclasses import dataclass
from typing import Optional

@dataclass
class {name}Request(GenericRequest):
    # Add your request fields here
    pass

@dataclass(frozen=True)
class {name}Command:
    # Add your command fields here
    pass

@dataclass
class {name}Result:
    # Add your result fields here
    pass

@fired_from_inbound("{adapter}", {name}Request, {name}Command, {name}Result)
class {name}UseCase(IUseCaseExecutor):
    def __init__(self):
        # Inject your dependencies here
        pass
    
    def execute(self, command: {name}Command) -> {name}Result:
        # Implement your business logic here
        pass
'''
    
    filename = f"{name.lower()}_use_case.py"
    with open(filename, 'w') as f:
        f.write(use_case_template.strip())
    
    click.echo(f"Generated {filename}")

@main.command()
def init():
    """Initialize a new hexagonal lambda project"""
    
    files_to_create = {
        'lambda_function.py': LAMBDA_TEMPLATE,
        'use_cases.py': USE_CASES_TEMPLATE, 
        'dependencies.py': DEPENDENCIES_TEMPLATE,
        'requirements.txt': 'hexagonal-lambda-framework>=1.0.0\n'
    }
    
    for filename, content in files_to_create.items():
        if not os.path.exists(filename):
            with open(filename, 'w') as f:
                f.write(content)
            click.echo(f"Created {filename}")
        else:
            click.echo(f"Skipped {filename} (already exists)")

if __name__ == '__main__':
    main()