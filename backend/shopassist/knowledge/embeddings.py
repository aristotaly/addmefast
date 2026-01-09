from typing import List
from shopassist.core.config import settings

class EmbeddingService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.model = None
        
        if self.provider == "ollama" or self.provider == "local":
            try:
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer('all-MiniLM-L6-v2')
            except ImportError:
                print("sentence-transformers not installed, falling back to mock")

    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        if self.provider == "openai" and settings.OPENAI_API_KEY:
            import openai
            client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            response = await client.embeddings.create(input=texts, model="text-embedding-3-small")
            return [data.embedding for data in response.data]
        
        elif self.model:
            # Sync call in async wrapper if needed, but for now just run it
            embeddings = self.model.encode(texts)
            return embeddings.tolist()
            
        else:
            # Mock for testing without deps
            return [[0.0] * 384 for _ in texts]

embedding_service = EmbeddingService()
