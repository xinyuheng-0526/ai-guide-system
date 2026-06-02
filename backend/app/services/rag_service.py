"""RAG知识检索服务 - 向量检索 + 知识管理"""
import os
import json
import pickle
import hashlib
from typing import List, Dict, Optional
from functools import lru_cache
import numpy as np

from app.config import get_settings

settings = get_settings()

# 尝试导入faiss
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    print("WARNING: faiss not available, using fallback search")


class RAGService:
    def __init__(self):
        self.index = None
        self.documents: List[Dict] = []
        self.embeddings: Optional[np.ndarray] = None
        self._loaded = False
        self.vector_dir = settings.VECTOR_STORE_DIR
        self._embedding_cache: Dict[str, List[float]] = {}
        self._doc_words: List[set] = []  # 预分词缓存
        os.makedirs(self.vector_dir, exist_ok=True)

    def _get_embedding(self, text: str) -> List[float]:
        """使用DashScope获取文本向量（带缓存）"""
        cache_key = hashlib.md5(text.encode('utf-8')).hexdigest()
        if cache_key in self._embedding_cache:
            return self._embedding_cache[cache_key]

        try:
            import dashscope
            from dashscope import TextEmbedding
            dashscope.api_key = settings.DASHSCOPE_API_KEY

            resp = TextEmbedding.call(
                model=settings.EMBEDDING_MODEL,
                input=text,
                text_type="document"
            )
            if resp.status_code == 200:
                emb = resp.output["embeddings"][0]["embedding"]
                self._embedding_cache[cache_key] = emb
                return emb
            else:
                print(f"Embedding API error: {resp.message}")
                return self._fallback_embedding(text)
        except Exception as e:
            print(f"Embedding error: {e}")
            return self._fallback_embedding(text)

    def _fallback_embedding(self, text: str) -> List[float]:
        """降级方案：简单hash-based向量"""
        import hashlib
        hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
        np.random.seed(hash_val % (2**31))
        return np.random.randn(768).tolist()

    def build_index(self, documents: List[Dict[str, str]]) -> int:
        """构建向量索引"""
        self.documents = documents
        if not documents:
            return 0

        print(f"Building index for {len(documents)} documents...")
        texts = [doc["content"] for doc in documents]

        # 批量获取embedding
        embeddings = []
        batch_size = 10
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            for text in batch:
                emb = self._get_embedding(text)
                embeddings.append(emb)
            print(f"  Embedded {min(i + batch_size, len(texts))}/{len(texts)}")

        self.embeddings = np.array(embeddings, dtype=np.float32)

        # 归一化
        norms = np.linalg.norm(self.embeddings, axis=1, keepdims=True)
        norms[norms == 0] = 1
        self.embeddings = self.embeddings / norms

        # 构建FAISS索引
        if FAISS_AVAILABLE:
            dim = self.embeddings.shape[1]
            self.index = faiss.IndexFlatIP(dim)
            self.index.add(self.embeddings)

        # 持久化
        self._save()

        # 预分词
        self._pre_segment()

        print(f"Index built with {len(documents)} documents")
        return len(documents)

    def search(self, query: str, top_k: int = 3) -> List[Dict]:
        """检索最相关的知识片段（关键词匹配，无需API调用）"""
        if not self.documents:
            self._load()

        if not self.documents:
            return []

        return self._keyword_search(query, top_k)

    def _keyword_search(self, query: str, top_k: int) -> List[Dict]:
        """关键词匹配（使用预分词缓存）"""
        import jieba
        query_words = set(jieba.cut(query))

        # 确保预分词缓存存在
        if not self._doc_words or len(self._doc_words) != len(self.documents):
            self._pre_segment()

        scored = []
        for i, doc in enumerate(self.documents):
            content_words = self._doc_words[i] if i < len(self._doc_words) else set(jieba.cut(doc["content"]))
            overlap = len(query_words & content_words)
            # 也检查标题匹配（加分）
            title_words = set(jieba.cut(doc.get("title", "")))
            title_overlap = len(query_words & title_words) * 2
            total = overlap + title_overlap
            if total > 0:
                scored.append((total, doc))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [{**doc, "score": float(score)} for score, doc in scored[:top_k]]

    def _pre_segment(self):
        """预分词所有文档"""
        import jieba
        print(f"[RAG] Pre-segmenting {len(self.documents)} documents...")
        self._doc_words = []
        for doc in self.documents:
            combined = doc.get("title", "") + " " + doc.get("content", "")
            self._doc_words.append(set(jieba.cut(combined)))
        print(f"[RAG] Pre-segmentation complete")

    def add_document(self, doc: Dict[str, str]):
        """添加单个文档并更新索引"""
        self.documents.append(doc)
        # 重新构建索引（简化处理）
        self.build_index(self.documents)

    def get_all_documents(self) -> List[Dict]:
        """获取所有文档"""
        if not self.documents:
            self._load()
        return self.documents

    def delete_document(self, doc_id: str):
        """删除文档"""
        self.documents = [d for d in self.documents if d.get("id") != doc_id]
        if self.documents:
            self.build_index(self.documents)

    def _save(self):
        """保存索引和文档"""
        docs_path = os.path.join(self.vector_dir, "documents.pkl")
        with open(docs_path, "wb") as f:
            pickle.dump(self.documents, f)

        if FAISS_AVAILABLE and self.index is not None:
            index_path = os.path.join(self.vector_dir, "faiss.index")
            faiss.write_index(self.index, index_path)

        if self.embeddings is not None:
            emb_path = os.path.join(self.vector_dir, "embeddings.npy")
            np.save(emb_path, self.embeddings)

    def _load(self):
        """加载索引和文档"""
        if self._loaded:
            return

        docs_path = os.path.join(self.vector_dir, "documents.pkl")
        if os.path.exists(docs_path):
            with open(docs_path, "rb") as f:
                self.documents = pickle.load(f)

        if FAISS_AVAILABLE:
            index_path = os.path.join(self.vector_dir, "faiss.index")
            if os.path.exists(index_path):
                self.index = faiss.read_index(index_path)

        emb_path = os.path.join(self.vector_dir, "embeddings.npy")
        if os.path.exists(emb_path):
            self.embeddings = np.load(emb_path)

        # 预分词加速搜索
        if self.documents:
            self._pre_segment()

        self._loaded = True


# 全局单例
_rag_service = RAGService()


def get_rag_service() -> RAGService:
    return _rag_service
