from typing import Generic
from typing import TypeVar, Generic, Any, Dict, Optional
import json
import boto3
from abc import ABC, abstractmethod
from dataclasses import asdict, is_dataclass
from datetime import datetime
import uuid
import logging
from botocore.exceptions import ClientError
from hexagon.adapters.outbound.sqs_producer.exceptions import SQSProducerException
from hexagon.adapters.outbound.sqs_producer.interfaces import MessageSerializer
from hexagon.adapters.outbound.sqs_producer.sqs_config import SQSConfig


# Configuração de logging
logger = logging.getLogger(__name__)

T = TypeVar('T')

class SQSProducer(Generic[T]):
    """
    Producer genérico para AWS SQS com type hints
    
    Exemplo de uso:
        producer = SQSProducer[MeuDataClass](config)
        producer.send(meu_objeto)
    """
    
    def __init__(
        self, 
        config: SQSConfig,
        serializer: MessageSerializer = None
    ):
        self.config = config
        self.serializer = serializer or JSONMessageSerializer()
        self._sqs_client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Inicializa o cliente SQS"""
        try:
            session = boto3.Session(
                aws_access_key_id=self.config.aws_access_key_id,
                aws_secret_access_key=self.config.aws_secret_access_key,
                region_name=self.config.region_name
            )
            self._sqs_client = session.client('sqs')
            
            # Testa a conexão
            self._sqs_client.get_queue_attributes(
                QueueUrl=self.config.queue_url,
                AttributeNames=['QueueArn']
            )
            logger.info(f"Cliente SQS inicializado com sucesso para a fila: {self.config.queue_url}")
            
        except ClientError as e:
            raise SQSProducerException(f"Erro ao conectar com SQS: {e}")
        except Exception as e:
            raise SQSProducerException(f"Erro inesperado ao inicializar SQS client: {e}")
    
    def send(
        self, 
        message: T, 
        message_attributes: Optional[Dict[str, Any]] = None,
        delay_seconds: Optional[int] = None,
        message_deduplication_id: Optional[str] = None
    ) -> str:
        """
        Envia uma mensagem para a fila SQS
        
        Args:
            message: Objeto a ser enviado (deve ser serializável)
            message_attributes: Atributos adicionais da mensagem
            delay_seconds: Atraso em segundos (sobrescreve config padrão)
            message_deduplication_id: ID de deduplicação para filas FIFO
            
        Returns:
            str: Message ID da mensagem enviada
            
        Raises:
            SQSProducerException: Em caso de erro no envio
        """
        try:
            # Serializa a mensagem
            message_body = self.serializer.serialize(message)
            
            # Prepara os parâmetros da mensagem
            send_params = {
                'QueueUrl': self.config.queue_url,
                'MessageBody': message_body,
                'DelaySeconds': delay_seconds or self.config.delay_seconds
            }
            
            # Adiciona atributos de mensagem se fornecidos
            if message_attributes:
                send_params['MessageAttributes'] = self._format_message_attributes(message_attributes)
            
            # Para filas FIFO
            if self.config.queue_url.endswith('.fifo'):
                if self.config.message_group_id:
                    send_params['MessageGroupId'] = self.config.message_group_id
                
                # Gera ID de deduplicação se não fornecido
                if message_deduplication_id:
                    send_params['MessageDeduplicationId'] = message_deduplication_id
                else:
                    send_params['MessageDeduplicationId'] = str(uuid.uuid4())
            
            # Envia a mensagem
            response = self._sqs_client.send_message(**send_params)
            
            message_id = response['MessageId']
            logger.info(f"Mensagem enviada com sucesso. MessageId: {message_id}")
            
            return message_id
            
        except ClientError as e:
            error_msg = f"Erro do AWS SQS ao enviar mensagem: {e}"
            logger.error(error_msg)
            raise SQSProducerException(error_msg)
        except Exception as e:
            error_msg = f"Erro inesperado ao enviar mensagem: {e}"
            logger.error(error_msg)
            raise SQSProducerException(error_msg)
    
    def send_batch(self, messages: list[T], batch_size: int = 10) -> list[str]:
        """
        Envia múltiplas mensagens em lotes
        
        Args:
            messages: Lista de mensagens a serem enviadas
            batch_size: Tamanho do lote (máximo 10 para SQS)
            
        Returns:
            list[str]: Lista de Message IDs das mensagens enviadas
        """
        if batch_size > 10:
            batch_size = 10
            logger.warning("Batch size reduzido para 10 (limite do SQS)")
        
        message_ids = []
        
        for i in range(0, len(messages), batch_size):
            batch = messages[i:i + batch_size]
            batch_ids = self._send_message_batch(batch)
            message_ids.extend(batch_ids)
        
        return message_ids
    
    def _send_message_batch(self, messages: list[T]) -> list[str]:
        """Envia um lote de mensagens"""
        try:
            entries = []
            
            for idx, message in enumerate(messages):
                entry = {
                    'Id': str(idx),
                    'MessageBody': self.serializer.serialize(message),
                    'DelaySeconds': self.config.delay_seconds
                }
                
                # Para filas FIFO
                if self.config.queue_url.endswith('.fifo'):
                    if self.config.message_group_id:
                        entry['MessageGroupId'] = self.config.message_group_id
                    entry['MessageDeduplicationId'] = str(uuid.uuid4())
                
                entries.append(entry)
            
            response = self._sqs_client.send_message_batch(
                QueueUrl=self.config.queue_url,
                Entries=entries
            )
            
            message_ids = [msg['MessageId'] for msg in response.get('Successful', [])]
            
            # Log de erros se houver
            if response.get('Failed'):
                for failed in response['Failed']:
                    logger.error(f"Falha ao enviar mensagem {failed['Id']}: {failed['Message']}")
            
            return message_ids
            
        except Exception as e:
            raise SQSProducerException(f"Erro ao enviar lote de mensagens: {e}")
    
    def _format_message_attributes(self, attributes: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
        """Formata atributos de mensagem para o formato do SQS"""
        formatted_attributes = {}
        
        for key, value in attributes.items():
            if isinstance(value, str):
                formatted_attributes[key] = {
                    'StringValue': value,
                    'DataType': 'String'
                }
            elif isinstance(value, (int, float)):
                formatted_attributes[key] = {
                    'StringValue': str(value),
                    'DataType': 'Number'
                }
            elif isinstance(value, bytes):
                formatted_attributes[key] = {
                    'BinaryValue': value,
                    'DataType': 'Binary'
                }
            else:
                # Converte outros tipos para string
                formatted_attributes[key] = {
                    'StringValue': str(value),
                    'DataType': 'String'
                }
        
        return formatted_attributes