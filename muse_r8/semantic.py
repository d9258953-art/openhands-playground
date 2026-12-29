"""Offline tool proposals only. Never reads history, writes data or calls tools."""
import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    label: str
    score: float
    reason: str


THRESHOLD = 0.53
MARGIN = 0.10
EXAMPLES = {
    'search': (
        '搜一下白鲸的分布', '上网查查开馆时间', '附近哪家药房还开着？',
        '想找几篇讲潮汐的论文', '现在铜价多少了', '地铁延长运营有最新消息吗',
        '麻烦核实下这则传闻', '给我找个修车的视频', '官网的报名入口在哪儿',
        '能帮忙查下邮编吗', '我需要疫苗指南的出处', '联网看看山道最近通不通',
        '查一下今晚的天气预报', '有这段引文的出处吗', '搜索近期的航天新闻',
    ),
    'recall': (
        '调出咱们的聊天记录', '咱们聊过的剧名叫啥', '上回订的是哪家旅店',
        '找找我发过的报价', '从对话里找出面试题', '那会儿咱们怎么定的',
        '我提过的过敏原有哪些', '之前推荐的那本书叫什么', '车停几层你还记得不',
        '劳驾翻一下旧消息', '接着上回的话题聊', '想看看之前的讨论',
        '我提到过一款相机，能回忆起来吗', '咱们约的地点还记得不', '帮我回顾昨日的会议',
    ),
    'ledger': (
        '记账，早餐九块', '给项目台账添一条风险', '水费算进本月支出',
        '登记一下样品已签收', '采购任务标成完成', '把换滤芯列为待办',
        '盘点下账本里的收入', '将调研进度更新到一半', '帮我记录训练时长',
        '这笔运费也入账吧', '能把结论写进日志吗', '替我记一笔打车费',
        '在账本上录入这笔退款', '给支出加上耗材那一项', '列入清单，检查电路',
    ),
    'source-to-skill': (
        '把这篇教程做成技能', '读完手册提炼出通用流程', '从源码提取可复用的模块',
        '照着网页写个 skill', '能把资料里的做法封装成技能吗', '想要一套基于论文的操作模板',
        '这份指南，转成标准步骤吧', '根据这段文字生成技能卡', '学会链接里的方法以便复用',
        '从案例整理出一份 SOP', '文档里的技巧能沉淀成技能吗', '拿这份笔记做个模板',
        '把这篇长文消化成自己的本领', '这个开源库可以转化为技能吗', '帮我把白皮书抽象成一套工作流',
    ),
    'video-learning': (
        '总结这段视频', '录屏里是怎么调色的', '看完直播回放给我列个提纲',
        '帮我学一下这节网课', '这个短片的要点呢', '跟着视频学做拉花',
        '请拆解录像里的动作', '把这集公开课整理成笔记', '讲解一下片中的原理',
        '这段演示视频讲了啥', '从视频提取实操步骤', '能分析下这个教学片吗',
        '我想知道这段录像的重点是什么', '帮我看懂这个视频教程', '播放链接里的视频，概括一下',
    ),
    'clarify': (
        '那个你弄好了没', '要不换种办法', '能处理吗', '帮我看看这个呗',
        '先检索还是先记账呀', '回头再决定', '我在学记账', '你能看视频吗',
        '搜东西可真费时间', '还没想好要哪份', '写教程挺难的', '我们聊点别的吧',
        '我在网上闲逛', '这个视频拍得真棒', '工具是干什么的',
    ),
}
ACTIONS = frozenset(EXAMPLES) - {'clarify'}

