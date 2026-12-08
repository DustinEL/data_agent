from typing import TypedDict

from app.entities.column_info import ColumnInfo
from app.entities.metric_info import MetricInfo
from app.entities.value_info import ValueInfo

class MetricInfoState(TypedDict):
    name:str #指标名
    description:str #指标的描述
    required_columns:list[str] #指标需要的字段名
    alias:list[str] #指标的别名

class ColumnInfoState(TypedDict):
    name:str #字段名
    type:str #字段的类型
    role:str #字段的角色
    examples:list #字段的示例值
    description:str #字段的描述
    alias:list[str]

class TableInfoState(TypedDict):
    name:str #表名
    role:str #表的角色
    description:str #表的描述
    columns:list[ColumnInfoState] #表中的字段信息

class DataInfoState(TypedDict):
    data:str
    weekday:str
    quarter:str

class DBInfoState(TypedDict):
    dialect:str #数据库的方言
    version:str #数据库的版本

class DataAgentState(TypedDict):
    query:str #用户输入的查询语句
    keywords:list[str] #抽取的关键词

    retrieved_column_infos:list[ColumnInfo] #从Qdrant中检索到的字段信息
    retrieved_metric_infos:list[MetricInfo] #从Qdrant中检索到的指标信息
    retrieved_value_infos:list[ValueInfo] #从ES中检索到的字段取值信息

    table_infos:list[TableInfoState] #表信息
    metric_infos:list[MetricInfoState] #从Qdrant中检索到的指标信息

    data_info:DataInfoState #日期信息
    db_info:DBInfoState #数据库信息

    sql:str #生成的sql语句

    error:str #校验sql时出现的错误信息



