from dataclasses import dataclass
from datetime import datetime

from hexagon.adapters.outbound.producer import SQSProducer
from hexagon.adapters.outbound.sqs_producer.exceptions import SQSProducerException
from hexagon.adapters.outbound.sqs_producer.sqs_config import SQSConfig
    
@dataclass
class MeuDataClass:
    id: int
    nome: str
    timestamp: datetime
    ativo: bool

# Configuração
config = SQSConfig(
    queue_url="https://sqs.sa-east-1.amazonaws.com/123456789012/minha-fila",
    region_name="us-east-1"
)

# Criação do producer
producer = SQSProducer[MeuDataClass](config)

# Objeto a ser enviado
meu_objeto = MeuDataClass(
    id=1,
    nome="Teste",
    timestamp=datetime.now(),
    ativo=True
)

# Envio da mensagem
try:
    message_id = producer.send(meu_objeto)
    print(f"Mensagem enviada! ID: {message_id}")
except SQSProducerException as e:
    print(f"Erro ao enviar mensagem: {e}")
