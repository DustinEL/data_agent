from app.agent.state import DataAgentState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime
from app.repositories.mysql.dw.dw_mysql_repository import DWMySQLRepository
from app.core.log import logger

async def validate_sql(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type":"progress","step":"验证SQL语句","status":"running"})
    
    try:
        sql = state["sql"]
        dw_mysql_repository:DWMySQLRepository = runtime.context["dw_mysql_repository"]

        try:
            await dw_mysql_repository.validate(sql)
            writer({"type":"progress","step":"验证SQL语句","status":"success"})
            logger.info("SQL语句验证通过")
            return {'error':None}
        except Exception as e:
            logger.error(f"SQL语句验证失败: {str(e)}")
            writer({"type":"progress","step":"验证SQL语句","status":"success"})
            return {'error':str(e)}
    except Exception as e:
        logger.error(f"SQL语句验证失败: {str(e)}")
        writer({"type":"progress","step":"验证SQL语句","status":"error"})
        raise