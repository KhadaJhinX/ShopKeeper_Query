from typing import TypedDict

from langchain_huggingface import HuggingFaceEndpointEmbeddings

from data_agent.app.repositories.es.value_es_repository import ValueInfoRepository
from data_agent.app.repositories.mysql.dw_mysql_repository import DwMySQLRepository
from data_agent.app.repositories.mysql.meta_mysql_repository import MetaMySQLRepository
from data_agent.app.repositories.qdrant.column_qdrant_repository import (
    ColumnQdrantRepository,
)
from data_agent.app.repositories.qdrant.metric_qdrant_repository import (
    MetricQdrantRepository,
)


class DataAgentContext(TypedDict):
    """存放节点需要依赖持久层对象等"""

    metric_qdrant_repository: MetricQdrantRepository
    value_info_repository: ValueInfoRepository
    column_qdrant_repository: ColumnQdrantRepository
    embedding_client: HuggingFaceEndpointEmbeddings
    dw_mysql_repository: DwMySQLRepository
    meta_mysql_repository: MetaMySQLRepository
