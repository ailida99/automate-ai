"""意图识别。

三层兜底，尽量避免用户换个说法就识别不出来：
1. 规则打分，命中明确关键词时直接给出结果；
2. 大模型返回的意图，能覆盖同义表达；
3. 规则和大模型都没把握时，用 Embedding 把用户句子和每个意图的示例句
   做向量相似度比较，取最接近的一类。
"""

from __future__ import annotations

import math
import re
import threading
from typing import Any

INTENTS = ("recommend", "compare", "detail", "knowledge", "general")

_FULLWIDTH = str.maketrans("０１２３４５６７８９", "0123456789")


def normalize(message: str) -> str:
    text = (message or "").translate(_FULLWIDTH).lower()
    text = re.sub(r"\s+", "", text)
    return text


# (正则, 权重)。权重越高说明信号越明确。
_RULES: dict[str, tuple[tuple[str, int], ...]] = {
    "compare": (
        (r"对比|比较|比一比|pk|二选一", 3),
        (r"哪个更|哪个好|哪个划算|哪个值|选哪个|怎么选", 2),
        (r"区别|差别|差异|有什么不同", 2),
        (r"(和|与|跟).{0,12}(比|对比)", 1),
    ),
    "detail": (
        (r"参数|配置|详情|详情页|配置表", 3),
        (r"多少钱|价格|报价|落地价|优惠|裸车", 2),
        (r"介绍一下|介绍下|讲讲这|说说这|这车怎么样|这款车怎么样|这车如何", 2),
        (r"续航多少|多少公里|轴距|尺寸|长宽高|马力|扭矩", 2),
        (r"有没有现车|提车|试驾", 1),
    ),
    "recommend": (
        (r"推荐|选购|选车|挑一|帮我选|帮我挑|给点建议|给个建议", 3),
        (r"买什么|买哪|买台|买辆|想买|要买|换车|入手|准备买", 3),
        (r"哪款好|哪款合适|什么车好|有什么车|有哪些车|有什么选择", 2),
        (r"预算|价位|多少万|万以内|万左右", 2),
        (r"通勤|代步|家用|带娃|接送|长途|自驾|上下班|一家|全家", 1),
        (r"适合我|适合新手|第一台车|第一辆车", 2),
    ),
    "knowledge": (
        (r"保养|质保|保修|保险|购置税|上牌|年检|保值", 3),
        (r"充电|快充|慢充|充电桩|家充", 2),
        (r"油耗|电耗|能耗|续航|电池|衰减|冬季|冬天", 2),
        (r"为什么|怎么算|原理|有什么区别|注意事项|怎么保养|多久保养", 2),
        (r"政策|补贴|新规|胎压|轮胎|空调|热泵", 1),
    ),
    "general": (
        (r"^(你好|您好|hi|hello|在吗|在不在|谢谢|多谢|好的|ok)", 3),
        (r"你是谁|你能做什么|你会什么|介绍下你自己", 2),
    ),
}

# 明确在对比两款车时，允许规则覆盖模型判断。
_HARD_COMPARE = re.compile(
    r"(对比|比较|比一比|哪个更好|哪个好|怎么选).{0,20}(\d+|[a-z]+\d+|[\u4e00-\u9fa5]{2,6}\s?\d+).{0,10}(和|与|跟|、|,).{0,20}"
)


def rule_intent(message: str) -> tuple[str, int]:
    """按关键词打分，返回 (意图, 分数)。"""

    text = normalize(message)
    if not text:
        return "general", 0
    if _HARD_COMPARE.search(text):
        return "compare", 5

    scores: dict[str, int] = {}
    for intent, rules in _RULES.items():
        score = 0
        for pattern, weight in rules:
            if re.search(pattern, text):
                score += weight
        scores[intent] = score

    best_intent = max(scores, key=lambda key: scores[key])
    best_score = scores[best_intent]
    if best_score == 0:
        return "general", 0
    return best_intent, best_score


