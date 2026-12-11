import asyncio

from huggingface_hub import AsyncInferenceClient, InferenceClient
from langchain_huggingface import HuggingFaceEndpointEmbeddings


from app.conf.app_config import EmbeddingConfig,app_config


class EmbeddingClientManager:
    def __init__(self, config: EmbeddingConfig | None = None):
        self.client: HuggingFaceEndpointEmbeddings | None = None
        self.config: EmbeddingConfig = config or app_config.embedding


    def _get_url(self):
        return f"http://{self.config.host}:{self.config.port}"

    def init(self):
        # langchain-huggingface>=1.0 里 model 只收 HF repo id，本地 TEI 地址不能传进去
        # 构造完再把底层 client 指到本地服务，保留 langchain 的 Embeddings 接口
        self.client = HuggingFaceEndpointEmbeddings(model = self.config.model)
        # self.client.client = InferenceClient(base_url =self._get_url())
        self.client.async_client = AsyncInferenceClient(base_url = self._get_url())
    
embedding_client_manager = EmbeddingClientManager(app_config.embedding)

if __name__ == "__main__":
    embedding_client_manager.init()
    client = embedding_client_manager.client

    # 测试
    async def test():
        text = "what is deep learning"
        embedding = await client.aembed_query(text)
        print(embedding[:3])

    asyncio.run(test())