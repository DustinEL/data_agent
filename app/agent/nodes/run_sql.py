from app.agent.state import DataAgentState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime
from app.core.log import logger


async def run_sql(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type":"progress","step":"运行SQL语句","status":"running"})

    try:
        sql = state["sql"]
        dw_mysql_repository = runtime.context["dw_mysql_repository"]

        result = await dw_mysql_repository.run(sql)

        logger.info(f"运行SQL语句成功: {result}")
        writer({"type":"progress","step":"运行SQL语句","status":"success"})
        writer({"type":"result","data":result})
        
    except Exception as e:
        logger.error(f"运行SQL语句失败: {e}")
        writer({"type":"progress","step":"运行SQL语句","status":"error"})
        raise