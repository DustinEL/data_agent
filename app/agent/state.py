from typing import TypedDict

from app.entities.column_info import ColumnInfo


class DataAgentState(TypedDict):
    query:str #用户输入的查询语句
    keywords:list[str] #抽取的关键词

    retrieved_column_infos:list[ColumnInfo] #从Qdrant中检索到的字段信息



    error:str #校验sql时出现的错误信息



