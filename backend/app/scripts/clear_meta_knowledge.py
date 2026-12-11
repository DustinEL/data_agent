"""清空元数据库，用于统一字段 id 格式后重建。只清 meta 库，不碰 dw 数仓。"""
import asyncio

from sqlalchemy import text

from app.conf.app_config import app_config
from app.clients.mysql_client_manager import meta_mysql_client_manager
from qdrant_client import AsyncQdrantClient
from elasticsearch import AsyncElasticsearch

MYSQL_TABLES = ["column_metric", "metric_info", "column_info", "table_info"]
QDRANT_COLLECTIONS = ["column_info_collection", "metric_info_collection"]
ES_INDEXES = ["value_index", "data_agent"]


async def main():
    # 1. MySQL meta
    meta_mysql_client_manager.init()
    async with meta_mysql_client_manager.session_factory() as session:
        for table in MYSQL_TABLES:
            await session.execute(text(f"DELETE FROM {table}"))
        await session.commit()
    await meta_mysql_client_manager.close()
    print("[OK] MySQL meta 四表已清空")

    # 2. Qdrant
    qdrant = AsyncQdrantClient(host=app_config.qdrant.host, port=app_config.qdrant.port)
    for name in QDRANT_COLLECTIONS:
        if await qdrant.collection_exists(name):
            await qdrant.delete_collection(name)
            print(f"[OK] Qdrant 集合已删除: {name}")
        else:
            print(f"[SKIP] Qdrant 集合不存在: {name}")
    await qdrant.close()

    # 3. Elasticsearch
    es = AsyncElasticsearch(hosts=[f"http://{app_config.es.host}:{app_config.es.port}"])
    for name in ES_INDEXES:
        if await es.indices.exists(index=name):
            await es.indices.delete(index=name)
            print(f"[OK] ES 索引已删除: {name}")
        else:
            print(f"[SKIP] ES 索引不存在: {name}")
    await es.close()

    print("\n清理完成。接下来重建元数据：")
    print("  .\\.venv\\Scripts\\python.exe -m app.scripts.build_meta_knowledge --conf conf/meta_config.yaml")


if __name__ == "__main__":
    asyncio.run(main())
