from app.agent.state import ColumnInfoState, DataAgentState, MetricInfoState, TableInfoState
from app.agent.context import DataAgentContext
from langgraph.runtime import Runtime

from app.entities.column_info import ColumnInfo
from app.entities.metric_info import MetricInfo
from app.entities.table_info import TableInfo
from app.entities.value_info import ValueInfo
from app.core.log import logger


async def merge_retrieved_info(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type":"progress","step":"合并检索到的信息","status":"running"})

    try:
        retrieved_column_infos:list[ColumnInfo]= state["retrieved_column_infos"]
        retrieved_metric_infos:list[MetricInfo]= state["retrieved_metric_infos"]
        retrieved_value_infos:list[ValueInfo]= state["retrieved_value_infos"]

        meta_mysql_repository = runtime.context["meta_mysql_repository"]

        # 处理表信息
        #将指标信息的相关字段加入到字段信息中
        retrieved_column_infos_map:dict[str,ColumnInfo] = {retrieved_column_info.id:retrieved_column_info for 
                                                           retrieved_column_info in retrieved_column_infos}
        for retrieved_metric_info in retrieved_metric_infos:
            for relevant_column in retrieved_metric_info.relevant_columns:
                if relevant_column not in retrieved_column_infos_map:
                    column_info = await meta_mysql_repository.get_column_info_by_id(relevant_column)
                    if column_info is None:
                        logger.warning(f"指标 {retrieved_metric_info.name} 关联的字段不存在: {relevant_column}")
                        continue
                    retrieved_column_infos_map[relevant_column] = column_info

        #将字段取值加入到其所属字段的examples中
        for retrieved_value_info in retrieved_value_infos:
            value = retrieved_value_info.value
            column_id = retrieved_value_info.column_id
            if column_id not in retrieved_column_infos_map:
                column_info = await meta_mysql_repository.get_column_info_by_id(column_id)
                if column_info is None:
                    logger.warning(f"字段取值 {value} 所属的字段不存在: {column_id}")
                    continue
                retrieved_column_infos_map[column_id] = column_info
            column_info = retrieved_column_infos_map[column_id]
            if column_info.examples is None:
                column_info.examples = []
            if value not in column_info.examples:
                column_info.examples.append(value)


        #按照表对字段信息进行分组
        # table_infos:list[TableInfoState]
        table_to_columns_map:dict[str,list[ColumnInfo]] = {}
        for column_info in retrieved_column_infos_map.values():
            table_id = column_info.table_id
            if table_id not in table_to_columns_map:
                table_to_columns_map[table_id] = []
            table_to_columns_map[table_id].append(column_info)

        #强调为什么每个表添加主外键字段
        for table_id in table_to_columns_map.keys():
            key_columns:list[ColumnInfo] = await meta_mysql_repository.get_key_column_by_table_id(table_id)
            column_ids = [column_info.id for column_info in table_to_columns_map[table_id]]
            for key_column in key_columns:
                if key_column.id not in column_ids:
                    table_to_columns_map[table_id].append(key_column)

        # 将表信息整理成目标格式
        table_infos:list[TableInfoState] = []
        for table_id,column_infos in table_to_columns_map.items():
            table_info:TableInfo = await meta_mysql_repository.get_table_info_by_id(table_id)
            if table_info is None:
                logger.warning(f"表不存在: {table_id}")
                continue
            columns = [ColumnInfoState(
                name=column_info.name,
                type=column_info.type,
                role=column_info.role,
                examples=column_info.examples,
                description=column_info.description,
                alias=column_info.alias)
                for column_info in column_infos]
            table_info_state=TableInfoState(
                name = table_info.name,
                role=table_info.role,
                description=table_info.description,
                columns=columns
            )
            table_infos.append(table_info_state)

        #处理指标信息
        # metric_infos:list[MetricInfoState]
        metric_infos:list[MetricInfoState]=[MetricInfoState(
            name=retrieved_metric_info.name,
            description=retrieved_metric_info.description,
            required_columns=retrieved_metric_info.relevant_columns,
            alias=retrieved_metric_info.alias
        ) for retrieved_metric_info in retrieved_metric_infos]

        writer({"type":"progress","step":"合并检索到的信息","status":"success"})
        logger.info(f"合并检索到的信息成功: {[table_info['name'] for table_info in table_infos]}")
        return{
            "table_infos":table_infos,
            "metric_infos":metric_infos
        }
    except Exception as e:
        logger.error(f"合并检索到的信息失败: {e}")
        writer({"type":"progress","step":"合并检索到的信息","status":"error"})
        raise