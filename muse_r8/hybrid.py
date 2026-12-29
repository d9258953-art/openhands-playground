"""Conservative memory proposals. No side effects; log asdict(result), not text."""
import math
import re
import unicodedata
from dataclasses import astuple, dataclass, field

from .prototypes import NEGATIVE, Prototypes, bge_encoder, lexical_encoder
from .semantic import normalize, rank


@dataclass(frozen=True)
class Thresholds:
    r8: float = .57
    center: float = .80
    margin: float = .10
    veto: float = .78
    r8_gap: float = .10
    rescue_floor: float = .32
    rescue_extra: float = .06

    def __post_init__(self):
        if not all(math.isfinite(v) and 0 < v <= 1 for v in astuple(self)):
            raise ValueError('invalid threshold')


@dataclass(frozen=True)
class Evidence:
    mode: str
    guard: str = ''
    rule: str = ''
    cue: str = ''
    top: str = ''
    r8: float = 0
    gap: float = 0
    scores: dict = field(default_factory=dict)
    error: str = ''


@dataclass(frozen=True)
class Result:
    label: str
    path: str
    reason: str
    evidence: Evidence
    thresholds: Thresholds


# Anchored subset, not a port of unavailable historical R7 code.
ATTRIBUTE = r'(?:新|旧)?(?:昵称|名字|姓名|生日|住址|地址|学校|职业|偏好|喜好|口味|习惯|爱好|称呼|家乡|城市|时区|饮食偏好)'
FIELD = rf'(?:我的?)?{ATTRIBUTE}'
REF = r'(?:这条|那条|这件事|那件事|这个|那个|它)'
FACT = r'我(?:叫|姓|住在|喜欢|爱吃|爱喝|偏爱|爱|来自)[\u4e00-\u9fff]{1,8}'
VERBS = {'store': '记住|记下|记牢', 'forget': '忘掉|删除|删掉', 'recall': '回想|回忆'}


def guard(raw):
    if not raw or len(raw) > 128:
        return 'invalid_length'
    if re.search(r'''[“”「」『』‘’"'《》`:]|转述|举例|翻译|台词|原话|(?:他|她|别人|同事|老师|朋友)(?:说|让|问)''', raw):
        return 'reported'
    if re.search('要不要|是否|如果|假设|假如|也许|或许|倘若|要是|可不可以', raw):
        return 'hypothetical'
    if re.search('别|不|勿|禁止|拒绝|无需|没|取消|算了|千万', raw):
        return 'negated'
    if re.search('文件|邮件|照片|视频|图片|相册|文档|网页|草稿|硬盘|缓存|账号|密码|联系人|名片|订单|单词|公式|歌词|记忆力', raw):
        return 'other_domain'
    if re.search(r'[,;。!?、]|还是|或者|然后|同时|并且|但是|只是|测试|怎么才能|能否|开玩笑|叫[你他她]|让[你他她]|的意思|这句话|说过要', raw.rstrip('。!?')):
        return 'ambiguous'
    return ''


def candidate(raw, context):
    """Return (rule, action cue, stop reason). Never infer permission from context."""
    body = re.sub(r'^(?:麻烦你?|劳驾|请你?)?(?:帮我|替我)?', '', raw.rstrip('。!?'))
    body = re.sub(r'(?:一下|吧|呀|呢|啊|来着)+$', '', body)
    obj = f'(?:{FIELD}|{REF})'
    normalized = normalize(body)
    if not context and (re.fullmatch(r'记住|回想|忘掉|放进记忆里|从记忆[里中]忘掉', normalized)
                        or re.search(REF, body)):
        return '', '', 'missing_referent'
    if re.fullmatch(rf'你还记得{obj}吗|我的{ATTRIBUTE}是什么|我(?:之前|上次)说过什么', body):
        return 'recall', 'recall', ''
    if (raw.rstrip('。!').endswith('?') or body.endswith('吗') or
            len(re.findall('记住|忘掉|回想', normalized)) > 1):
        return '', '', 'ambiguous'
    for label, verbs in VERBS.items():
        target = f'(?:{obj}|{FACT})' if label == 'store' else obj
        if re.fullmatch(rf'(?:{verbs})(?:一下)?{target}|把{target}(?:{verbs})', body):
            return label, label, ''
    # Weaker cue + object require both R8 evidence and semantic confirmation.
    if re.fullmatch(rf'(?:记住(?:一下)?(?:{obj}|{FACT})|把{obj}记住|(?:把?{obj})?放进记忆里|以后都按这个[来办])', normalized):
        return '', 'store', ''
    if re.fullmatch(rf'忘掉{obj}|(?:把?{obj})?从记忆[里中]忘掉(?:{obj})?|把{obj}忘掉', normalized):
        return '', 'forget', ''
    if re.fullmatch(rf'回想(?:一下)?{obj}|我的{ATTRIBUTE}(?:是啥|是什么)|(?:我)?之前(?:我)?(?:怎么说的|说了什么|说过什么)', normalized):
        return '', 'recall', ''
    return '', '', 'no_safe_object'


