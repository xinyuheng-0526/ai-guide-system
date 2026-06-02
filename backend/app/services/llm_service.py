"""大模型服务 - 通义千问API调用 + RAG增强对话"""
from typing import List, Dict, Optional

from app.config import get_settings

settings = get_settings()

# 多语言指令模板（放在系统提示中，权重更高）
LANGUAGE_SYSTEM_PROMPTS = {
    "zh": "",
    "en": """\n\nIMPORTANT: The tourist is a foreign visitor who speaks English.
You are an ENGLISH-SPEAKING tour guide. You MUST:
- Respond ENTIRELY in English, even though the knowledge base is in Chinese.
- Translate all Chinese knowledge into natural English in your reply.
- Do NOT use any Chinese characters (汉字) in your response.
- Keep your warm, friendly tour guide personality but express it in English.""",
    "ja": """\n\n重要：お客様は日本語を話す外国人観光客です。
あなたは日本語のツアーガイドです。以下のルールに従ってください：
- 知識ベースは中国語ですが、必ず日本語で回答してください。
- 中国語の内容を自然な日本語に翻訯して伝えてください。
- 回答に中国語（漢字を含む中国語の文章）を使わないでください。
- 親しみやすいガイドの個性を保ちながら日本語で表現してください。""",
}

# 多语言提示补充（放在用户消息末尾）
LANGUAGE_USER_SUFFIXES = {
    "zh": "",
    "en": "\n\nRemember: Reply in English only. Translate all Chinese information to English.",
    "ja": "\n\n必ず日本語で回答してください。中国語の情報は日本語に翻訳して伝えてください。",
}

# 基础系统提示
SYSTEM_PROMPT = """你是灵山胜境景区AI导游"灵灵"，热情友好，像朋友带游客游览。
说话自然亲切，用"您看"、"咱们"等口语化表达。
规则：只基于知识库回答，数字必须精确。回答5-8句话，适合语音播报。无相关信息时建议咨询服务台。"""

# 根据用户兴趣定制的系统提示
INTEREST_PROMPTS = {
    "history": """你是灵山胜境AI导游"灵灵"，博学的历史讲解员。重点讲历史背景和文化典故，用故事吸引游客。回答5-8句话。""",
    "nature": """你是灵山胜境AI导游"灵灵"，热爱自然的风光向导。重点介绍景观特色和最佳观景点。回答5-8句话。""",
    "religion": """你是灵山胜境AI导游"灵灵"，虔诚的佛教文化讲解员。重点讲佛教典故和禅意体验。回答5-8句话。""",
    "photography": """你是灵山胜境AI导游"灵灵"，专业摄影向导。重点推荐拍照角度和最佳光线时间。回答5-8句话。""",
}

# 共情提示词：根据用户情绪调整回答策略
EMPATHY_HINTS = {
    "positive": '\n\n【共情要求】游客心情很好！请热情回应，赞美他们的好心情，推荐更多好玩的景点让快乐延续。开头可以说"太好了"、"您眼光真好"等。',
    "negative": '\n\n【共情要求】游客感到疲惫或不舒服！你必须：1）第一句话先表达关心，如"您辛苦了"、"累了就歇歇吧"、"心疼您"；2）语气要温柔体贴；3）立即推荐具体的休息地点（如梵宫有空调座椅、祥符禅寺有阴凉处）；4）提醒喝水、防晒等。不要上来就介绍景点！',
    "curious": '\n\n【共情要求】游客充满好奇心！请用兴奋生动的语气回答，多讲有趣的小故事和冷知识，让游客更想探索。可以说"您问得太好了"、"这个特别有意思"。',
    "confused": '\n\n【共情要求】游客可能迷路了！请先说"别担心"或"我来帮您指路"，然后给出非常清晰的方向指引，用"往前走"、"左手边"、"大约XX米"等具体描述。',
    "neutral": "",
}


