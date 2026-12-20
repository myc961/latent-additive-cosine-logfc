# BB · 同批次效应约束

[首页](../README.md#ranking) · [方法与文献](../sources.md#training) · [普通微调](BaseFT.md) · [原版只加 BB](BaseBB.md) · [分方向对照](../byloss/methods/Base.md)

**BB 约束隐藏单靶的预测效应，让它更接近同批可见单靶的平均效应。** 以恢复 Stat3 为例，训练看不到单 Stat3 的实测答案，但可以看到同批 Nfkb1、Stat1 和对照。先对每个基因分别求两个可见单靶相对对照的变化，再把两种变化取平均。预测的 Stat3 效应离这个参考值越远，附加损失越大。

**位置与来源**　⑥ 训练损失。BB 沿用本项目早期 [ByBatch 损失项](https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/code/legacy.py)。只在训练时使用，新增可训练参数为 0，不含旧版的批次特征修正层。BB 是项目代号，没有独立发表的论文。 网络主干来自 [PerturBench: Benchmarking Machine Learning Models for Cellular Perturbation Analysis](https://proceedings.neurips.cc/paper_files/paper/2025/hash/8aee537279a66ced96319dfca3c00002-Abstract-Datasets_and_Benchmarks_Track.html) · Yan Wu 等 · NeurIPS 2025 · Datasets and Benchmarks Track（会议）。

## BB 和微调各指什么

微调是从已有权重继续训练。BB 是这段训练中可以选择加入的一项约束。原有 [ByBatch 组合](../byloss/history.md) 还包含一个 1,024 参数的特征修正层，本次只检验其中的约束。这里的两次训练从相同的原版权重出发，均更新原有的 627,984 个参数，训练 40 步，在第 0 至 40 步中选步。两边都不接入 A1 或 A1-2。预测时由原解码器生成表达。

| 范围 | 配置 | Cosine logFC ↑ | MMD PCA ↓ | RMSE ↓ |
|---|---|---:|---:|---:|
| 小样本 9 方向 | [未微调原版](Base.md) | 0.717754 | 5.744060 | 0.097151 |
| 小样本 9 方向 | [普通微调](BaseFT.md) | 0.718005 | 5.741576 | 0.097096 |
| 小样本 9 方向 | [原版只加 BB](BaseBB.md) | 0.729180 | 5.700035 | 0.094486 |
| 全部 12 方向 | [未微调原版](Base.md) | 0.713501 | 5.754628 | 0.098212 |
| 全部 12 方向 | [普通微调](BaseFT.md) | 0.713745 | 5.751597 | 0.098134 |
| 全部 12 方向 | [原版只加 BB](BaseBB.md) | 0.727772 | 5.700939 | 0.094690 |

## 只加 BB，三项分数改变多少

比较 BaseBB 减 BaseFT，扣除继续训练的影响。两者按非目标验证 MSE 独立选择最早达到最小值的步骤。

| 评分范围 | Δ Cosine logFC ↑ | Δ MMD PCA ↓ | Δ RMSE ↓ | 余弦上升方向 | 余弦上升种子 |
|---|---:|---:|---:|---:|---:|
| 小样本 9 方向 | +0.011175 | -0.041541 | -0.002609 | 8/9 | 6/6 |
| 全部 12 方向 | +0.014027 | -0.050658 | -0.003444 | 11/12 | 6/6 |

两个范围有重叠。第 2 组 [Nfkb1](../byloss/plots/p2-Nfkb1.md) 的余弦在六个种子上都下降。若目标单靶有独特的反应，过度靠近共同趋势可能会损失这部分信息。该解释尚未得到独立验证。

## 具体怎样计算

令 A 为隐藏单靶，B、C 为两个可见单靶。b 表示捕获批次，g 表示基因，0 表示同批训练对照。μ 是实测训练表达均值。在每个批次内构造 2,000 个基因的参考效应。

```math
h_{b,g}=\frac{(\mu_{B,b,g}-\mu_{0,b,g})+(\mu_{C,b,g}-\mu_{0,b,g})}{2}
```

将该批训练对照配上单 A 标签，预测表达取均值再减同批对照均值，得到模型的预测效应。普通微调损失为可见扰动条件的表达均值 MSE，按训练细胞数加权。加上 BB 后，总目标为

```math
L_{\mathrm{total}}=L_{\mathrm{FT}}+\frac{\eta}{7\times 2000}\sum_{b=1}^{7}\sum_{g=1}^{2000}(\widehat{\Delta}_{A,b,g}-h_{b,g})^2
```

### η 决定约束有多强

每个还原方向只用可见训练数据算一个 η，七个批次和六个训练种子共用。各批的参考效应 h 仍然分别计算。

1. 估计每个可见条件均值的噪声。对每个基因，用各批细胞表达的样本方差除以该批细胞数，七批相加再除以 7²，记为该条件的均值方差。
2. 估计两个可见单靶的差异 S。对每个基因，先将 B、C 的效应分别跨批等权平均，计算这两个值的样本方差，再减去 B、C 均值方差的平均。最后将 2,000 个基因的结果相加。
3. 估计组合带来的噪声 V。对每个基因，取 BC 的均值方差，加上 AB 和 AC 各自均值方差的四分之一，再对基因求和。

```math
\eta=\frac{V}{V+1.5\,\max(S,0)}
```

分母为零时取 0。组合的均值越不稳定，模型越依赖共同参考。可见单靶之间的差异越大，约束越弱。系数 1.5 沿用项目实现。η 是损失项的系数，不能解读为预测中参考值所占的百分比。

第 1 组隐藏 Stat3 时，η 为 **0.892047**。种子 42 选中第 **6 步**。参考值和惩罚都在表达差尺度上计算，最终评价使用 Cosine logFC、MMD PCA 和 RMSE。

[权重计算](https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/code/features.py#L37-L73) · [损失实现](https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/code/legacy.py#L35-L44) · [40 步微调代码](../byloss/update.py) · [每折权重和分数](../byloss/data/runs.csv) · [逐步日志](../byloss/data/curves.csv)

## 训练和验证曲线

同一组的上排为训练 MSE，下排为验证 MSE。每格叠加 6 个种子，点表示按验证误差选中的步骤。总优化目标另含 BB 惩罚，可查日志的 objective 列。

![原版主干只加 BB 的 12 个方向及六个种子的训练与验证曲线](../curves/BaseBB.png)

[对照曲线](../curves/BaseFT.png) · [普通微调和加约束的逐靶比较](../byloss/plots/README.md) · [完整微调 PDF](../byloss/curves.pdf)

这些结果只检验微调时加入 BB 的效果，不能推断从训练第一轮使用 BB 的结果。
