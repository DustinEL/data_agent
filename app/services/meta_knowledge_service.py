from dataclasses import asdict
from pathlib import Path
import uuid

from langchain_huggingface import HuggingFaceEndpointEmbeddings
from omegaconf import OmegaConf
from app.conf.meta_config import MetaConfig
from app.core.log import logger
from app.entities.table_info import TableInfo
from app.entities.column_info import ColumnInfo
from app.repositories.mysql.meta.meta_mysql_repository import MetaMySQLRepository
from app.repositories.mysql.dw.dw_mysql_repository import DWMySQLRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository

class MetaKnowledgeService:
    def __init__(self,meta_mysql_repository: MetaMySQLRepository,
                 dw_mysql_repository:DWMySQLRepository,
                 column_qdrant_repository:ColumnQdrantRepository,
                 embedding_client:HuggingFaceEndpointEmbeddings):
        self.meta_mysql_repository: MetaMySQLRepository = meta_mysql_repository
        self.dw_mysql_repository:DWMySQLRepository = dw_mysql_repository
        self.column_qdrant_repository:ColumnQdrantRepository = column_qdrant_repository
        self.embedding_client:HuggingFaceEndpointEmbeddings = embedding_client
        

    async def build(self,config_path:Path):
        #1.读取配置文件
        context = OmegaConf.load(config_path)
        schema = OmegaConf.structured(MetaConfig)
        meta_config: MetaConfig = OmegaConf.to_object(OmegaConf.merge(schema,context))
        # logger.info(meta_config.metrics)
        # python -m app.scripts.build_meta_knowledge -c conf/meta_config.yaml

        #2.根据配置文件同步指定的表信息和指标信息
        if meta_config.tables:
            #2.1 将表信息和字段信息保存meta数据库中
            table_infos:list[TableInfo] = []
            column_infos:list[ColumnInfo] = []
            for table in meta_config.tables:
                #table -> table_info
                table_info = TableInfo(id=table.name,
                                            name=table.name,
                                            role=table.role,
                                            description=table.description)
                table_infos.append(table_info)

                #查询字段类型
                column_types = await self.dw_mysql_repository.get_column_types(table.name)
                
                for column in table.columns:
                    #查询字段取值示例
                    column_values = await self.dw_mysql_repository.get_column_values(table.name,column.name)
                    
                    #column -> column_info
                    column_info = ColumnInfo(id=f"{table.name},{column.name}",
                                                  name=column.name,
                                                  type=column_types[column.name],
                                                  role=column.role,
                                                  examples=column_values,
                                                  description=column.description,
                                                  alias=column.alias,
                                                  table_id=table.name)
                    column_infos.append(column_info)
                    
            # 开启一个事务，生命周期自动管理
            # 写操作相关事务，自动调节
            # 自动commit，rollback
            async with self.meta_mysql_repository.session.begin():
                self.meta_mysql_repository.save_table_infos(table_infos)
                self.meta_mysql_repository.save_column_infos(column_infos)
            
            #2.2 对字段信息建立向量索引
            await self.column_qdrant_repository.ensure_collection()

            points:list[dict] = []
            for column_info in column_infos:
                points.append({
                    'id':uuid.uuid4(),
                    'embedding_text':column_info.name,
                    'payload':asdict(column_info)
                })

                points.append({
                    'id':uuid.uuid4(),
                    'embedding_text':column_info.description,
                    'payload':asdict(column_info)
                })

                for alia in column_info.alias:
                    points.append({
                        'id':uuid.uuid4(),
                        'embedding_text':alia,
                        'payload':asdict(column_info)
                    })

            #向量化
            embedding_texts:list[list[float]] = []
            embeddings = [point['embedding_text'] for point in points]
            embedding_batch_size = 20
            for i in range(0,len(embeddings),embedding_batch_size):
                batch = embeddings[i:i+embedding_batch_size]
                batch_embeddings = await self.embedding_client.aembed_documents(batch)
                embedding_texts.extend(batch_embeddings)

            ids = [point['id'] for point in points]
            payloads = [point['payload'] for point in points]

            await self.column_qdrant_repository.upsert(ids,embeddings,embeddings,payloads)

            #2.3 对指定的维度字段取值建立全文索引
            
            
            pass


        #3 根据配置文件同步指定的指标信息
        if meta_config.metrics:
            #3.1 将指标信息保存meta数据库中

            #3.2 对指标信息进阿里向量索引
            pass


