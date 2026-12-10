import yaml

from app.agent.state import DataAgentState, MetricInfoState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime
from langchain_core.prompts import PromptTemplate
from app.prompt.prompt_loader import load_prompt
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from app.core.log import logger
from app.agent.llm import llm



async def filter_metric(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type":"progress","step":"过滤指标信息","status":"running"})

    try:
        query = state["query"]
        metric_infos:list[MetricInfoState] = state["metric_infos"]

        prompt = PromptTemplate(template=load_prompt("filter_metric_info"),input_variables=['query','metric_infos'])
        output_parser = JsonOutputParser()
        chain = prompt | llm | StrOutputParser() | (lambda text: text.replace("\u200b", "").replace("\ufeff", "")) | output_parser

        result = await chain.ainvoke({"query":query,
                             "metric_infos":yaml.dump(metric_infos,allow_unicode=True,sort_keys=False)})
        
        filtered_metric_infos = [metric_info for metric_info in metric_infos if metric_info["name"] in result]
        logger.info(f"过滤后的指标信息: {[filtered_metric_info["name"] for filtered_metric_info in filtered_metric_infos]}")

        writer({"type":"progress","step":"过滤指标信息","status":"success"})
        logger.info("过滤指标信息成功")
        return {"metric_infos":filtered_metric_infos}
    except Exception as e:
        logger.error(f"过滤指标信息失败: {e}")
        writer({"type":"progress","step":"过滤指标信息","status":"error"})
        raise