# 每类意图的准备示例句。用户说法越接近某一组，就越可能属于该类。
EXEMPLARS: dict[str, tuple[str, ...]] = {
    "recommend": (
        "预算十五万左右，帮我推荐一辆家用车",
        "我刚拿驾照，想买台好开的车，有什么建议",
        "家里三口人，平时上下班代步，买什么车合适",
        "二十万以内想要空间大一点的SUV",
        "帮我挑一台省心省油的车",
        "想换车了，主要跑长途，有什么选择",
        "给我推荐几款适合年轻人的车",
        "想买辆七座车，全家出去玩用",
        "手上有二十万，纠结买电车还是混动",
        "第一次买车，预算不多，求个方向",
    ),
    "compare": (
        "这两款车哪个更值得买",
        "帮我对比一下星河S1和星河S2",
        "S1和S2有什么区别",
        "它们俩哪个空间更大",
        "把这两台车放在一起比比",
        "同样是二十万，这两台怎么选",
        "对比一下这两款车",
        "这两台哪个更划算",
    ),
    "detail": (
        "星河S1有哪些配置",
        "这车多少钱",
        "介绍一下这台车",
        "S2的续航和动力是多少",
        "这款车有什么亮点",
        "它的参数怎么样",
        "最低配落地大概多少",
        "这车轴距多长",
        "帮我看看这台车的配置表",
    ),
    "knowledge": (
        "冬天电车续航会掉多少",
        "纯电和插混有什么区别",
        "电车保养一次大概多少钱",
        "家里怎么装充电桩",
        "新能源车购置税怎么算",
        "为什么冬天充电变慢",
        "混动车需要经常充电吗",
        "电池质保一般多久",
        "跑高速电耗为什么高",
        "轮胎多久换一次",
    ),
    "general": (
        "你好",
        "你是谁",
        "谢谢",
        "在吗",
        "你能做什么",
        "今天天气不错",
    ),
}

_exemplar_vectors: dict[str, list[list[float]]] | None = None
_query_cache: dict[str, str] = {}
_lock = threading.Lock()


def _cosine(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


def _load_exemplars(provider: Any) -> dict[str, list[list[float]]]:
    global _exemplar_vectors
    if _exemplar_vectors is not None:
        return _exemplar_vectors

    labels: list[str] = []
    texts: list[str] = []
    for intent, samples in EXEMPLARS.items():
        for sample in samples:
            labels.append(intent)
            texts.append(sample)
    vectors = provider.embed_texts(texts)
    grouped: dict[str, list[list[float]]] = {}
    for label, vector in zip(labels, vectors):
        grouped.setdefault(label, []).append(vector)
    _exemplar_vectors = grouped
    return grouped


def semantic_intent(message: str, min_score: float = 0.70, min_margin: float = 0.02) -> str | None:
    """用向量相似度判断意图，Embedding 不可用时返回 None。"""

    text = normalize(message)
    if not text:
        return None
    with _lock:
        cached = _query_cache.get(text)
    if cached:
        return cached

    try:
        from app.rag.embedding import EmbeddingProvider

        provider = EmbeddingProvider()
        if not provider.available:
            return None
        grouped = _load_exemplars(provider)
        vector = provider.embed_texts([message])[0]
    except Exception:
        return None

    scored = []
    for intent, vectors in grouped.items():
        best = max(_cosine(vector, item) for item in vectors)
        scored.append((best, intent))
    scored.sort(reverse=True)

    best_score, best_intent = scored[0]
    second_score = scored[1][0] if len(scored) > 1 else 0.0
    if best_score < min_score or best_score - second_score < min_margin:
        return None
    with _lock:
        if len(_query_cache) > 256:
            _query_cache.clear()
        _query_cache[text] = best_intent
    return best_intent


def classify_intent(
    message: str,
    llm_intent: str | None = None,
    pending_intent: str | None = None,
) -> tuple[str, str]:
    """返回 (意图, 判定来源)，来源用于排查问题。"""

    rule_result, rule_score = rule_intent(message)
    if rule_score >= 5:
        return rule_result, "rule"

    if llm_intent in INTENTS:
        return str(llm_intent), "llm"

    if rule_score >= 3:
        return rule_result, "rule"

    semantic = semantic_intent(message)
    if semantic:
        return semantic, "semantic"

    if rule_score >= 1:
        return rule_result, "rule"

    text = normalize(message)
    if pending_intent in INTENTS and len(text) <= 15:
        return str(pending_intent), "context"

    return "general", "fallback"
