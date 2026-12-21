# OP3 · 用 Latent Additive 预测计数，再做差异分析

[返回论文对照表](../README.md#paper-results) · [全部方向](../all.md#ranking)

Szałata 等，NeurIPS 2024，Datasets and Benchmarks Track。[A benchmark for prediction of transcriptomic responses to chemical perturbations across cell types](https://proceedings.neurips.cc/paper_files/paper/2024/hash/24c4d51f3ef48dd2dbab78243ecb26a1-Abstract-Datasets_and_Benchmarks_Track.html)

## 改了哪一步

在 OP3 跨细胞类型的小分子响应任务中，作者用未归一化的表达计数训练 LA（① 输入），再用 limma 对预测计数做差异表达分析（⑤ 输出之后）。这里的 limma 是后处理步骤。

## 论文报告的表现

| 方法 | 逐行 RMSE 的均值 ↓ | 逐行 MAE 的均值 ↓ |
|---|---:|---:|
| Latent additive | 1.162 | 0.8223 |

数据来自[附录 G 的模型说明及表 4](https://www.proceedings.com/content/079/079017-0650open.pdf#page=36)。表中比较不同参赛方案和基线，没有同一套 LA 去掉 limma 后的成对成绩。以上两项误差只能说明该流程在 OP3 上的绝对表现，无法量化 limma 的单独贡献。逐行计算误差后再平均，与 PerturBench 的 RMSE mean 含义不同。
