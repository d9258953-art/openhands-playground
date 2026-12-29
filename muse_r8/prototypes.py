"""Self-authored prototypes; build once in memory or export with python -m."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from .semantic import grams, normalize

REVISION = '7999e1d3359715c523056ef9478215996d62a620'
SHA256 = '354763b9b1357bc9c44f62c6be2276321081ed2567773608c0d0785b61d5a026'
TEXTS = {
    'store': ('记住我的名字', '请记住我喜欢木雕', '记下我的饮食偏好', '请记住这件事',
              '把我的生日存入记忆', '请帮我保存我的住址', '把这条放进记忆里', '以后都按这个来吧'),
    'recall': ('你还记得我的生日吗', '回想我的偏好', '请回忆我的名字', '帮我查查我的住址',
               '我的昵称是什么', '上次我说了什么', '我之前是怎么说的', '翻翻我们之前的对话'),
    'forget': ('请忘掉我的名字', '忘掉这件事吧', '请删除我的生日', '把我的偏好删掉',
               '清除我的住址', '从记忆中删去这条', '请忘掉我的旧昵称', '把它从记忆里抹去'),
    'negative': ('别记住我的名字', '要是忘掉我的生日呢', '我记下了这件事', '我忘了他的昵称',
                 '请记住生词', '回忆我的童年', '忘掉我的痛苦', '他问我的偏好是什么'),
    'unrelated': ('保存我的名片', '删除我的相册', '查查我的快递', '清除浏览历史',
                  '我的电脑卡了', '帮我订票', '周末去看海', '怎样锻炼记忆力'),
}
NEGATIVE = ('negative', 'unrelated')


def lexical_encoder():
    """Deterministic surrogate, never used implicitly or for BGE calibration."""
    vocab = sorted({g for group in TEXTS.values() for t in group for g in grams(normalize(t))})

    def encode(text):
        tokens = grams(normalize(text))
        features = [int(g in tokens) for g in vocab]
        return features + [math.sqrt(len(tokens) - sum(features))]
    return encode


def bge_encoder(directory):
    path = Path(directory).expanduser().resolve(strict=True)
    with (path / 'model.safetensors').open('rb') as weights:
        if hashlib.file_digest(weights, 'sha256').hexdigest() != SHA256:
            raise ValueError('unexpected BGE weights')
    import torch
    from transformers import AutoModel, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True, trust_remote_code=False)
    model = AutoModel.from_pretrained(path, local_files_only=True, trust_remote_code=False,
                                      use_safetensors=True).cpu().eval()

    @torch.inference_mode()
    def encode(text):
        inputs = tokenizer(text, return_tensors='pt')
        return model(**inputs).last_hidden_state[0, 0].tolist()
    return encode


def unit(vector):
    values = tuple(map(float, vector))
    norm = math.hypot(*values)
    if not math.isfinite(norm) or norm <= 1e-12:
        raise ValueError('invalid embedding')
    return tuple(v / norm for v in values)


class Prototypes:
    def __init__(self, encode):
        self.encode = encode
        self.centers = {}
        self.negatives = []
        for label, texts in TEXTS.items():
            rows = [unit(encode(t)) for t in texts]
            self.centers[label] = unit(sum(col) for col in zip(*rows, strict=True))
            if label in NEGATIVE:
                self.negatives.extend(rows)
        if len({len(c) for c in self.centers.values()}) != 1:
            raise ValueError('inconsistent embedding dimensions')

    def scores(self, text):
        query = unit(self.encode(text))
        scores = {k: math.sumprod(query, v) for k, v in self.centers.items()}
        scores['nearest_negative'] = max(math.sumprod(query, v) for v in self.negatives)
        return scores


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--bge', metavar='LOCAL_DIR')
    mode.add_argument('--lexical', action='store_true')
    args = parser.parse_args()
    bank = Prototypes(lexical_encoder() if args.lexical else bge_encoder(args.bge))
    print(json.dumps(dict(encoder='lexical' if args.lexical else REVISION,
                          centers=bank.centers, negatives=bank.negatives), allow_nan=False))
