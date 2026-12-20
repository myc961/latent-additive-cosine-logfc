# 35 个配置的改动位置与依据

[首页评分](README.md) · [29 个起始配置](byloss/earlier/README.md) · [微调对照](byloss/README.md) · [实验设计与指标](byloss/protocol.md)

**怎么读这张表**　代号对应本项目的实验配置。文献链接指向借鉴的机制，表中的接入位置、维度和训练规则以本项目实现为准。分数均来自 GSE90063 单靶零测，不能用来判断原论文任务的复现效果。

[主干](#backbone) · [输入与解码](#inputs) · [靶点共享](#sharing) · [宽度](#width) · [成对比较](#pairs) · [权重与归一化](#weights) · [训练目标](#training) · [微调](#tuning)

<a id="backbone"></a>

## 原版对照

**Base** 使用 [PerturBench 的 LatentAdditive](https://proceedings.neurips.cc/paper_files/paper/2025/hash/8aee537279a66ced96319dfca3c00002-Abstract-Datasets_and_Benchmarks_Track.html)。① 对照表达和扰动标签输入 → ② 两个 MLP 分别编码 → ③ 两个 32 维向量逐维相加 → ④ 原 MLP 解码 → ⑤ 预测 2,000 个基因的扰动后表达。⑥ 表示训练损失或参数更新。

主干的 627,984 个可训练参数参与更新。下表的参数量只计相对 Base 新增的可训练参数，见[逐次训练记录的 extra 列](byloss/earlier/runs.csv)。主干改动保留到预测阶段，训练增广、损失和梯度处理只在训练时使用。不同配置的容量可能不同，成绩差异不能单独归因于结构。

<a id="inputs"></a>

## 输入与解码

|代号|改动位置与做法|新增参数|依据及迁移范围|
|---|---|---:|---|
|I1|① 从三位标签推导“有无扰动”，通过一列共享权重送入扰动编码器首层。预测时保留。|128|[Systema](https://pmc.ncbi.nlm.nih.gov/articles/PMC13271886/) 讨论多种扰动共有的变化。新增标记由本项目设计。|
|Aug|① 把同批训练对照随机分半，取两半均值差的四分之一，随机加到或减自训练输入。预测用原始对照。|0|[scTab](https://www.nature.com/articles/s41467-024-51059-5) 使用跨供体表达差增广。本项目改用同批对照。|
|H4|④ 用扰动编码产生缩放和平移量，加在原解码器第二次归一化后、ReLU 前。|8,192|借鉴 [FiLM](https://aaai.org/papers/11671-film-visual-reasoning-with-a-general-conditioning-layer/) 的逐特征调节，位置和零初始化由项目确定。|

<a id="sharing"></a>

## 在不同组合中共享靶点信息

这五项都改在②扰动编码出口、③两路相加之前。以隐藏单靶 A 为例，组合训练时可以使用 B 或 C 的搭档信息。只输入 A 时，A1 和 A1-2 的搭档修正自然为零，仍使用训练出的 A 向量。[查看编码运算](byloss/encoders.md)

|代号|共享了什么|新增参数|依据及迁移范围|
|---|---|---:|---|
|A1|同一靶点复用一个向量，根据同时出现的其他靶点修正贡献，再投影到原扰动编码。|2,144|[InDyVAE](https://pubmed.ncbi.nlm.nih.gov/42976571/) 启发个体与组合分开建模。这里使用轻量投影。|
|A1-2|沿用 A1，用本折双靶和三靶训练细胞数计算一个固定系数，减弱搭档修正。|2,144|本项目的固定衰减对照，参数量与 A1 相同。|
|E3|沿用 A1-2 的搭档系数，从组合标签学习三个增益，分别调节靶点的共享向量。|2,156|本项目设计。与 A1-2 比较，可检验按组合调节共享强度的作用。|
|Graph|仅用训练对照构建 64 个基因的共表达图，用图注意力提取批次特征，与扰动投影逐维相乘。|16,512|借鉴 [PrePR-CT](https://www.nature.com/articles/s42256-026-01202-2) 的对照共表达图。只使用当前三靶组的数据。|
|Reuse|每个靶点复用一个读取对照编码的小网络，激活的各网络输出相加。|3,120|借鉴 [Pruthi 与 Jensen](https://proceedings.mlr.press/v275/pruthi25a.html) 的模块化组合思路。共享量随对照细胞状态变化。|

<a id="width"></a>

## 共享映射的宽度与尺度

在②扰动编码出口，先把激活靶点的向量相加，再经共享线性映射投到 32 维。拓宽中间层借鉴 [MLET](https://proceedings.mlr.press/v222/deng24a.html) 对低频类别的嵌入分解。这里保留三位扰动标签，未使用推荐系统数据。

|中间维度|不缩放的配置|固定缩放的配置|每项新增参数|
|---:|---|---|---:|
|32|A1-1|比例为 1，复用 A1-1|1,120|
|64|Wide64|Norm64|2,240|
|128|Wide128|Norm128|4,480|
|256|Wide256|Norm256|8,960|

A1-1 仅保留共享表示。Wide 与同宽 Norm 从相同初值分别训练。Norm 是本项目的尺度对照，用同种子 32 维表示与当前表示的初始元素绝对值之和的比值缩放增量，训练和预测时都固定。

<a id="pairs"></a>

## 三组编码对照

均在②扰动编码内改动。每行的左侧为本项目设置的简单对照，右侧借用文献中的机制。括号内是新增参数量。

|研究问题|简单对照|改造配置|借鉴依据|
|---|---|---|---|
|组合时相加还是相乘？|Sum96（96）把激活靶点的 32 维向量相加。|Mul96（96）将各向量加 1 后逐维连乘，最后减 1。|[Yu 等](https://arxiv.org/html/2406.05745v1#S2) 的干预因子连乘。这里不设时间顺序。|
|低维表示要不要两两交互？|Rank2（70）将各靶点的二维向量相加再投影。|Cross2（134）增加对不同靶点两两乘积的投影。|[PolySAE](https://proceedings.mlr.press/v306/koromilas26a.html) 的低秩高阶项。这里只显式加入二阶项。|
|激活函数的形状要不要学习？|SiLU（1）用可学习系数调整原 ReLU 与 SiLU 的输出差。|AGLU（3）额外学习激活的斜率和形状。|[Adaptive Parametric Activation](https://www.ecva.net/papers/eccv_2024/papers_ECCV/html/7153_ECCV_2024_paper.php) 提供激活函数。渐入系数由本项目加入。|

<a id="weights"></a>

## 扰动编码器的权重与归一化

|代号|② 中的改法|新增参数|依据及迁移范围|
|---|---|---:|---|
|DyT|保留第二个 LayerNorm，用可学习系数逐渐引入动态双曲正切输出。|258|借鉴 [Dynamic Tanh](https://arxiv.org/abs/2503.10622)，保留原归一化路径。|
|DoRA|在 128 到 32 维映射中加入秩 8 的权重增量，分开学习幅度与方向。|1,312|借鉴 [DoRA](https://proceedings.mlr.press/v235/liu24bn.html)，从头训练，原权重也更新。|
|VeRA|两层共享固定随机投影，每层分别学习低秩方向和输出的缩放。|272|借鉴 [VeRA](https://pure.uva.nl/ws/files/347194392/5820_VeRA_Vector_based_Random_.pdf#page=5)，原权重也更新。|

<a id="training"></a>

## 只改训练目标或梯度

以下四项均位于⑥，新增可训练参数均为 0。预测时使用各自训练后的原版结构。

|代号|训练时做了什么|依据及迁移范围|
|---|---|---|
|C5|在表达重建误差上加同条件多核分布损失。|受 [scDFM](https://proceedings.iclr.cc/paper_files/paper/2026/hash/75f029a1289a47aa99c86588239f0c12-Abstract-Conference.html) 启发。训练用的核与评分用的 MMD PCA 不同。|
|ConR|对实测均值相差大、预测却相近的可见条件，加对比约束。|借鉴 [ConR](https://proceedings.iclr.cc/paper_files/paper/2024/file/704357127afabbd5a6eb979a57810767-Paper-Conference.pdf#page=4) 的配对规则。距离阈值和权重由本项目定义。|
|Ortho|从矩阵梯度中去除沿权重方向的分量，再用 Adam 更新。|借鉴 [Prieto 等](https://proceedings.iclr.cc/paper_files/paper/2025/file/c9e6ac15e689e06139d7b39e1667b165-Paper-Conference.pdf#page=8) 的正交投影，偏置梯度保持原样。|
|Monge|同批同条件内，比较两条预测保持原配对和互换后的传输代价，对更高的原配对代价加罚。|借鉴 [Conditional Monge Gap](https://www.nature.com/articles/s42256-026-01242-8)。二点近似和权重由本项目确定。|

<a id="tuning"></a>

## 六个微调配置

每行从同一个已训练检查点出发，分别继续训练 40 步。全部已有参数都更新，微调本身新增可训练参数为 0。按可见条件验证 MSE 选步。下表给出[逐次记录](byloss/data/runs.csv)中的实际代号。

|起点|普通微调（FT）|加同批次约束（BB）|预测时保留的结构|
|---|---|---|---|
|[Base](byloss/methods/Base.md)|BaseFT|BaseBB|原版主干|
|[A1](byloss/methods/A1.md)|A1FT|A1BB|原版主干和 A1 编码改动|
|[A1-2](byloss/methods/A1-2.md)|A12FT|A12BB|原版主干和 A1-2 编码改动|

**约束从哪里来**　BB 沿用本项目早期 [ByBatch 的损失设计](https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/code/legacy.py)。隐藏单靶 A 时，取同一捕获批次中可见单靶 B、C 相对训练对照的平均效应，作为预测 A 的参照。只在训练时加入偏离参照的惩罚，本轮没有接入旧版的批次特征修正层。详见[公式与选步](byloss/protocol.md)及[微调代码](byloss/update.py)。

**怎样判断增益**　同一行 BB 与 FT 的差值衡量加约束的影响。同一列 A1 或 A1-2 与 Base 的差值衡量编码改动的附加收益。跨行又跨列的差值混合了两种变化。[查看配对结果](byloss/README.md)
