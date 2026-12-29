import math
import re
import unittest

if __package__:
    from .evaluate import CASES, NEGATIVES, evaluate
    from .semantic import ACTIONS, EXAMPLES, classify, normalize
else:
    from evaluate import CASES, NEGATIVES, evaluate
    from semantic import ACTIONS, EXAMPLES, classify, normalize


class SemanticTests(unittest.TestCase):
    def test_routes(self):
        expected = {
            'search': '找个陶艺视频',
            'recall': '查找给我推荐过的电影',
            'ledger': '给值班清单加一项巡查',
            'source-to-skill': '把这篇文章转成技能',
            'video-learning': '拆解一下视频里的打光手法',
            'clarify': '怎么办才好呢',
        }
        self.assertEqual(set(expected), ACTIONS | {'clarify'})
        self.assertNotIn('clarify', ACTIONS)
        for label, text in expected.items():
            with self.subTest(text=text):
                self.assertEqual(classify(text).label, label)

    def test_veto(self):
        for text in ['不用保存我的偏好', '别 删掉这条', '她说记住我爱茶', '“忘掉地址”',
                     '删除照片', '我记住了', '我还记得', '记忆力', '天气晴', '',
                     '不要搜天气', '同事让我记账', '假如查一下位置呢', '翻译「请总结视频」']:
            with self.subTest(text=text):
                self.assertEqual(classify(text, has_referent=True).label, 'clarify')

    def test_mentions_are_not_requests(self):
        for text in ['这段视频真不错', '记账真难', '我找不到钥匙', '搜索引擎',
                     '今天怎么样', '我想找个人聊聊', '加上三']:
            with self.subTest(text=text):
                self.assertEqual(classify(text).label, 'clarify')

    def test_context(self):
        self.assertEqual(classify('搜一下').label, 'clarify')
        self.assertEqual(classify('搜一下', has_referent=True).label, 'search')
        self.assertEqual(classify('删掉它', has_referent=True).label, 'clarify')

    def test_competing_evidence(self):
        result = classify('请搜一下并总结视频', threshold=0)
        self.assertEqual(result.label, 'clarify')
        self.assertEqual(result.reason, 'competing evidence')

    def test_threshold_inclusive(self):
        text = '搜一下二手相机的行情'
        result = classify(text)
        self.assertEqual(result.label, 'search')
        self.assertEqual(classify(text, threshold=result.score), result)
        above = math.nextafter(result.score, math.inf)
        self.assertEqual(classify(text, threshold=above).label, 'clarify')

    def test_disjoint_sets(self):
        sentences = [s for groups in (EXAMPLES, CASES) for texts in groups.values() for s in texts]
        sentences.extend(NEGATIVES)
        canonical = {re.sub(r'\W', '', normalize(s)) for s in sentences}
        self.assertEqual(len(canonical), len(sentences))

    def test_development_guardrail(self):
        hits, missed, false_triggers = evaluate()
        self.assertEqual(false_triggers, 0)
        self.assertLessEqual(missed, 3)
        for label in ACTIONS:
            self.assertGreaterEqual(hits[label], 9)
