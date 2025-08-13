from typing import Optional


class SQSConfig:
    """Configuração para o SQS Producer"""
    def __init__(
        self,
        queue_url: str,
        region_name: str = 'us-east-1',
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        message_group_id: Optional[str] = None,  # Para filas FIFO
        delay_seconds: int = 0,
        message_retention_period: int = 1209600  # 14 dias (padrão SQS)
    ):
        self.queue_url = queue_url
        self.region_name = region_name
        self.aws_access_key_id = aws_access_key_id
        self.aws_secret_access_key = aws_secret_access_key
        self.message_group_id = message_group_id
        self.delay_seconds = delay_seconds
        self.message_retention_period = message_retention_period