def decide(e, t):
    def result(label, path, reason):
        return Result(label, path, reason, e, t)

    if e.guard:
        clarify = e.guard in ('missing_referent', 'hypothetical', 'ambiguous')
        return result('clarify' if clarify else 'ignore', 'guard', e.guard)
    if not e.scores:
        return result(e.rule or 'ignore', 'rules_only', e.error or 'no_model')
    label = e.rule or e.cue
    positive = e.scores[label]
    rival = max(v for k, v in e.scores.items() if k not in (label, 'nearest_negative'))
    if max(e.scores[k] for k in (*NEGATIVE, 'nearest_negative')) >= t.veto:
        return result('ignore', 'veto', 'negative_too_close')
    if positive < t.center:
        return result('ignore', 'veto', 'weak_center')
    if positive - rival < t.margin:
        return result('clarify', 'veto', 'insufficient_margin')
    if e.rule:
        return result(label, 'r7', 'rule_confirmed')
    if e.top != label or e.gap < t.r8_gap:
        return result('clarify', 'veto', 'r8_conflict')
    if e.r8 >= t.r8:
        return result(label, 'r8', 'similarity_confirmed')
    if (e.r8 >= t.rescue_floor and positive >= t.center + t.rescue_extra
            and positive - rival >= t.margin + t.rescue_extra):
        return result(label, 'centroid', 'strong_center_with_support')
    return result('clarify', 'veto', 'weak_support')


class Hybrid:
    defaults = Thresholds()

    def __init__(self, *, model_dir=None, encoder=None):
        if model_dir is not None and encoder is not None:
            raise ValueError('select one backend')
        self.mode = 'bge' if model_dir is not None else 'custom' if encoder is not None else 'rules'
        self.bank = None
        self.error = ''
        try:
            if model_dir is not None:
                encoder = bge_encoder(model_dir)
            if encoder is not None:
                self.bank = Prototypes(encoder)
        except Exception as exc:  # Isolate optional runtime; never log input or paths.
            self.error = 'init:' + type(exc).__name__

    @classmethod
    def simulation(cls):
        instance = cls(encoder=lexical_encoder())
        instance.mode = 'lexical'
        instance.defaults = Thresholds(.63, .36, .02, .80)
        return instance

    def evidence(self, text, *, has_referent=False):
        raw = re.sub(r'\s+', '', unicodedata.normalize('NFKC', text))
        reason = guard(raw)
        if reason:
            return Evidence(self.mode, guard=reason)
        rule, cue, stop = candidate(raw, has_referent is True)
        if stop:
            return Evidence(self.mode, guard=stop)
        (score, top), (second, _) = rank(normalize(raw))[:2]
        scores, error = {}, self.error
        if self.bank:
            try:
                scores = self.bank.scores(raw)
            except Exception as exc:
                error = 'encode:' + type(exc).__name__
        return Evidence(self.mode, '', rule, cue, top, score, score - second, scores, error)

    def classify(self, text, *, has_referent=False, thresholds=None):
        return decide(self.evidence(text, has_referent=has_referent), thresholds or self.defaults)
