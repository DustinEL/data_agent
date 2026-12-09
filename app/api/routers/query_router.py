from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from app.api.schemas.query_schema import QuerySchema
from app.services.query_service import QueryService


query_router = APIRouter()

async def fake_streamer():
    for i in range(10):
        yield f"data:step {i}\n\n"

async def get_query_service():
    return QueryService()


@query_router.post("/api/query")
async def query_handler(payload:QuerySchema,query_service:Annotated[QueryService,Depends(get_query_service)]):
    
    return StreamingResponse(query_service.query(payload.query),media_type="text/event-stream")

