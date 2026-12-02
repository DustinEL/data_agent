
from app.agent.state import DataAgentState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime



async def add_extra_context(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer= runtime.stream_writer()
    writer("添加上下文")
    import asyncio
    await asyncio.sleep(1)



