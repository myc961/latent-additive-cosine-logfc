# LA（scGPT）· 用预训练细胞表示替换对照表达输入

[返回论文对照表](../README.md#paper-results) · [全部方向](../all.md#ranking)

Wu 等，NeurIPS 2025，Datasets and Benchmarks Track。[PerturBench: Benchmarking Machine Learning Models for Cellular Perturbation Analysis](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf)

## 改了哪一步

PerturBench 作者在同一篇论文中比较了 LA 和 LA（scGPT）。改动在第①步，将输入的基因表达换成 scGPT 产生的细胞表示。这里比较的是 LA 的两种输入方式，scGPT 原论文没有进行这项 LA 对照。

## 同一任务、同一指标的直接对照

| 任务与原表 | 指标 | LA | LA（scGPT） | 差值 |
|---|---|---:|---:|---:|
| Srivatsan20 · 药物响应跨细胞系迁移 [表 2](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=7) | Cosine logFC ↑ | 0.45 ± 0.002 | 0.50 ± 0.004 | **+0.05** |
| [表 5](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=25) | RMSE mean ↓ | 0.018 ± 0.00006 | 0.017 ± 0.0001 | **−0.001** |
| [表 2](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=7) | MMD PCA ↓ | 2.0 ± 0.2 | | |
| Frangieh21 · 迁移到共培养条件 [表 7](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=26) | Cosine logFC ↑ | 0.17 ± 0.006 | 0.18 ± 0.006 | **+0.01** |
| [表 8](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=26) | RMSE mean ↓ | 0.024 ± 0.0004 | 0.024 ± 0.00006 | 0.000 |
| [表 7](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=26) | MMD PCA ↓ | 3.1 ± 0.03 | | |
| Norman19 · 双靶组合预测 [表 3](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=8) | Cosine logFC ↑ | 0.79 ± 0.01 | 0.77 ± 0.004 | −0.02 |
| [表 6](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=25) | RMSE mean ↓ | 0.043 ± 0.0004 | 0.044 ± 0.0004 | +0.001 |
| [表 3](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=8) | MMD PCA ↓ | 3.2 ± 0.006 | | |

保留论文的 ± 数值。差值由展示均值相减，0.000 只表示按原表精度相同。论文在这三个任务中都没有列出 LA（scGPT）的 MMD PCA，故对应改后值和差值留空。

**结论**　两个迁移任务的余弦上升，双靶组合预测的余弦下降。Norman19 要预测组合响应，本项目从组合信息恢复单靶，预测方向不同。不能把 +0.05 当成本项目的预期增益。
