# 约束加在哪里，如何核对结果

[首页](../README.md#byloss) · [评分表](README.md) · [训练曲线](plots/README.md) · [历史对照](history.md) · [复算命令](#verify)

## 同一主干，三个起点

① 输入对照表达与扰动标签 → ② 两个 MLP 提取特征 → ③ 特征逐维相加 → ④ 原 MLP 解码 → ⑤ 扰动后表达。⑥ 只在训练时计算损失。

|起点|② 和 ③ 之间的处理|微调时更新的参数|单靶预测时|
|---|---|---:|---|
|[原版](methods/Base.md)|沿用 [LatentAdditive](https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/design.md)|627,984|原解码器输出|
|[A1](methods/A1.md)|在原扰动编码上加入靶点共享向量及搭档修正的投影|630,128|保留共享向量，搭档项自然为零|
|[A1-2](methods/A1-2.md)|把搭档项乘以按训练组合细胞数计算的固定系数|630,128|与 A1 同样使用自己的已训练权重|

A1 的出发点是 [InDyVAE](https://pubmed.ncbi.nlm.nih.gov/42976571/) 对个体和共同干预的表示。[作者实现](https://github.com/yuqi0373-rgb/InDyVAE/blob/main/InDyVAE/InDyVAE/models/InDyVAE/model.py)仅供追溯灵感。A1、A1-2 和 ByBatch 都是本项目的实验代号。A1-2 沿用 A1 的参数量，固定衰减系数由本项目定义。表中成绩均来自本地 GSE90063 实验。

## ⑥ 同批次约束

[BB 单独介绍与配对结果](../methods/BB.md) · [原版只加 BB](../methods/BaseBB.md) · [全部方法与论文](../sources.md)

假设隐藏单靶 A。先在每个捕获批次 b，用可见单靶 B、C 及同批对照的训练均值，构造 2,000 维参照向量。

```math
h_b = \frac{(\mu_{B,b}-\mu_{0,b})+(\mu_{C,b}-\mu_{0,b})}{2}
```

把该批训练对照送入模型，预测单靶 A。预测表达取平均并减去对照均值，得到预测效应。约束让这个向量不要过度偏离参照。B 和 C 的均值只能代表可见扰动的共同趋势，未必适合所有目标。

```math
L_{\mathrm{BB}} = L_{\mathrm{FT}} + \frac{\eta}{7\cdot 2000}\sum_{b=1}^{7}\sum_{g=1}^{2000}(\widehat{\Delta}_{A,b,g}-h_{b,g})^2
```

普通微调 FT 使用可见扰动条件的表达均值 MSE，按训练细胞数加权。BB 额外加上述约束，新增参数为 0。每折的权重 η 沿用[训练统计量计算](https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/code/features.py)和[既有损失函数](https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/code/legacy.py)，由可见效应差异与训练均值的抽样方差估计，实际值记录在 [runs.csv](data/runs.csv) 的 eta 列。真实单靶 A 在该折训练与验证中都不可见。预测时只调用训练后的模型。历史 [ByBatch 特征修正层](https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/methods/ByBatch.md#tuning)没有接入本轮模型。

### 训练与选步

- 同一模型、还原方向和种子下，两次微调从相同的已有检查点出发。两路编码器、原解码器和已有分支参数都更新。保留整批训练对照，关闭 dropout，Adam 学习率 0.00003，梯度范数上限 1。
- 每次训练 40 步，含更新前第 0 步共记录 41 次。用可见条件的验证均值 MSE 最低步，若并列就选最早一步。测试指标不参与选步。达到第 40 步本身不能证明收敛。
- [微调循环](update.py)摘自实际训练代码。输入为处于 eval 模式且参数可求导的 Forward 包装模型、[forward_fn](https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/code/engine.py) 生成的批次预测函数、旧版 Legacy 约束及是否加约束的布尔值。详见[扰动编码实现摘录](encoders.md)。
- 本轮种子为 42、314、2718、51735、44345、37769。原版前 3 个种子的普通微调和约束微调共 72 条直接复用。A1 和 A1-2 的微调以及原版其余种子的微调共 360 条。原版用自己的历史权重单独评估。

## 如何比较分数

[划分与测试数](data/folds.csv) · [可见条件细胞数](data/counts.csv) · [逐批分数](data/by_batch.csv)

每组依次隐藏一个目标，共 4 组 × 3 个方向。每个方向使用固定 2,000 个基因。七个捕获批次分别评分，再对批次、方向、种子等权平均。三靶训练数只统计 ABC 条件，表中 n7 是三靶训练细胞数。第 2、3、4 组满足 n7 小于 50，每个配置有 54 条结果。加上第 1 组后，每个配置有 72 条结果。

|指标|本项目采用的计算方式|
|---|---|
|Cosine logFC ↑|分别给预测、实测和对照的逐基因表达均值加 0.1。以对照为分母取比值，再取以 2 为底的对数。计算两个 2,000 维向量的余弦。沿用[均值与 logFC 实现](https://github.com/altoslabs/perturbench/blob/c84038bc1ea409aa54f3832cfa6f34f5059adf0c/src/perturbench/analysis/benchmarks/aggregation.py#L92-L129)。|
|MMD PCA ↓|在 PCA 空间用能量核比较逐细胞预测和实测分布。采用[评估入口默认的 100 个主成分](https://github.com/altoslabs/perturbench/blob/599a49a7125f4e80ce266b2e55041026ed00d5fe/src/perturbench/analysis/benchmarks/evaluation.py#L124-L172)。仅在选步和预测封存后用实测测试数据拟合评分投影。|
|RMSE ↓|在同一批次内，对预测和实测的逐基因表达均值求均方根误差，沿用归一化后 log1p 的表达尺度。|

各差值先用未取整的分数相减，再平均，最后保留六位小数。判断约束贡献看 BB 减 FT。判断编码改造在相同约束下的额外增益看 A1BB 或 A12BB 减 BaseBB。仅比较同范围、同种子、同指标的分数。

单一数据集的方向有重叠靶点，同一测试集曾用于多轮探索。种子反映训练随机性，不代表独立生物重复。不同三靶组的目标、背景和样本量同时变化。组间比较不能单独证明少量细胞导致误差或该方法只对小样本有效。

<a id="verify"></a>

## 离线复算

在仓库根目录用 Python 3.9 或更新版本运行以下命令，仅使用标准库。

```bash
python -B byloss/verify.py
```

脚本复核 216 个微调起点、432 条记录、17,712 个训练与验证记录点、3,024 条批次分数、288 条旧实验结果和此前 29 个配置的配对差。逐条检查两边的起始权重摘要、选步、分数汇总和页面显示。追加 `--render` 会按公开数据重新生成本轮评分表和方法页。

|查看内容|入口|
|---|---|
|起始得分、微调得分、文件摘要|[起点](data/starts.csv) · [逐次结果](data/runs.csv) · [权重与预测摘要](data/receipts.csv)|
|真实训练过程|[逐步训练与验证日志](data/curves.csv) · [37 页 PDF](curves.pdf) · [逐方向图](plots/README.md)|
|配对与稳定性|[分组](data/summary.csv) · [种子差值统计](data/paired.csv) · [方向](data/directions.csv) · [批次](data/batches.csv)|
|旧实验对照|[旧六种子与共同三种子](history.md) · [历史明细](data/legacy.csv) · [此前 29 个配置](earlier/README.md)|
|本地复核记录|[回放和评分核对摘要](data/audit.json) · [仓库文件校验清单](../SHA256SUMS)|

本机从 432 份选中权重重放了 163,728 行预测，最大逐细胞预测差为 0，验证 MSE 最大差为 0。这次发布包含汇总复算所需的分数、日志与存档摘要。原始细胞矩阵、逐细胞预测和完整模型权重保留在本机。仅凭本目录能复算表格和训练步的选择，无法从细胞矩阵重新训练或独立重放这些模型。


## 50 个配置的合并原则

从[前 29 个配置](earlier/runs.csv)的 2,088 条分数出发，逐一匹配原版、A1 和 A1-2 的 216 个起点。三个起点已经包含在 29 行中，核对后不重复计入。再加入三种起点的普通微调和同批次约束微调，共 432 条分数。原表有 35 个配置，2,520 条方向与种子记录。各行是否微调在首页标出。排序供浏览，分析约束用同一起点的普通微调作对照。

新增 10 项分别改动③特征融合、④解码隐藏层或⑤解码输出，补录 5 项历史实验。15 项均使用同一份原版、同一组 12 个还原方向和 6 个训练种子。共增加 1,080 条记录，合并为 50 项、3,600 条记录。另有 72 条 B1-3 分数只用于检查 F1–F3 的增量，不参加排名。[实验设计与逐次记录](../stage345/README.md) · [16 页对照与训练曲线](../stage345/curves.pdf)

[小样本排名](../README.md#ranking) · [全部排名](../all.md) · [三项分数和差值 CSV](../ranking.csv) · [方法出处](../sources.md) · [排名代码](../rankings.py)

核验脚本还会逐次核对 29 项起始配置的 260,496 个训练记录点和 6 项微调的 17,712 个记录点，检查选中位置与验证误差。训练曲线保存每轮记录，微调另从第 0 步开始。每个配置页可查看分组得分、六个种子的选中轮次和原始曲线。若需重绘图，在已安装 Matplotlib 的环境中运行 `python -B plot_curves.py`。只生成新增和补录的曲线及合集时，加参数 `--stages`。普通复算无需安装绘图库。

在 VS Code 打开工作区后，选择 Python 3.9 或以上解释器。F5 默认执行“核验三指标与损失曲线”，不写入训练文件。重建页面的任务只按现有记录重新生成表格，未包含训练数据或完整权重。
