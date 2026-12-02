from app.agent.state import DataAgentState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime



async def validate_sql(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer= runtime.stream_writer()
    writer("验证SQL语句")
    import asyncio
    await asyncio.sleep(1)
    return {"error":None}

