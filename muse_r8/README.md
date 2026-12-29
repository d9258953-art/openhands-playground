# Muse R8.1：离线记忆意图提案

**本次未运行 BGE。** Python 3.13.15 环境无 torch、transformers、模型缓存，未安装依赖、下载权重或调用线上推理。仅返回 `store/recall/forget/ignore/clarify`，无记忆读写和自动执行；上下文对象不是授权。

## 核查与对照

`main@fd8b414` 无 Muse 代码、题库或测试。查了公开分支头：从 `muse-evolution-r8-semantic@f3d6481` 引入 `semantic.py`、`evaluate.py`、`test_semantic.py`，仅抽出排序函数、兼容包导入；其 README 明确标注 24 题自拟。`muse-evolution-r9-tool-routing@fd2c6ff` 是另一个标签空间，80 条为开发题，不混入。两分支原测试分别 5/5、8/8。未找到原 R7 源码或下表原题。`hybrid.py` 的 R7 是按职责重建的严格规则，不是原版。

|数据|简报 R7|简报真 R8|简报 Muse R8.1|本次命中/误触发/拒判|
|---|---|---|---|---|
|历史|343/350|—|343、误0|无原题，均不可测|
|独立24|14/24|16/24、误0|19/24、误0|无原题，均不可测|
|新盲测|—|—|19/24|无原题，均不可测|
|72新题|—|—|53|无原题，均不可测；仓内无证据确认有效分母、与24题的关系或计分口径|

均非本仓复现结论，不能认定达到或超过 Muse，也不能拿公开自拟 24 题替代。

## 决策与日志

```text
NFKC、去空白 → 否定/转述/假设/异域/多意图/指代/对象守卫 → 不安全则拒判
  → 严格整句规则或较弱动作+对象线索 → 无模型或异常：仅保留严格规则
  → 有模型：负例过近、目标中心低、中心间隔不足均否决（包括规则）
      → 强规则优先；否则要求 R8 第一名与线索同类，领先 ≥0.10
          → 分数达标走 R8；否则仅强中心 + 弱 R8 支持可兜底；其余拒判
```

R8 延用同义归一、字符 1–3 gram 最大覆盖率，含 ignore 竞争，单原型分母 `0.75|原型|+0.25|输入|`。`prototypes.TEXTS` 为另行自拟的 5 组各 8 句（3 动作、负例、无关）。每句 L2 归一，组均值再归一；余弦等于归一向量点积。负/无关中心及所有单负/无关句最高分 ≥ veto 即否决；margin 是目标中心减其余四中心最高分。兜底还需 R8 ≥0.32，center、margin 门槛各加 0.06。分数不是概率。

```python
from dataclasses import asdict
from muse_r8.hybrid import Hybrid
model = Hybrid()  # 默认 rules；明确调用 Hybrid.simulation() 才用词面模拟
print(asdict(model.classify('帮我存下我的喜好', has_referent=False)))
```

`path/reason` 区分 guard、rules_only、r7、r8、centroid、veto；`evidence` 含模式、规则/线索、R8 首名分数及领先、中心与最近负例分数、异常阶段与类型，`thresholds` 含门槛；未计算分数为零或空字典，不记录原文。可注入 `Hybrid(encoder=文本到向量函数)`。无模型、校验失败、推理异常、零/非有限向量、维度不符均只允许守卫后的规则。评测指定后端失败则中止，不将降级报为模型成绩。

## 复现与评测

仓库根目录，Python ≥3.12（`math.sumprod`）：

```sh
python -B -m unittest discover
python -B -m muse_r8.prototypes --lexical > /tmp/muse-lexical.json
python -B -m muse_r8.benchmark scan > /tmp/muse-scan.csv
cmp /tmp/muse-scan.csv muse_r8/scan.csv
python -B -m muse_r8.benchmark report
```

`tune.txt` 自拟 88 句（48 动作）；只用它开发、扫描。开发中发现“记住我叫你背书”误触发，增加嵌套指令拦截。`fffc81f` 冻结后另写 `validation.txt` 120 句：每动作 20，ignore 44，clarify 16；含同义、间接、近失对象、否定、引用、假设、指代和短句。每行标签后空格分句，`+` 表示有对象，种子 8101 打乱顺序。单测检查两集内部、彼此及对原型和公开题的别名归一去重。公开题事先可见，只作回归。自拟题同作者、可能共享句型，不等同第三方盲测。