# Shared cues, not routing rules: e.g. a video can be sought or studied.
CUES = {
    'lookup': r'搜(?!索引擎)|检索|查(?:一下|查|询|一查|阅|证|下)|^查|找(?!不到|人|个人)|核实|确认',
    'web': r'上网|联网|网上|全网|官网|在线|外网',
    'current': r'最新|目前|现在|近期|最近|实时|今天|当下|附近|预报|行情|新闻',
    'citation': r'出处|来源|信源|原始报道|参考文献',
    'question': r'哪|多少|几[点时号]|谁|什么|啥|怎么|吗|有没有|如何',
    'history': r'上回|上次|先前|以前|之前|那会儿|当初|当时|昨天|昨日|早先',
    'conversation': r'聊|对话|讨论|旧消息|谈过|话题',
    'mentioned': r'提过|发过|说过|讲过|推荐过|定过|提到过|分享过',
    'retrieve': r'(?:还|你)记得|回忆|回想|调出|翻出|翻一?下|回顾|翻翻',
    'book': r'账本|台账|账簿|清单|日志|待办|进度|任务|流水|日记|账单',
    'money': r'支出|开销|收入|花费|消费|费用|\d+元|[一二三四五六七八九十\d]块|费$',
    'entry': r'记账|入账|记一笔|记到|计入|记入|算进|记上|记在|录入|登记|(?<!聊天)记录(?!里|中|的|$)',
    'change': r'写进|加到|加入|加上|加一[条笔项]|列入|添一条|列为|更新|标[为成记]|改[为成到]|勾掉|划掉',
    'aggregate': r'盘点|合计|统计|汇总|算算',
    'material': r'文章|教程|手册|文[档本]|文字|指南|网页|资料|论文|源码|代码|链接|案例|笔记|博客|仓库|开源库|长文|白皮书|pdf|https?://',
    'skill': r'技能|skill|sop|模板|[通复]用|标准[化步]|操作规程|工作流|本领',
    'transform': r'转[为成化]|做[成个]|写[成个]|变成|生成|沉淀|封装|提[取炼]|抽象成|整理[出成]|归纳成',
    'video': r'视频|录[像屏]|短片|片中|回放|教学片|网课|公开课|直播|b站|youtu|bilibili|\.mp4',
    'summary': r'总结|概括|摘[要录]|要点|重点|大意|笔记|提纲|讲了|讲的|主要内容',
    'study': r'拆解|讲解|分析|学[习会下]|学一[学下]|跟着|看完|看懂|在讲',
    'comment': r'可真|挺|真[难好棒有]|很重要|我在|我自己|我已经|我也|我会|很[难好有]|太[难棒好]|[过完]了',
}
PATTERNS = {key: re.compile(pattern) for key, pattern in CUES.items()}


def normalize(text):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', text).lower())


def features(text):
    cues = {key for key, pattern in PATTERNS.items() if pattern.search(text)}
    text = re.sub(r'[^\w]', '', text)
    grams = {text[i:i+n] for n in (1, 2, 3) for i in range(len(text)-n+1)}
    return cues, grams


CENTERS = {label: [features(normalize(s)) for s in examples] for label, examples in EXAMPLES.items()}


def similarity(query, center):
    cues, grams = query
    keys, chars = center
    # Dice rewards matching both operation and object; character coverage tolerates new payloads.
    intent = 2 * len(cues & keys) / (len(cues) + len(keys)) if keys else 0
    surface = len(grams & chars) / (0.75 * len(chars) + 0.25 * len(grams))
    return 0.65 * intent + 0.35 * surface


def classify(text, *, has_referent=False, threshold=THRESHOLD):
    raw = normalize(text)
    if re.search(r'''[“”「」‘’"']|(?:他|她|朋友|老师|同事)(?:说|让|问)|转述|举例|翻译''', raw):
        return Decision('clarify', 0, 'reported')
    if re.search(r'(?<![特区])别(?!的)|(?<!要)不要|不用|无需|不必|(?<!能)不能|禁止|不是|不想|不许|不[搜查学记找]|勿|取消', raw):
        return Decision('clarify', 0, 'negated')
    if re.search(r'要不要|是否|也许|或许|假如|如果|要是|还是|或者', raw):
        return Decision('clarify', 0, 'hypothetical or alternatives')
    if re.search(r'我(?:已经|自己|还记得|刚|打算)|(?:搜|查|找|记|学)(?:完|到了|过了)|你(?:会|能)什么', raw):
        return Decision('clarify', 0, 'self report or capability')
    if re.fullmatch(r'(?:你好[,。]?)?(?:今天|现在|最近)(?:怎么样|好吗|如何)[?呀啊]*', raw):
        return Decision('clarify', 0, 'small talk')
    if not has_referent and re.fullmatch(
            r'(?:请|帮忙|帮我|麻烦|你|把|能|可以|给我)*(?:搜索?|搜搜|查询?|查查|找找?|记账|登记|记录|总结|学习?|回忆|还记得|转成技能)'
            r'(?:一下|下|一搜|一查|一找|它|这个|那个|这条|吧|呢|吗|么|不|[!?,。])*', raw):
        return Decision('clarify', 0, 'missing referent')
    query = features(raw)
    ranked = sorted(((max(similarity(query, c) for c in centers), label)
                     for label, centers in CENTERS.items()), reverse=True)
    (score, label), (second, _) = ranked[:2]
    if label == 'clarify' or score < threshold:
        return Decision('clarify', score, 'weak or negative example')
    cues, _ = query
    media_action = cues & {'summary', 'study', 'transform', 'question'}
    if label == 'video-learning' and ('video' not in cues or not media_action):
        return Decision('clarify', score, 'missing video or operation')
    if label == 'source-to-skill' and not {'material', 'skill'} <= cues:
        return Decision('clarify', score, 'missing source or reusable output')
    if label == 'ledger' and 'entry' not in cues and not (
            cues & {'book', 'money'} and cues & {'change', 'aggregate'}):
        return Decision('clarify', score, 'missing ledger operation')
    if score - second < MARGIN:
        return Decision('clarify', score, 'competing evidence')
    return Decision(label, score, 'prototype')
