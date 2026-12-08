import yaml

from app.agent.state import DataAgentState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime
from langchain_core.prompts import PromptTemplate
from app.prompt.prompt_loader import load_prompt
from langchain_core.output_parsers import StrOutputParser
from app.agent.llm import llm
from app.core.log import logger


async def generate_sql(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer= runtime.stream_writer()
    writer("生成SQL语句")

    table_infos = state["table_infos"]
    metric_info = state["metric_info"]
    date_info = state["date_info"]
    db_info = state["db_info"]
    query = state["query"]

    prompt = PromptTemplate(template=load_prompt("generate_sql"),
                            input_variables=['table_infos','metric_info','date_info','db_info','query'])
    output_parser = StrOutputParser()
    chain = prompt | llm |output_parser

    result = await chain.ainvoke({"table_infos":yaml.dump(table_infos,allow_unicode=True,sort_keys=False),
                                  "metric_info":yaml.dump(metric_info,allow_unicode=True,sort_keys=False),
                                  "date_info":yaml.dump(date_info,allow_unicode=True,sort_keys=False),
                                  "db_info":yaml.dump(db_info,allow_unicode=True,sort_keys=False),
                                  "query":query})

    logger.info(f"生成的SQL语句: {result}")
    return {"sql":result}




    