from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime
from langchain_core.prompts import PromptTemplate

from app.entities.metric_info import MetricInfo
from app.prompt.prompt_loader import load_prompt
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from app.core.log import logger


async def recall_metric(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type":"progress","step":"召回指标信息","status":"running"})

    try:
        query = state["query"]
        keywords = state["keywords"]
        embedding_client = runtime.context["embedding_client"]
        metric_qdrant_repository = runtime.context["metric_qdrant_repository"]

        #借助大模型扩展关键词
        prompt = PromptTemplate(template=load_prompt("extend_keywords_for_metric_recall"),input_variables=['query'])
        output_parser = JsonOutputParser()
        chain = prompt | llm | StrOutputParser() | (lambda text: text.replace("\u200b", "").replace("\ufeff", "")) | output_parser

        result = await chain.ainvoke({"query":query})

        keywords = set(result + keywords)

        #根据关键词检索指标信息
        metric_info_map:dict[str,MetricInfo] = {}
        for keyword in keywords:
            #对keyword进行向量化embedding
            embedding = await embedding_client.aembed_query(keyword)
            current_metric_infos:list[MetricInfo] = await metric_qdrant_repository.search(embedding)
            for metric_info in current_metric_infos:
                if metric_info.id not in metric_info_map:
                    metric_info_map[metric_info.id] = metric_info
        retrieved_metric_infos:list[MetricInfo] = list(metric_info_map.values())

        writer({"type":"progress","step":"召回指标信息","status":"success"})
        logger.info(f"召回指标信息成功: {list(metric_info_map.keys())}")
        return {"retrieved_metric_infos":retrieved_metric_infos}
    except Exception as e:
        logger.error(f"召回指标信息失败: {e}")
        writer({"type":"progress","step":"召回指标信息","status":"error"})
        raise