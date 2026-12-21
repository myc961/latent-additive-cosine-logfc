# 论文中 LatentAdditive 的改动与实测变化

**5 篇文献中，2 篇能直接核对同一任务下改前和改后的成绩。** 余弦改善最大的一项是 Srivatsan20 上换用 scGPT 细胞表示（+0.05）。在同名数据集上，另一篇论文加入 FMM 后，MMD PCA 降低约 92.12%，余弦却下降 0.02。

表中按「同篇原版 LA → 改后」列出均值，括号内为改后减原版。↑ 越大越好，↓ 越小越好。差值按论文公开的精度计算。点击方法名可以核对原表、任务和对照。

| 论文中的做法 | 改动位置 | 原文数据集 | Cosine logFC ↑ | MMD PCA ↓ | RMSE mean ↓ | 证据与其他成绩 |
|---|---|---|---:|---:|---:|---|
| [LA（scGPT）](./LA-scGPT.md) | ① 对照输入 | Srivatsan20 | 0.45 → 0.50<br>**（+0.05）** | | 0.018 → 0.017<br>（−0.001） | 两项改善。[表 2](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=7) · [表 5](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=25) |
| [LA（scGPT）](./LA-scGPT.md) | ① 对照输入 | Frangieh21 | 0.17 → 0.18<br>**（+0.01）** | | 0.024 → 0.024<br>（0.000） | RMSE 在所示精度下持平。[表 7、8](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=26) |
| [LA（scGPT）](./LA-scGPT.md) | ① 对照输入 | Norman19 | 0.79 → 0.77<br>（−0.02） | | 0.043 → 0.044<br>（+0.001） | 双靶预测两项退步。[表 3](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=8) · [表 6](https://proceedings.neurips.cc/paper_files/paper/2025/file/8aee537279a66ced96319dfca3c00002-Paper-Datasets_and_Benchmarks_Track.pdf#page=25) |
| [LA＋FMM](./LA-FMM.md) | ⑤ 输出后处理 | Srivatsan20 | 0.47 → 0.45<br>（−0.02） | 1.65 → 0.13<br>**（−1.52）** | 0.017 → 0.018<br>（+0.001） | 分布误差下降，另两项退步。[表 7](https://arxiv.org/pdf/2605.11258#page=20) |
| [VCBench 中的 LA](./VCBench.md) | ② 扰动编码 | SciPlex3 · Combined | | | | 差异基因方向准确率约 81%，平均幅度比低于 0.30。[图 3j](https://arxiv.org/pdf/2604.27646#page=7) |
| [smolPert 中的 LA](./smolPert.md) | ① 分子指纹输入 | sci-Plex3 · HDAC 留出 | | | | logFC RMSE 为 0.104，比同背景均值基线 0.208 低 50%。[图 4](https://www.mdpi.com/1422-0067/27/24/11513) |
| [OP3 中的 LA 与 limma](./OP3.md) | ① 计数输入、⑤ 差异分析 | OP3 | | | | 逐行 RMSE 均值 1.162，逐行 MAE 均值 0.8223。[表 4](https://www.proceedings.com/content/079/079017-0650open.pdf#page=36) |

**空白**表示缺少同一指标的成对数值。后三篇给出 LA 在外部任务上的表现，缺少能在所列设置下单独估计改动收益的原版对照。logFC RMSE、逐行 RMSE 均值与 RMSE mean 的计算对象不同。

这几篇均未报告本项目 GSE90063 单靶零测的 9 或 12 个方向结果，故不填本机分数和上涨方向，不参与排名。两篇论文在 Srivatsan20 上各用自己的 LA 对照，不能跨论文相减。
