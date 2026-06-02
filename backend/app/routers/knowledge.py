"""知识库管理接口"""
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import json

from app.models.database import get_db, KnowledgeDoc
from app.models.schemas import KnowledgeItem, KnowledgeUpload
from app.services.rag_service import get_rag_service
from app.utils.document_parser import build_knowledge_from_text

router = APIRouter()


@router.get("/list")
async def list_knowledge(db: AsyncSession = Depends(get_db)):
    """获取所有知识条目"""
    rag = get_rag_service()
    docs = rag.get_all_documents()
    return {"total": len(docs), "documents": docs}


@router.post("/upload")
async def upload_knowledge(
    file: UploadFile = File(...),
    category: str = "general",
    db: AsyncSession = Depends(get_db),
):
    """上传知识文档"""
    content = await file.read()

    # 根据文件类型解析
    filename = file.filename or ""
    if filename.endswith(".txt"):
        text = content.decode("utf-8")
    elif filename.endswith(".json"):
        data = json.loads(content)
        text = data.get("content", str(data))
    else:
        text = content.decode("utf-8", errors="ignore")

    # 切分为知识片段
    items = build_knowledge_from_text(text, source=filename, category=category)

    # 添加到向量库
    rag = get_rag_service()
    count = rag.build_index(rag.get_all_documents() + items)

    # 保存到数据库
    for item in items:
        doc = KnowledgeDoc(
            title=filename,
            content=item["content"],
            category=category,
            source=filename,
        )
        db.add(doc)
    await db.commit()

    return {"message": f"成功上传，解析为 {len(items)} 个知识片段", "chunks": len(items)}


@router.post("/add")
async def add_knowledge(item: KnowledgeUpload, db: AsyncSession = Depends(get_db)):
    """手动添加知识条目"""
    rag = get_rag_service()
    doc = {
        "content": item.content,
        "source": item.title,
        "category": item.category,
    }
    rag.add_document(doc)

    db_doc = KnowledgeDoc(
        title=item.title,
        content=item.content,
        category=item.category,
        source=item.title,
    )
    db.add(db_doc)
    await db.commit()

    return {"message": "添加成功"}


@router.delete("/{doc_id}")
async def delete_knowledge(doc_id: str):
    """删除知识条目"""
    rag = get_rag_service()
    rag.delete_document(doc_id)
    return {"message": "删除成功"}


@router.post("/rebuild")
async def rebuild_index():
    """重建向量索引"""
    rag = get_rag_service()
    docs = rag.get_all_documents()
    if not docs:
        raise HTTPException(status_code=400, detail="没有文档可构建索引")
    count = rag.build_index(docs)
    return {"message": f"索引重建完成，共 {count} 个文档"}