词面模拟用原型词表的字符 gram 二值向量及未登录项计数平方根；与 R8 相关，不代表独立语义证据。[扫描表](scan.csv) 是模拟，R8 `{.45,.53,.63}` × center `{.36,.46,.56}` × margin `{.02,.05,.10}` × veto `{.55,.68,.80}`。81 组调参误触发均 0，说明负例多已被守卫拦截，不能据此证明阈值安全。先限误触发 0，再最大化动作召回（此时也最大化 F1），并列依次偏好更高 margin、center、R8 和更低 veto。选 **.63/.36/.02/.80**，召回 34/48，F1 .8293。

每格为 **严格命中/总数 · 误触发 · 拒判**。错提任何动作（含动作互错）计误触发；所有 ignore/clarify 输出均计拒判，含正确拒判，故不与命中互斥。动作 TP 仅计正确动作，F1 = 2TP / (实际正例 + TP + 误触发)。

|数据|公开 R8 原算法 .53|缺模型规则降级|R8.1 词面模拟|模拟动作命中（规则/R8/兜底）|
|---|---|---|---|---|
|调参|43/88 · 3 · 67|59/88 · 0 · 65|70/88 · 0 · 54|34/48（21/8/5）|
|自拟验证|61/120 · 6 · 94|87/120 · 0 · 91|96/120 · 0 · 82|38/60（23/7/8）|
|公开 R8 自拟回归|19/24 · 1 · 12|10/24 · 0 · 23|13/24 · 0 · 20|4/14（1/2/1）|

验证模拟比降级多命中 9，动作 F1 .7755。公开 R8 验证误提 6 次（如“清除我的偏好设置”、假设、示例及无指代），混合守卫拦下；模拟仍漏 22（弱中心 11、无安全对象 6、R8 冲突 3、歧义 2）。公开回归避免“删除邮件”但比原算法少命中 6，漏 10（弱中心 5、对象 2、否定/间隔/弱支持各 1）。否定范围、间接表达、域外对象均未彻底解决；零观测不保证上线零误触发。未据验证或回归成绩调参。

## BGE 离线准备（未执行）

在获准的外部环境从 [BAAI/bge-small-zh-v1.5 固定修订](https://huggingface.co/BAAI/bge-small-zh-v1.5/tree/7999e1d3359715c523056ef9478215996d62a620) 下载 `model.safetensors`、`config.json`、`tokenizer.json`、`tokenizer_config.json`、`special_tokens_map.json`、`vocab.txt` 到仓外 `~/models/bge-small-zh-v1.5/`。模型卡标 MIT，使用/分发前复核该修订并保留许可。仅核对了 [HF 元数据](https://huggingface.co/api/models/BAAI/bge-small-zh-v1.5?blobs=true) 的修订、许可和 LFS SHA256，不是本地权重实测。`sha256sum ~/models/bge-small-zh-v1.5/model.safetensors` 应为 `354763b9b1357bc9c44f62c6be2276321081ed2567773608c0d0785b61d5a026`，加载器也强校验。

在已有兼容 torch 和 transformers 的环境使用 `Hybrid(model_dir='~/models/bge-small-zh-v1.5')`。仅本地 CPU、eval、CLS，无指令前缀、禁用远端代码；初始化重建原型，导出 JSON 只供审计，不需提交。BGE 保守初值 **.57/.80/.10/.78** 未校准，勿套用模拟门槛。

```sh
D="$HOME/models/bge-small-zh-v1.5"
python -B -m muse_r8.prototypes --bge "$D" > /tmp/muse-bge.json
python -B -m muse_r8.benchmark scan --bge "$D" > /tmp/bge-scan.csv
# 有零误触发组合才继续。按 stderr 选值冻结四个参数，另备未见盲题验证。
python -B -m muse_r8.benchmark report --bge "$D" --thresholds "$R8" "$CENTER" "$MARGIN" "$VETO"
```
