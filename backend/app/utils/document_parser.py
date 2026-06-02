"""文档解析工具 - 将景区资料拆分为知识片段"""
import re
from typing import List, Dict


def split_into_chunks(text: str, max_chars: int = 800, overlap: int = 100) -> List[str]:
    """将长文本切分为知识片段"""
    if len(text) <= max_chars:
        return [text.strip()] if text.strip() else []

    chunks = []
    # 按段落切分
    paragraphs = re.split(r'\n\s*\n', text)
    current_chunk = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        if len(current_chunk) + len(para) + 2 <= max_chars:
            current_chunk = current_chunk + "\n\n" + para if current_chunk else para
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            # 如果单个段落超过max_chars，按句子切分
            if len(para) > max_chars:
                sentences = re.split(r'[。！？；\n]', para)
                current_chunk = ""
                for sent in sentences:
                    sent = sent.strip()
                    if not sent:
                        continue
                    if len(current_chunk) + len(sent) + 1 <= max_chars:
                        current_chunk = current_chunk + "。" + sent if current_chunk else sent
                    else:
                        if current_chunk:
                            chunks.append(current_chunk.strip() + "。")
                        current_chunk = sent
            else:
                current_chunk = para

    if current_chunk:
        chunks.append(current_chunk.strip())

    return chunks


def parse_spot_data(content: str) -> List[Dict[str, str]]:
    """解析景点结构化数据，每个景点作为一个知识条目"""
    spots = []
    # 按景点ID切分
    sections = re.split(r'LS-\d{3}|NH-\d{3}', content)

    current_id = ""
    for section in sections:
        section = section.strip()
        if len(section) < 50:
            continue
        spots.append({
            "content": section[:2000],
            "category": "spot_info"
        })

    return spots


def parse_guide_content(content: str) -> List[Dict[str, str]]:
    """解析游览指南内容，提取历史文化信息"""
    items = []
    # 按标题切分
    sections = re.split(r'\n(?=[一二三四五六七八九十]+、|#{1,3}\s)', content)

    for section in sections:
        section = section.strip()
        if len(section) < 30:
            continue

        # 提取标题
        title_match = re.match(r'^([^\n]{2,30})\n', section)
        title = title_match.group(1) if title_match else ""

        chunks = split_into_chunks(section, max_chars=600)
        for chunk in chunks:
            items.append({
                "title": title,
                "content": chunk,
                "category": "guide"
            })

    return items


def build_knowledge_from_text(text: str, source: str = "", category: str = "general") -> List[Dict[str, str]]:
    """从原始文本构建知识条目"""
    chunks = split_into_chunks(text, max_chars=600)
    items = []
    for i, chunk in enumerate(chunks):
        items.append({
            "content": chunk,
            "source": source,
            "category": category,
            "chunk_index": i,
        })
    return items
