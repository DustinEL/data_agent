import uuid

from fastapi import FastAPI,Request
# main.py 第 2 行
from app.api.lifespan import lifespan
from app.api.routers.query_router import query_router
from app.core.context import request_id_context_var


app = FastAPI(lifespan=lifespan)

app.include_router(query_router)


async def add_process_time_header(request: Request,call_next):
    #请求被处理之前
    request_id = uuid.uuid4()
    request_id_context_var.set(request_id)
    response = await call_next(request)
    #请求被处理之后
    

# if __name__ == "__main__":
#     import uvicorn

#     uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)


