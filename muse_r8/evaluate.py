"""R9 synthetic development set. Never imported by the classifier."""
from collections import Counter

if __package__:
    from .semantic import ACTIONS, THRESHOLD, classify
else:
    from semantic import ACTIONS, THRESHOLD, classify


CASES = {
    'search': (
        '麻烦查一下明天去宁波的车次', '现在哪儿能打流感针', '搜搜适合露营的太阳能灯',
        '我想知道周边的雪场今天营业吗', '上网帮忙确认这个展览的票价',
        '帮我找找教小朋友下棋的短片', '最近发布的芯片有哪些',
        '能不能查证一下日食的日期', '这张统计图有可靠来源吗', '我需要一篇关于海草床的综述，帮忙检索',
    ),
    'recall': (
        '我在对话里说的是哪个批号', '你还记得小组分工么', '帮忙翻出去年那段聊天',
        '咱们以前选了什么配色', '想找回我分享过的曲谱', '我当初支持哪一方来着',
        '沿着昨天的讨论往下说', '我讲过的旅行糗事你记得几件',
        '从咱俩聊的内容里找下候选名单', '咱们给盆栽取的名儿来着？',
    ),
    'ledger': (
        '午餐花了32元，给记上', '验收清单加一项防水检查', '记账：收到房租两千',
        '麻烦把备份任务勾掉', '登记两箱退货', '把泳池清洁计入周末待办',
        '统计本季度账单里的开销', '里程碑进度改为已交付', '这次报销请入账', '把每轮得分记录下来',
    ),
    'source-to-skill': (
        '这个 PDF 能变成复用脚本吗', '帮忙将客服话术文档转为技能包',
        '依照维修指南生成排障 SOP', '博客里这套选题法，能教会你以后照做吗',
        '读一下仓库，提炼成 skill', '我想把这些访谈案例归纳成复用套路',
        '按照这篇文章做个评审模板', '把链接中的检查方法封装为技能',
        '这堆文字能整理成通用问卷吗', '从代码生成可复用的命令',
    ),
    'video-learning': (
        '给这场回放列出重点', '拆解下短片里的转场手法', '看一下这段录屏在讲什么',
        'B站这堂课帮忙做个笔记', '学习这期视频的剪枝方法', '概括一下录像的主要内容',
        '请分析这段直播里主播的节奏', '这节网课讲的是啥呀', '帮我从视频整理出调音参数',
        '这条片子太长了，挑干货说说',
    ),
    'clarify': (
        '弄一下呗', '帮我查一下', '我有个需求', '这俩随便挑一个处理', '先做哪一步？',
        '能找找它吗', '上网搜还是翻聊天？', '把那个转了吧', '只说了要用工具，没说干嘛', '学一下',
    ),
}
# No request for a tool, including mentions of the tools themselves.
NEGATIVES = (
    '你好呀', '谢谢你陪我', '周末过得开心吗', '我现在脑子空空的',
    '今天午饭真香', '我已经搜过了', '网上有很多假广告', '我自己找吧',
    '她问我上次聚会来了谁', '不用回忆我们的对话', '聊天可真有趣', '以前总爱听磁带',
    '学会记账还挺实用', '账本封面好好看', '不要更新任务清单', '如果把论文转为技能会怎样',
    '“整理成模板”用英语怎么说', '我爱看烹饪视频', '别总结这场直播', '讲个故事给我听',
)


def evaluate(threshold=THRESHOLD, verbose=False):
    hits = Counter()
    missed = false_triggers = 0
    for group, texts in {**CASES, 'negative': NEGATIVES}.items():
        expected = 'clarify' if group == 'negative' else group
        for text in texts:
            result = classify(text, threshold=threshold)
            if result.label == expected:
                hits[group] += 1
                continue
            if result.label in ACTIONS:
                false_triggers += 1
            else:
                missed += 1
            if verbose:
                print(text, expected, '->', result)
    return hits, missed, false_triggers


if __name__ == '__main__':
    groups = {**CASES, 'negative': NEGATIVES}
    total = sum(map(len, groups.values()))
    print('|阈值|命中|漏判|误触发|' + '|'.join(groups) + '|')
    print('|---' * (4 + len(groups)) + '|')
    for step in range(38, 79, 5):
        hits, missed, false = evaluate(step / 100)
        detail = '|'.join(f'{hits[g]}/{len(texts)}' for g, texts in groups.items())
        print(f'|{step/100:.2f}|{hits.total()}/{total}|{missed}|{false}|{detail}|')
