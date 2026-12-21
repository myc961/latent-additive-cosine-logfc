# VCBench · 混合扰动编码下的 Latent Additive

[返回论文对照表](../README.md#paper-results) · [全部方向](../all.md#ranking)

Mao 等，arXiv 预印本，2026 年。[VCBench: Benchmarking virtual cell models for in-the-wild perturbation response](https://arxiv.org/abs/2604.27646v2)

## 改了哪一步

VCBench 将 LA 作为评测模型。[作者实现](https://github.com/maoxinjie/VCBench/blob/main/src/VCBench/modelcore/models/latent_additive.py)在第②步用 MixedPerturbationEncoder 处理扰动信息，保留潜在表示相加及解码。这里记录的是基准中的实现方式。

## 论文报告的表现

在 SciPlex3 的 Combined 划分中，作者考察未见化合物的响应，针对实测显著差异表达基因分析方向和幅度。[论文图 3j 及对应正文](https://arxiv.org/pdf/2604.27646#page=7)给出了下列量级。

| 指标 | LA 表现 | 含义 |
|---|---:|---|
| 方向准确率均值 | 约 81% | 预测上调或下调与观测方向一致的比例 |
| 幅度比均值 | 低于 0.30 | 各条件下预测响应向量长度与实测响应向量长度之比的平均值 |

**能说明什么**　模型可以判断对许多基因的变化方向，同时低估变化幅度。81% 是方向准确率，不能换算成 Cosine logFC 或本项目的上涨方向数。该分析没有给出关闭混合编码后同口径的 LA 成绩，因此不填编码改动的提升量。
