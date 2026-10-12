import asyncio

from langgraph.constants import END, START
from langgraph.graph import StateGraph

from data_agent.app.agent.context import DataAgentContext
from data_agent.app.agent.nodes.add_extra_context import add_extra_context
from data_agent.app.agent.nodes.correct_sql import correct_sql
from data_agent.app.agent.nodes.execute_sql import execute_sql
from data_agent.app.agent.nodes.extract_keywords import extract_keywords
from data_agent.app.agent.nodes.filter_metric import filter_metric
from data_agent.app.agent.nodes.filter_table import filter_table
from data_agent.app.agent.nodes.generate_sql import generate_sql
from data_agent.app.agent.nodes.merge_retrieved_info import merge_retrieved_info
from data_agent.app.agent.nodes.recall_column import recall_column
from data_agent.app.agent.nodes.recall_metric import recall_metric
from data_agent.app.agent.nodes.recall_value import recall_value
from data_agent.app.agent.nodes.validate_sql import validate_sql
from data_agent.app.agent.state import DataAgentState
from data_agent.app.clients.embedding_client_manager import embedding_client_manager
from data_agent.app.clients.es_client_manager import es_client_manager
from data_agent.app.clients.mysql_client_manager import (
    dw_mysql_client_manager,
    meta_mysql_client_manager,
)
from data_agent.app.clients.qdrant_client_manager import qdrant_client_manger
from data_agent.app.repositories.es.value_es_repository import ValueInfoRepository
from data_agent.app.repositories.mysql.dw_mysql_repository import DwMySQLRepository
from data_agent.app.repositories.mysql.meta_mysql_repository import MetaMySQLRepository
from data_agent.app.repositories.qdrant.column_qdrant_repository import (
    ColumnQdrantRepository,
)
from data_agent.app.repositories.qdrant.metric_qdrant_repository import (
    MetricQdrantRepository,
)

# 1.创建图构建器对象，state_schema：节点读写，context_schema：节点只读
graph_builder = StateGraph(state_schema=DataAgentState, context_schema=DataAgentContext)
# 2.新增节点
graph_builder.add_node("extract_keywords", extract_keywords)
graph_builder.add_node("recall_column", recall_column)
graph_builder.add_node("recall_metric", recall_metric)
graph_builder.add_node("recall_value", recall_value)
graph_builder.add_node("merge_retrieved_info", merge_retrieved_info)
graph_builder.add_node("filter_table", filter_table)
graph_builder.add_node("filter_metric", filter_metric)
graph_builder.add_node("add_extra_context", add_extra_context)
graph_builder.add_node("generate_sql", generate_sql)
graph_builder.add_node("validate_sql", validate_sql)
graph_builder.add_node("correct_sql", correct_sql)
graph_builder.add_node("execute_sql", execute_sql)
# 3.新增边
graph_builder.add_edge(START, "extract_keywords")
graph_builder.add_edge("extract_keywords", "recall_column")
graph_builder.add_edge("extract_keywords", "recall_metric")
graph_builder.add_edge("extract_keywords", "recall_value")
graph_builder.add_edge("recall_column", "merge_retrieved_info")
graph_builder.add_edge("recall_metric", "merge_retrieved_info")
graph_builder.add_edge("recall_value", "merge_retrieved_info")
graph_builder.add_edge("merge_retrieved_info", "filter_table")
graph_builder.add_edge("merge_retrieved_info", "filter_metric")
graph_builder.add_edge("filter_table", "add_extra_context")
graph_builder.add_edge("filter_metric", "add_extra_context")
graph_builder.add_edge("add_extra_context", "generate_sql")
graph_builder.add_edge("generate_sql", "validate_sql")
# 新增条件边，条件是state中error，error有值则去修复SQL节点，反之则执行SQL节点
graph_builder.add_conditional_edges(
    "validate_sql",
    lambda state: "execute_sql" if state["error"] is None else "correct_sql",
    {"execute_sql": "execute_sql", "correct_sql": "correct_sql"},
)
graph_builder.add_edge("correct_sql", "validate_sql")
graph_builder.add_edge("execute_sql", END)
# 4.编译图
graph = graph_builder.compile()
if __name__ == "__main__":
    # 测试
    # print(graph.get_graph().draw_mermaid())

    # 1.异步调用
    async def test_graph():
        # 1.创建状态
        state = DataAgentState(query="2025年2月各品类的订单金额排名")
        # 2.创建上下文对象
        # 1>执行客户端初始化操作。todo：改为FastAPI生命周期管理
        dw_mysql_client_manager.init()
        meta_mysql_client_manager.init()
        embedding_client_manager.init()
        es_client_manager.init()
        qdrant_client_manger.init()
        # 2>创建持久层对象。todo：使用FastAPI依赖注入
        async with (
            dw_mysql_client_manager.session_factory() as dw_session,
            meta_mysql_client_manager.session_factory() as meta_session,
        ):
            context = DataAgentContext(
                dw_mysql_repository=DwMySQLRepository(dw_session),
                meta_mysql_repository=MetaMySQLRepository(meta_session),
                embedding_client=embedding_client_manager.client,
                value_info_repository=ValueInfoRepository(es_client_manager.client),
                column_qdrant_repository=ColumnQdrantRepository(
                    qdrant_client_manger.client
                ),
                metric_qdrant_repository=MetricQdrantRepository(
                    qdrant_client_manger.client
                ),
            )
            # result = await graph.ainvoke(input=state, context=context)
            # 3.调用Graph普通调用invoke/ainvoke一次性将所有状态输出
            # print(result)
            # 4.调用Graph流式调用，逐个状态输出，流模式默认是values：每个步骤输出完整state；updates：每个步骤输出更新部分；custom：自定义输出
            async for chunk in graph.astream(
                input=state, context=context, stream_mode="custom"
            ):
                # todo：通过SSE协议实时返回给客户端
                print(chunk)
        # 5.关闭客户端。todo：改为FastAPI生命周期管理
        await dw_mysql_client_manager.close()
        await meta_mysql_client_manager.close()
        await es_client_manager.close()
        await qdrant_client_manger.close()

    asyncio.run(test_graph())
