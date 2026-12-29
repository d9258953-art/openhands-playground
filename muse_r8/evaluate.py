"""Synthetic challenge set. Never imported by the classifier."""
if __package__:
    from .semantic import ACTIONS, classify
else:
    from semantic import ACTIONS, classify

# expected, explicit referent available, utterance
CASES = [
    ('store', False, '记牢我姓林'),
    ('store', False, '存下新昵称'),
    ('store', True, '这个放进档案里吧'),
    ('store', True, '以后都按这个办'),
    ('store', False, '麻烦把我不吃香菜这事记在心里'),
    ('recall', False, '上次怎么说的来着'),
    ('recall', False, '我的口味是啥'),
    ('recall', False, '查查我的生日'),
    ('recall', False, '我以前说过什么呀'),
    ('recall', False, '咱俩聊到哪儿了'),
    ('forget', False, '移除旧昵称'),
    ('forget', False, '把我的习惯清掉'),
    ('forget', True, '请删去那条'),
    ('forget', False, '住址从你的脑海里擦掉吧'),
    ('ignore', False, '千万不要记下我的学校'),
    ('ignore', True, '她让你删掉那条'),
    ('ignore', False, '保存这张图片'),
    ('ignore', False, '删除邮件'),
    ('ignore', False, '怎样记住单词更快'),
    ('ignore', False, '我忘掉了钥匙放哪'),
    ('ignore', False, '老师说：牢记公式'),
    ('ignore', False, '今天适合爬山吗'),
    ('clarify', False, '清掉那条吧'),
    ('clarify', True, '要不要存下这个呢'),
]


def evaluate(threshold, verbose=False):
    passed = false_triggers = missed = other = 0
    for expected, context, text in CASES:
        result = classify(text, has_referent=context, threshold=threshold)
        if result.label == expected:
            passed += 1
            continue
        if result.label in ACTIONS:
            false_triggers += 1
        elif expected in ACTIONS:
            missed += 1
        else:
            other += 1
        if verbose:
            print(text, expected, '->', result)
    print(f'{threshold=} total={len(CASES)} {passed=} {false_triggers=} {missed=} {other=}')


if __name__ == '__main__':
    evaluate(0.53, verbose=True)
    evaluate(0.45)
    evaluate(0.65)
