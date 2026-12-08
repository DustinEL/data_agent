import yaml

from app.agent.state import DataAgentState, MetricInfoState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime
from langchain_core.prompts import PromptTemplate, load_prompt
from langchain_core.output_parsers import JsonOutputParser
from app.core.log import logger
from app.agent.llm import llm



async def filter_metric(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer= runtime.stream_writer()
    writer("过滤指标信息")

    query = state["query"]
    metric_infos:list[MetricInfoState] = state["metric_infos"]

    prompt = PromptTemplate(template=load_prompt("filter_metric_info"),input_variables=['query','metric_infos'])
    output_parser = JsonOutputParser()
    chain = prompt | llm |output_parser

    result = await chain.ainvoke({"query":query,
                         "metric_infos":yaml.dump(metric_infos,allow_unicode=True,sort_keys=False)})
    
    filtered_metric_infos = [metric_info for metric_info in metric_infos if metric_info["name"] in result]
    logger.info(f"过滤后的指标信息: {[filtered_metric_info["name"] for filtered_metric_info in filtered_metric_infos]}")

    return {"metric_infos":filtered_metric_infos}
