import unittest

if __package__:
    from .semantic import classify
else:
    from semantic import classify


class SemanticTests(unittest.TestCase):
    def test_paraphrases(self):
        for label, texts in {
            'store': ['记下我爱茶', '帮我保存我的喜好', '往后都照这个来'],
            'recall': ['我上次说了什么', '你还记得我吗', '回顾我的习惯'],
            'forget': ['清除我的口味', '把我的喜好抹去'],
        }.items():
            for text in texts:
                with self.subTest(text=text):
                    self.assertEqual(classify(text, has_referent=True).label, label)

    def test_veto(self):
        for text in ['不用保存我的偏好', '别 删掉这条', '她说记住我爱茶', '“忘掉地址”',
                     '删除照片', '我记住了', '我还记得', '记忆力', '天气晴', '']:
            with self.subTest(text=text):
                self.assertEqual(classify(text, has_referent=True).label, 'ignore')

    def test_context(self):
        self.assertEqual(classify('删掉它').label, 'clarify')
        self.assertEqual(classify('删掉它', has_referent=True).label, 'forget')

    def test_abstention(self):
        for text in ['是否记下地址', '记住还是忘掉', '记住']:
            with self.subTest(text=text):
                self.assertEqual(classify(text).label, 'clarify')

    def test_threshold(self):
        result = classify('记下地址')
        self.assertEqual(result.label, 'store')
        self.assertEqual(classify('记下地址', threshold=result.score).label, 'store')
        self.assertEqual(classify('记下地址', threshold=result.score + .01).label, 'clarify')
