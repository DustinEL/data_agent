from app.agent.state import DataAgentState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime



async def merge_retrieved_info(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer= runtime.stream_writer()
    writer("合并检索到的信息")
    import asyncio
    await asyncio.sleep(1)
