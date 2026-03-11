import random

try:
    from backend.app.config.settings import settings
except ModuleNotFoundError:
    from app.config.settings import settings
from volcenginesdkarkruntime import Ark

DEEPSEEK_API_KEY = settings.DEEPSEEK_API_KEY
ARK_API_KEY = settings.HUO_SHAN_FANG_ZHOU_API_KEY
BAILIAN_API_KEY = settings.BAI_LIAN_API_KEY
TENCENT_API_KEY = settings.TENCENT_API_KEY
KIMI_API_KEY = settings.KIMI_API_KEY

def _call_ark(prompt: str, temperature: float, top_p: float, model: str | None = None) -> str:
    client = Ark(base_url="https://ark.cn-beijing.volces.com/api/v3", api_key=ARK_API_KEY, timeout=1800)
    m = model or "deepseek-v3-2-251201"
    completion = client.chat.completions.create(
        model=m,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        top_p=top_p
    )
    return completion.choices[0].message.content or ""

def mock_generate_content(keywords: str, negativeWords: str, source_title: str, source_content: str, image_urls: list, idx: int) -> tuple[str, str]:
    temperature = 0.2 + (idx % 5) * 0.08
    if temperature > 1.0:
        temperature = 1.0
    top_p = 0.2 + (idx % 4) * 0.07
    if top_p > 0.95:
        top_p = 0.95

    prompt = (
        "根据以下原文对文字微调50%以上,进行随机仿写生成一篇新文章， 正文数字可以超出参考文10%-30%：\n"
        f"原文标题：{source_title or ''}\n"
        f"原文内容：{source_content or ''}\n"
        f"关键词：{keywords or ''}\n"
        f"规避词：{negativeWords or ''}\n"
        "只返回标题和正文，首行为标题，后续为正文。"
    )

    try:
        text = _call_ark(prompt, temperature, top_p)
        s = text.strip()
        lines = [l.strip() for l in s.split("\n") if l.strip()]
        title = lines[0] if lines else ""
        content = "\n".join(lines[1:]) if len(lines) > 1 else ""
        if len(title) > 20:
            title = title[:20]
        return title, content
    except Exception:
        rng = random.Random(idx)
        base_kw = (keywords or "").strip()
        title = (base_kw + "仿写")[:20] if base_kw else ((source_title or "今日分享")[:20])
        body = "随机仿写"
        return title, body


# client = Ark(
#     # The base URL for model invocation
#     base_url="https://ark.cn-beijing.volces.com/api/v3",
#     api_key=ARK_API_KEY,
#     # 深度思考耗时更长，请设置更大的超时限制，推荐为1800 秒及以上
#     timeout=1800,
# )
#
# # 创建一个对话请求
# completion = client.chat.completions.create(
#     # Replace with Model ID
#     model = "deepseek-v3-2-251201",
#     messages = [
#         {"role": "user", "content": "我要是想将一篇小红书爆款笔记裂变出30篇出来， 有什么办法能避免同质化， 有足够的差异性"},
#     ],
# )
#
# print(completion.choices[0].message.content)







