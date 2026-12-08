import yaml
from app.core.log import logger
from app.agent.llm import llm
from app.agent.state import DataAgentState, TableInfoState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime
from langchain_core.prompts import PromptTemplate, load_prompt
from langchain_core.output_parsers import JsonOutputParser


async def filter_table(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer= runtime.stream_writer()
    writer("过滤表信息")

    query=state["query"]
    table_infos:list[TableInfoState] = state["table_infos"]

    prompt = PromptTemplate(template=load_prompt("filter_table_info"),input_variables=['query','table_infos'])
    output_parser = JsonOutputParser()
    chain = prompt | llm |output_parser

    result = await chain.ainvoke({"query":query,
                         "table_infos":yaml.dump(table_infos,allow_unicode=True,sort_keys=False)})

    #{
    #    "fact_order":["order_amount","region_id"],
    #    "dim_region":["region_id","region_name"],
    #}
    filtered_table_infos:list[TableInfoState] = []
    for table_info in table_infos:
        if table_info["name"] in result:
            table_info["columns"] =  [column_info for column_info in table_info["columns"] if 
                                      column_info["name"] in result[table_info["name"]]]
            filtered_table_infos.append(table_info)

    logger.info(f"过滤后的表信息: {[filtered_table_info["name"] for filtered_table_info in filtered_table_infos]}")
    return {"table_infos":filtered_table_infos}
    