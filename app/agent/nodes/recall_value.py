from app.agent.state import DataAgentState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime



async def recall_value(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer= runtime.stream_writer()
    writer("召回字段取值信息")
    import asyncio
    await asyncio.sleep(1)

