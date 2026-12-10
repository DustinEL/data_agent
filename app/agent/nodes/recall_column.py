from app.agent.state import DataAgentState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime
from langchain_core.prompts import PromptTemplate
from app.entities.column_info import ColumnInfo
from app.prompt.prompt_loader import load_prompt
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from app.agent.llm import llm
from app.core.log import logger


async def recall_column(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type":"progress","step":"召回列信息","status":"running"})

    try:
        keywords = state["keywords"]
        query = state["query"]
        column_qdrant_repository = runtime.context["column_qdrant_repository"]
        embedding_client = runtime.context["embedding_client"]

        #借助大模型扩展关键词
        prompt = PromptTemplate(template=load_prompt("extend_keywords_for_column_recall"),input_variables=['query'])
        output_parser = JsonOutputParser()
        chain = prompt | llm | StrOutputParser() | (lambda text: text.replace("\u200b", "").replace("\ufeff", "")) | output_parser

        result = await chain.ainvoke({"query":query})

        keywords = set(result + keywords)

        #从Qdrant中检索字段信息
        column_info_map:dict[str,ColumnInfo] = {}
        for keyword in keywords:
            #对keyword进行向量化embedding
            embedding = await embedding_client.aembed_query(keyword)
            current_column_infos:list[ColumnInfo] = await column_qdrant_repository.search(embedding)
            for column_info in current_column_infos:
                if column_info.id not in column_info_map:
                    column_info_map[column_info.id] = column_info
        retrieved_column_infos:list[ColumnInfo] = list(column_info_map.values())

        writer({"type":"progress","step":"召回列信息","status":"success"})
        logger.info(f"召回列信息成功: {list(column_info_map.keys())}")
        return {"retrieved_column_infos":retrieved_column_infos}
    except Exception as e:
        logger.error(f"召回列信息失败: {e}")
        writer({"type":"progress","step":"召回列信息","status":"error"})
        raise