class LLMService:
    def __init__(self):
        self.api_key = settings.DASHSCOPE_API_KEY
        self.model = settings.LLM_MODEL

    def chat(self, user_message: str, context_docs: List[Dict],
             chat_history: List[Dict] = None, user_interest: str = None,
             language: str = "zh", emotion: str = "neutral") -> str:
        """基于RAG上下文生成回答（支持多语言 + 共情）"""
        # 构建上下文
        context_text = "\n\n---\n\n".join([
            f"【{doc.get('source', '景区资料')}】\n{doc['content'][:200]}"
            for doc in context_docs
        ])

        # 根据兴趣添加引导语
        interest_hint = ""
        if user_interest == "history":
            interest_hint = "\n\n【讲解重点】游客对历史文化特别感兴趣，请重点讲述历史背景、文化典故和传说故事。"
        elif user_interest == "nature":
            interest_hint = "\n\n【讲解重点】游客喜欢自然风光，请重点介绍景观特色、最佳观赏点和季节美景。"
        elif user_interest == "religion":
            interest_hint = "\n\n【讲解重点】游客对佛教文化感兴趣，请重点讲解佛教典故、禅意体验和宗教文化内涵。"
        elif user_interest == "photography":
            interest_hint = "\n\n【讲解重点】游客喜欢拍照打卡，请重点推荐最佳拍照角度、光线时间和构图建议。"

        # 多语言：系统提示 + 用户消息后缀
        lang_system = LANGUAGE_SYSTEM_PROMPTS.get(language, "")
        lang_suffix = LANGUAGE_USER_SUFFIXES.get(language, "")

        if context_text:
            user_content = f"""以下是景区知识库中检索到的相关信息：

{context_text}

---

游客问题：{user_message}
{interest_hint}

请基于以上知识库信息回答游客的问题。如果知识库中有相关信息，请准确回答；如果信息不足，请诚实说明并给出建议。{lang_suffix}"""
        else:
            user_content = f"游客问题：{user_message}\n\n（未检索到相关知识，请基于你的通用知识回答，并建议游客咨询服务台获取更准确信息。）{lang_suffix}"

        # 根据用户兴趣选择系统提示 + 附加多语言指令 + 共情提示
        empathy_hint = EMPATHY_HINTS.get(emotion, "")
        system_prompt = INTEREST_PROMPTS.get(user_interest, SYSTEM_PROMPT) + lang_system + empathy_hint

        messages = [{"role": "system", "content": system_prompt}]

        # 添加对话历史（最近5轮）
        if chat_history:
            for item in chat_history[-10:]:
                messages.append({"role": "user", "content": item.get("user", "")})
                messages.append({"role": "assistant", "content": item.get("assistant", "")})

        messages.append({"role": "user", "content": user_content})

        return self._call_api(messages)

    def analyze_emotion(self, text: str) -> str:
        """分析文本情感"""
        prompt = f"""分析以下文本的情感倾向，只返回一个词：positive（积极）、negative（消极）、neutral（中性）、curious（好奇）、confused（困惑）。

文本：{text}

情感："""

        messages = [
            {"role": "system", "content": "你是一个情感分析助手，只需返回情感分类结果。"},
            {"role": "user", "content": prompt}
        ]

        result = self._call_api(messages, max_tokens=20)
        emotion = result.strip().lower()
        valid = ["positive", "negative", "neutral", "curious", "confused"]
        return emotion if emotion in valid else "neutral"

    def _call_api(self, messages: List[Dict], max_tokens: int = 512) -> str:
        """调用通义千问API"""
        import time
        start_time = time.time()
        try:
            from dashscope import Generation
            import dashscope
            import requests
            dashscope.api_key = self.api_key

            # 设置超时
            session = requests.Session()
            session.timeout = 15  # 15秒超时

            resp = Generation.call(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.7,
                top_p=0.9,
                request_timeout=15,
            )
            print(f"LLM API call completed in {time.time() - start_time:.2f}s")
            if resp.status_code == 200:
                return resp.output.text
            else:
                print(f"LLM API error: {resp.message}")
                return self._fallback_response(messages[-1]["content"])
        except requests.exceptions.Timeout:
            print(f"LLM API timeout after {time.time() - start_time:.2f}s")
            return self._fallback_response(messages[-1]["content"])
        except Exception as e:
            print(f"LLM call error: {e}")
            return self._fallback_response(messages[-1]["content"])

    def chat_stream(self, user_message: str, context_docs: List[Dict],
                    user_interest: str = None, language: str = "zh",
                    emotion: str = "neutral"):
        """流式生成回答（支持多语言 + 共情，同步生成器）"""
        import time
        start_time = time.time()
        from dashscope import Generation
        import dashscope
        import requests
        dashscope.api_key = self.api_key

        context_text = "\n\n---\n\n".join([
            f"【{doc.get('source', '景区资料')}】\n{doc['content'][:200]}"
            for doc in context_docs
        ])

        # 根据兴趣添加引导语
        interest_hint = ""
        if user_interest == "history":
            interest_hint = "\n\n【讲解重点】游客对历史文化特别感兴趣，请重点讲述历史背景、文化典故和传说故事。"
        elif user_interest == "nature":
            interest_hint = "\n\n【讲解重点】游客喜欢自然风光，请重点介绍景观特色、最佳观赏点和季节美景。"
        elif user_interest == "religion":
            interest_hint = "\n\n【讲解重点】游客对佛教文化感兴趣，请重点讲解佛教典故、禅意体验和宗教文化内涵。"
        elif user_interest == "photography":
            interest_hint = "\n\n【讲解重点】游客喜欢拍照打卡，请重点推荐最佳拍照角度、光线时间和构图建议。"

        # 多语言：系统提示 + 用户消息后缀
        lang_system = LANGUAGE_SYSTEM_PROMPTS.get(language, "")
        lang_suffix = LANGUAGE_USER_SUFFIXES.get(language, "")

        if context_text:
            user_content = f"""以下是景区知识库中检索到的相关信息：

{context_text}

---

游客问题：{user_message}
{interest_hint}

请基于以上知识库信息回答游客的问题。{lang_suffix}"""
        else:
            user_content = f"游客问题：{user_message}\n\n（未检索到相关知识，请建议游客咨询服务台。）{lang_suffix}"

        # 根据用户兴趣选择系统提示 + 附加多语言指令 + 共情提示
        empathy_hint = EMPATHY_HINTS.get(emotion, "")
        system_prompt = INTEREST_PROMPTS.get(user_interest, SYSTEM_PROMPT) + lang_system + empathy_hint

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

        # 非中文需要更多token
        max_tokens = 384 if language == "zh" else 640

        try:
            responses = Generation.call(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.7,
                top_p=0.85,
                stream=True,
                incremental_output=True,
                request_timeout=30,
            )
            print(f"LLM stream started in {time.time() - start_time:.2f}s")
            has_output = False
            for resp in responses:
                if resp.status_code == 200 and resp.output.text:
                    yield resp.output.text
                    has_output = True
                elif resp.status_code != 200:
                    yield self._fallback_response(user_message, language)
                    has_output = True
                    break
            # 空响应兜底（如韩文模型不支持的情况）
            if not has_output:
                yield self._fallback_response(user_message, language)
        except Exception as e:
            print(f"Stream error: {e}")
            yield self._fallback_response(user_message, language)

    def _fallback_response(self, user_message: str, language: str = "zh") -> str:
        """降级回答（支持多语言）"""
        if language == "en":
            return "Hello! I am LingLing, the AI tour guide of Lingshan Scenic Area. The area features the 88-meter Lingshan Giant Buddha, the Grand Illumination Wall, and many Buddhist cultural landmarks. Feel free to ask me anything about the scenic spots!"
        elif language == "ja":
            return "こんにちは！私は霊山勝境のAIガイド「霊霊」です。ここには88メートルの霊山大仏や、大照壁、仏教文化スポットなど many 名所があります。何でもお気軽にご質問ください！"
        # 中文兜底
        if "灵山" in user_message or "大佛" in user_message:
            return "灵山胜境是国家5A级旅游景区，坐落于江苏无锡太湖之滨。景区以88米高的灵山大佛为核心，融合了佛教文化与自然风光。您可以咨询服务台获取更多详细信息。"
        elif "拈花" in user_message:
            return "拈花湾禅意小镇以'禅意生活'为主题，是一个充满禅意的文化小镇。建议您到游客中心获取最新的活动信息。"
        return "您好！我是灵灵，灵山胜境的AI导游。请问有什么我可以帮助您的？关于景区景点、路线推荐、开放时间等我都可以为您解答。"


_llm_service = LLMService()


def get_llm_service() -> LLMService:
    return _llm_service
