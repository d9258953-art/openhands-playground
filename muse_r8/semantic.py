"""Stateless intent proposals only. No storage or execution layer."""
import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    label: str
    score: float
    reason: str


ALIASES = {
    '记住': '记下来|记下|记着|存下来|存下|保存|记牢|牢记|记一笔|收录',
    '忘掉': '忘了吧|删除|删掉|删去|清除|抹去|移除|清掉',
    '回想': '想想|回忆|回顾|想一想|查查|翻翻',
    '之前': '上次|以前|先前|过去|当时',
    '偏好': '喜好|习惯|口味',
    '以后': '今后|往后|下次|从今往后',
    '记忆': '长期记录|记忆库|档案',
}
EXAMPLES = {
    'store': ('记住', '帮我记住我的偏好', '放进记忆里', '以后都按这个来', '留到以后用'),
    'recall': ('回想', '回想我的', '你还记得吗', '我之前说过什么', '我的偏好是什么', '之前怎么说的'),
    'forget': ('忘掉', '把我的偏好忘掉', '从记忆里忘掉这条', '把这条从记忆中移走'),
    'ignore': ('我记住了', '我忘掉了', '我还记得', '记住单词', '忘掉烦恼', '记忆力'),
}
ACTIONS = set(EXAMPLES) - {'ignore'}


def normalize(text):
    for target, pattern in ALIASES.items():
        text = re.sub(pattern, target, text)
    return re.sub(r'[^\w]', '', text)


def grams(text):
    return {text[i:i+n] for n in (1, 2, 3) for i in range(len(text)-n+1)}


CENTERS = {label: [grams(s) for s in examples] for label, examples in EXAMPLES.items()}


def similarity(query, center):
    # Asymmetric coverage discounts new payload words, without ignoring them entirely.
    overlap = query & center
    return len(overlap) / (0.75 * len(center) + 0.25 * len(query))


def rank(normalized):
    query = grams(normalized)
    ranked = sorted(((max(similarity(query, c) for c in centers), label)
                     for label, centers in CENTERS.items()), reverse=True)
    return ranked


def classify(text, *, has_referent=False, threshold=0.53):
    raw = re.sub(r'\s+', '', unicodedata.normalize('NFKC', text))
    if re.search(r'''[“”「」‘’"']|(?:他|她|朋友|老师|同事)(?:说|让|问)|转述|举例|翻译''', raw):
        return Decision('ignore', 0, 'reported')
    if re.search(r'别|不记|不删|不保存|不忘|不要|不用|无需|不必|不能|禁止|不是|不想|不许', raw):
        return Decision('ignore', 0, 'negated')
    if re.search(r'文件|照片|文档|图片|硬盘|缓存|网页|视频|草稿', raw):
        return Decision('ignore', 0, 'other domain')
    if re.search(r'要不要|是否|也许|或许|假如|如果', raw):
        return Decision('clarify', 0, 'hypothetical')
    normalized = normalize(raw)
    ranked = rank(normalized)
    (score, label), (second, _) = ranked[:2]
    if score < 0.32 or label == 'ignore':
        return Decision('ignore', score, 'weak or negative example')
    if score < threshold or score - second < 0.10:
        return Decision('clarify', score, 'weak or competing evidence')
    if not has_referent and re.fullmatch(
            r'(?:请|帮我|把|你|这条|那条|这件事|它|这个)*(?:记住|忘掉|回想|以后都按这个来)'
            r'(?:吧|一下|它|这个|这条|那条|这件事|了)*', normalized):
        return Decision('clarify', score, 'missing referent')
    return Decision(label, score, 'prototype')
