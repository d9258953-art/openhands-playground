import math
import tempfile
import unittest
from dataclasses import asdict, replace
from pathlib import Path

from muse_r8.hybrid import Evidence, Hybrid, Thresholds, decide
from muse_r8.prototypes import Prototypes, TEXTS, lexical_encoder
from muse_r8.semantic import ACTIONS, EXAMPLES, normalize
from muse_r8.benchmark import load, metrics
from muse_r8.evaluate import CASES


class HybridTests(unittest.TestCase):
    def test_guard_before_any_action(self):
        h = Hybrid.simulation()
        for text in ('切勿删掉我的昵称', '如果请你保存我的偏好', '他问记住我的名字',
                     '【请记下我喜欢星星】', '记住我爱收藏照片', '删除我的生日提醒',
                     '记下我喜欢画画然后忘掉', '删掉我的学校？', '请记住我爱忘掉过去', ''):
            with self.subTest(text=text):
                r = h.classify(text, has_referent=True)
                self.assertEqual(r.path, 'guard')
                self.assertNotIn(r.label, ACTIONS)

    def test_referent(self):
        h = Hybrid()
        self.assertEqual(h.classify('请 删 掉 这件事').label, 'clarify')
        self.assertEqual(h.classify('请删掉这件事', has_referent=True).label, 'forget')
        self.assertEqual(h.classify('放进记忆里').label, 'clarify')

    def test_missing_and_wrong_weights(self):
        with tempfile.TemporaryDirectory() as folder:
            for error in ('FileNotFoundError', 'ValueError'):
                h = Hybrid(model_dir=folder)
                self.assertEqual(h.classify('记下我的职业').label, 'store')
                r = h.classify('帮我存下我的喜好')
                self.assertEqual((r.label, r.reason), ('ignore', 'init:' + error))
                Path(folder, 'model.safetensors').write_text('invalid')

    def test_bad_query_embedding(self):
        texts = set().union(*TEXTS.values())
        for vector in ((0, 0), (1,), (math.nan, 0), (1, math.inf), None):
            h = Hybrid(encoder=lambda text: (1, 0) if text in texts else vector)
            self.assertIsNotNone(h.bank)
            r = h.classify('帮我存下我的喜好')
            self.assertEqual((r.path, r.label), ('rules_only', 'ignore'))
            self.assertTrue(r.reason.startswith('encode:'))

    def test_centers(self):
        bank = Prototypes(lexical_encoder())
        for v in bank.centers.values():
            self.assertAlmostEqual(math.hypot(*v), 1)
        for text in TEXTS['unrelated'] + TEXTS['negative']:
            self.assertAlmostEqual(bank.scores(text)['nearest_negative'], 1)

    def test_three_routes_and_trace(self):
        t = Thresholds(.55, .45, .03, .8)
        h = Hybrid.simulation()
        for text, path in [('请记住我的称呼', 'r7'), ('帮我存下我的喜好', 'r8')]:
            r = h.classify(text, thresholds=t)
            self.assertEqual((r.label, r.path), ('store', path))
            self.assertNotIn(text, str(asdict(r)))
        r = h.classify('保存我的生日', thresholds=replace(t, margin=.02, rescue_extra=.02))
        self.assertEqual(r.path, 'centroid')
        self.assertEqual(h.classify('保存我的生日', thresholds=t).reason, 'weak_support')

    def test_veto_even_strong_rules(self):
        t = Thresholds()
        scores = dict(store=.92, recall=.2, forget=.1, negative=.1, unrelated=.1,
                      nearest_negative=.3)
        e = Evidence('custom', rule='store', scores=scores)
        for key in ('negative', 'unrelated', 'nearest_negative'):
            r = decide(replace(e, scores={**scores, key: t.veto}), t)
            self.assertEqual(r.reason, 'negative_too_close')
        for change, reason in [({'store': .79}, 'weak_center'),
                               ({'recall': .83}, 'insufficient_margin')]:
            self.assertEqual(decide(replace(e, scores={**scores, **change}), t).reason, reason)
        weak = replace(e, rule='', cue='store', r8=.9, top='store', gap=.01)
        for case in (weak, replace(weak, top='forget', gap=.2)):
            self.assertEqual(decide(case, t).reason, 'r8_conflict')
        with self.assertRaises(ValueError):
            Thresholds(margin=math.nan)


class EvaluationTests(unittest.TestCase):
    def test_separation(self):
        seen = {normalize(t) for g in (TEXTS, EXAMPLES) for row in g.values() for t in row}
        seen.update(normalize(t) for _, _, t in CASES)
        for name in ('tune', 'validation'):
            for _, _, text in load(name):
                self.assertNotIn(normalize(text), seen, text)
                seen.add(normalize(text))

    def test_wrong_action_is_false_trigger(self):
        stats = metrics([('store', False, ''), ('ignore', False, '')], ['forget', 'clarify'])
        self.assertEqual((stats['hits'], stats['fp'], stats['rejected']), (0, 1, 1))
