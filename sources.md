# LatentAdditive · 50 个配置的改动与出处

[首页评分](README.md#ranking) · [全部 12 方向](all.md) · [BB 独立说明](methods/BB.md) · [划分与指标](byloss/protocol.md) · [文献表](#papers)

点配置名称可直接查看原论文、实际接法、Stat3 预测示例、检查点、测试分数与损失曲线。表中的代号用于本项目，同一论文可启发多个对照。期刊和会议只对应来源论文。三项成绩均为本项目在 GSE90063 上的零测结果，不能当作论文原任务的复现成绩。

[主干](#backbone) · [输入与解码](#inputs) · [靶点共享](#sharing) · [宽度与尺度](#width) · [成对比较](#pairs) · [权重与归一化](#weights) · [③ 特征融合](#fusion) · [④ 解码器](#decoder) · [⑤ 输出变换](#output) · [训练损失与梯度](#training) · [微调对照](#tuning)

① 输入 → ② 两路 MLP 分别编码 → ③ 逐维相加 → ④ 原 MLP 解码 → ⑤ 表达预测。⑥ 是损失或更新规则。

各配置都更新原有的 627,984 个主干参数。下表只统计增加的可训练参数，取自[已有记录](byloss/earlier/runs.csv)和[新增与补录记录](stage345/runs.csv)的 extra 列。参数量不同也可能影响表现。训练增广、损失和梯度处理只在训练时使用。

<a id="backbone"></a>

## 主干

| 配置与详情 | 改动位置与做法 | 新增参数 | 论文出处及年份 |
|---|---|---:|---|
| [PerturBench LatentAdditive](methods/Base.md) | **原版**。表达 MLP 读取一个对照细胞的 2,000 个基因和 7 位批次标记。扰动 MLP 读取三个靶点的 0/1 标签。两路各得到 32 维向量，逐维相加后再拼上批次标记，原 MLP 解码器输出 2,000 个基因的表达。训练沿用高斯重建目标。 | 0 | 主干论文。[Yan Wu 等](https://proceedings.neurips.cc/paper_files/paper/2025/hash/8aee537279a66ced96319dfca3c00002-Abstract-Datasets_and_Benchmarks_Track.html) · NeurIPS 2025 · Datasets and Benchmarks Track（会议） |

<a id="inputs"></a>

## 输入与解码

| 配置与详情 | 改动位置与做法 | 新增参数 | 论文出处及年份 |
|---|---|---:|---|
| [I1 · 有无扰动标记](methods/I1.md) | **① 扰动输入**。在三位标签之外，派生一位“至少一个靶点被扰动”。对照取 0，其余取 1。它乘上一列从零开始学习的 128 维权重，加到扰动编码器第一层。Systema 研究共同变化对评估的影响，这列输入由本项目提出。 | 128 | 问题启发，输入列由本项目设计。[Ramon Viñas Torné 等](https://www.nature.com/articles/s41587-025-02777-8) · Nature Biotechnology 44（期刊，2025 在线，2026 卷期） |
| [Aug · 同批对照增广](methods/Aug.md) | **① 训练输入**。每个捕获批次的训练对照固定分成两半，取两半均值差的四分之一。训练时随机把这个差向量加到或减自输入，负值截为 0。实测训练响应和扰动标签不变。原文跨供体的操作在这里改为同批次分半。 | 0 | 借用表达差增广。[Felix Fischer 等](https://www.nature.com/articles/s41467-024-51059-5) · Nature Communications 15（期刊，2024） |
| [H4 · 解码器条件调节](methods/H4.md) | **④ 解码器**。把 32 维扰动表示送入一个零初始化的线性层，产生 128 个尺度修正和 128 个偏移。在解码器第二次归一化后、ReLU 前，把每个隐藏值乘以 1 加对应尺度修正，再加偏移。位置和初始化由本项目确定。 | 8,192 | 移植逐特征调节。[Ethan Perez 等](https://aaai.org/papers/11671-film-visual-reasoning-with-a-general-conditioning-layer/) · AAAI 2018（会议） |

<a id="sharing"></a>

## 靶点共享

[查看 A1 和 A1-2 编码运算](byloss/encoders.md)。两者在只输入单靶时，搭档项自然为零，共享靶点向量仍参与预测。

| 配置与详情 | 改动位置与做法 | 新增参数 | 论文出处及年份 |
|---|---|---:|---|
| [A1 · 共享靶点向量与搭档修正](methods/A1.md) | **② 扰动编码**。为三个靶点各学一个 32 维向量。出现的靶点先贡献自身向量，再根据其余搭档向量的和计算逐维修正。把两部分合并后投影，加到原扰动编码上。共享向量、搭档修正和投影是本项目的实现，保留 LatentAdditive 解码器。 | 2,144 | 借鉴组合成员的交互建模。[Qi Yu 等](https://doi.org/10.1016/j.compbiolchem.2026.109514) · Computational Biology and Chemistry（期刊，2026 年 10 月在线，编入 2027 年第 126 卷） |
| [A1-2 · 固定弱化搭档修正](methods/A1-2.md) | **② 扰动编码**。在本折取三个双靶和一个三靶的训练细胞数。用每组数量除以它与四组数量中位数之和，再按组内细胞数加权平均，得到一个固定系数。A1 的搭档项乘这个系数，自身向量不变。同一折内所有组合使用同一个系数。 | 2,144 | 本项目对 A1 的固定衰减对照。[Qi Yu 等](https://doi.org/10.1016/j.compbiolchem.2026.109514) · Computational Biology and Chemistry（期刊，2026 年 10 月在线，编入 2027 年第 126 卷） |
| [E3 · 按组合调整共享强度](methods/E3.md) | **② 扰动编码**。保留 A1-2 的固定搭档系数。由三位扰动标签经一个带偏置的 3→3 线性层，再经 sigmoid 乘 2，得到三个初始为 1 的增益。只对激活靶点的自身向量加权。与 A1-2 相比，额外使用 12 个参数。 | 2,156 | 本项目在 A1-2 上设计的可学习增益。[Qi Yu 等](https://doi.org/10.1016/j.compbiolchem.2026.109514) · Computational Biology and Chemistry（期刊，2026 年 10 月在线，编入 2027 年第 126 卷） |
| [Graph · 对照共表达图注意力](methods/Graph.md) | **② 扰动编码**。只用 379 个训练对照。按批次中心化后，取残差方差最大的 64 个基因。每个基因按绝对相关选 6 个邻居（含自己），再把边对称化。用各批的均值和标准差作为节点特征，经图注意力得到 32 维批次向量。它调节标签投影，再把增量加到扰动编码。64 个基因仅用于建图。 | 16,512 | 迁移对照共表达图和图注意力。[Reem Alsulami 等](https://www.nature.com/articles/s42256-026-01202-2) · Nature Machine Intelligence 8（期刊，2026） |
| [Reuse · 靶点子网络复用](methods/Reuse.md) | **② 扰动编码**。为每个靶点分配一个 32→16→32 的 SiLU 网络，输入原对照编码。同一靶点在所有包含它的组合中共用参数。把标签激活的子网络输出相加，作为原扰动编码的增量，各子网络末层从零开始。 | 3,120 | 迁移可复用的组件网络。[Purva Pruthi、David Jensen](https://proceedings.mlr.press/v275/pruthi25a.html) · CLeaR 2025（会议，PMLR 275） |

<a id="width"></a>

## 宽度与尺度

| 配置与详情 | 改动位置与做法 | 新增参数 | 论文出处及年份 |
|---|---|---:|---|
| [A1-1 · 32 维共享映射](methods/A1-1.md) | **② 扰动编码**。从训练开始就去掉 A1 的搭档项。每个靶点保留一行 32 维向量，按标签选出后求和，经共享的 32×32 投影加回原扰动编码。这个配置同时是宽度实验的 32 维参照。 | 1,120 | 本项目对 A1 做的简化对照。[Qi Yu 等](https://doi.org/10.1016/j.compbiolchem.2026.109514) · Computational Biology and Chemistry（期刊，2026 年 10 月在线，编入 2027 年第 126 卷） |
| [Wide64 · 64 维共享映射](methods/Wide64.md) | **② 扰动编码**。为三个靶点各学一个 64 维向量。根据扰动标签求和，再用共享的 64×32 线性映射投回 32 维，作为扰动编码的增量。投影权重从零开始，额外分支不加固定缩放。原论文中的推荐类别在这里对应扰动靶点，不使用推荐数据。 | 2,240 | 借鉴多层嵌入训练。[Zihao Deng 等](https://proceedings.mlr.press/v222/deng24a.html) · ACML 2023（会议，论文集 PMLR 222 于 2024 年出版） |
| [Norm64 · 64 维初始尺度校准](methods/Norm64.md) | **② 扰动编码**。为三个靶点各学一个 64 维向量。根据扰动标签求和，再用共享的 64×32 线性映射投回 32 维，作为扰动编码的增量。取同种子 32 维初始向量的元素绝对值总和，除以当前宽度的对应总和。该比值从训练开始就固定，用于缩放投影结果。缩放规则由本项目设计。 | 2,240 | 本项目同宽缩放对照。[Zihao Deng 等](https://proceedings.mlr.press/v222/deng24a.html) · ACML 2023（会议，论文集 PMLR 222 于 2024 年出版） |
| [Wide128 · 128 维共享映射](methods/Wide128.md) | **② 扰动编码**。为三个靶点各学一个 128 维向量。根据扰动标签求和，再用共享的 128×32 线性映射投回 32 维，作为扰动编码的增量。投影权重从零开始，额外分支不加固定缩放。原论文中的推荐类别在这里对应扰动靶点，不使用推荐数据。 | 4,480 | 借鉴多层嵌入训练。[Zihao Deng 等](https://proceedings.mlr.press/v222/deng24a.html) · ACML 2023（会议，论文集 PMLR 222 于 2024 年出版） |
| [Norm128 · 128 维初始尺度校准](methods/Norm128.md) | **② 扰动编码**。为三个靶点各学一个 128 维向量。根据扰动标签求和，再用共享的 128×32 线性映射投回 32 维，作为扰动编码的增量。取同种子 32 维初始向量的元素绝对值总和，除以当前宽度的对应总和。该比值从训练开始就固定，用于缩放投影结果。缩放规则由本项目设计。 | 4,480 | 本项目同宽缩放对照。[Zihao Deng 等](https://proceedings.mlr.press/v222/deng24a.html) · ACML 2023（会议，论文集 PMLR 222 于 2024 年出版） |
| [Wide256 · 256 维共享映射](methods/Wide256.md) | **② 扰动编码**。为三个靶点各学一个 256 维向量。根据扰动标签求和，再用共享的 256×32 线性映射投回 32 维，作为扰动编码的增量。投影权重从零开始，额外分支不加固定缩放。原论文中的推荐类别在这里对应扰动靶点，不使用推荐数据。 | 8,960 | 借鉴多层嵌入训练。[Zihao Deng 等](https://proceedings.mlr.press/v222/deng24a.html) · ACML 2023（会议，论文集 PMLR 222 于 2024 年出版） |
| [Norm256 · 256 维初始尺度校准](methods/Norm256.md) | **② 扰动编码**。为三个靶点各学一个 256 维向量。根据扰动标签求和，再用共享的 256×32 线性映射投回 32 维，作为扰动编码的增量。取同种子 32 维初始向量的元素绝对值总和，除以当前宽度的对应总和。该比值从训练开始就固定，用于缩放投影结果。缩放规则由本项目设计。 | 8,960 | 本项目同宽缩放对照。[Zihao Deng 等](https://proceedings.mlr.press/v222/deng24a.html) · ACML 2023（会议，论文集 PMLR 222 于 2024 年出版） |

<a id="pairs"></a>

## 成对比较

| 配置与详情 | 改动位置与做法 | 新增参数 | 论文出处及年份 |
|---|---|---:|---|
| [Sum96 · 单靶向量求和](methods/Sum96.md) | **② 扰动编码**。为三个靶点各分配一个零初始化的 32 维向量，把出现者的向量求和，加到原扰动编码上。额外 96 个参数。论文提供的是乘法思路，相加对照由本项目设置。 | 96 | 本项目为 Mul96 设置的等参数对照。[Jialin Yu 等](https://proceedings.neurips.cc/paper_files/paper/2024/hash/d10c7e24c96db4b222688efd11b02940-Abstract-Conference.html) · NeurIPS 2024（会议） |
| [Mul96 · 单靶因子相乘](methods/Mul96.md) | **② 扰动编码**。沿用 Sum96 的向量规模和零初值。把每个出现的靶点向量逐维加 1，连乘后减 1，再加到原扰动编码。例如两个向量相乘展开后，除两个自身项外还多一个逐维乘积。这里没有时序信息。 | 96 | 将时序因子乘积移到无序组合。[Jialin Yu 等](https://proceedings.neurips.cc/paper_files/paper/2024/hash/d10c7e24c96db4b222688efd11b02940-Abstract-Conference.html) · NeurIPS 2024（会议） |
| [Rank2 · 秩二共享表示](methods/Rank2.md) | **② 扰动编码**。三个靶点各有一个二维向量。选出当前成员并求和，再用一个零初始化的 2×32 矩阵投影，加到原扰动表示。这里仅保留一次项，用作 Cross2 的参照。 | 70 | 本项目为 Cross2 设置的低维对照。[Panagiotis Koromilas 等](https://proceedings.mlr.press/v306/koromilas26a.html) · ICML 2026（会议，PMLR 306） |
| [Cross2 · 秩二共享与交互](methods/Cross2.md) | **② 扰动编码**。保留 Rank2 的一次项。对所有不重复的成员对取二维向量的逐维乘积，求和后经另一张 2×32 投影加入扰动表示。三靶有三对，双靶有一对。原文的多项式解码思路在本项目用于扰动编码。 | 134 | 借用低秩二阶交互。[Panagiotis Koromilas 等](https://proceedings.mlr.press/v306/koromilas26a.html) · ICML 2026（会议，PMLR 306） |
| [SiLU · 渐入固定形状激活](methods/SiLU.md) | **② 扰动编码**。在第二个 ReLU 位置，先计算 SiLU 与原 ReLU 输出的差，再乘一个从零开始学习、经 tanh 变换的系数，加回原输出。SiLU 的形状固定，仅新增一个可学习标量。训练依旧采用表达重建任务。 | 1 | 激活函数出处，渐入做法为项目对照。[Stefan Elfwing 等](https://www.sciencedirect.com/science/article/pii/S0893608017302976) · Neural Networks 107（期刊，2018，预印本 2017） |
| [AGLU · 渐入可学形状激活](methods/AGLU.md) | **② 扰动编码**。沿用 SiLU 对照的第二个 ReLU 位置和渐入系数，再学习斜率和对数形状参数。初始斜率为 1、对数形状为 0，此时新激活与 SiLU 相同。三个标量在训练时共同更新。 | 3 | 移植可学习激活形状。[Konstantinos Panagiotis Alexandridis 等](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/07153.pdf) · ECCV 2024（会议） |

<a id="weights"></a>

## 权重与归一化

| 配置与详情 | 改动位置与做法 | 新增参数 | 论文出处及年份 |
|---|---|---:|---|
| [DyT · 渐入动态双曲正切](methods/DyT.md) | **② 扰动编码**。保留扰动编码器第二个 LayerNorm。并行计算可调斜率的 tanh，再逐维缩放和平移。取新旧输出之差，乘从零开始的可学习系数后加回原层。斜率初值为 0.5。本项目未使用 Transformer 主干。 | 258 | 将动态双曲正切移入 MLP。[Jiachen Zhu 等](https://openaccess.thecvf.com/content/CVPR2025/papers/Zhu_Transformers_without_Normalization_CVPR_2025_paper.pdf) · CVPR 2025（会议） |
| [DoRA · 幅度方向分解](methods/DoRA.md) | **② 扰动编码**。对 128→32 的输出权重加一个秩 8 的矩阵增量，逐行归一化，再乘各行单独学习的幅度。幅度初值取原行范数，低秩增量从零开始。本项目从头训练，原权重也更新。 | 1,312 | 迁移幅度与方向分解。[Shih-Yang Liu 等](https://proceedings.mlr.press/v235/liu24bn.html) · ICML 2024（会议，PMLR 235） |
| [VeRA · 固定低秩缩放](methods/VeRA.md) | **② 扰动编码**。在两个 128→128 映射中共用一对固定的随机矩阵。每层各学 8 个中间缩放和 128 个输出缩放，输出缩放从零开始。两层共增加 272 个可训练参数，原权重仍更新。 | 272 | 迁移共享随机投影。[Dawid J. Kopiczko 等](https://proceedings.iclr.cc/paper_files/paper/2024/file/1b53ad08de383a049e9668a9d0b6a053-Paper-Conference.pdf) · ICLR 2024（会议） |

<a id="fusion"></a>

## ③ 特征融合

[查看新增实验的配对比较](stage345/README.md) · [查阅 10 个新增模块的实现](stage345/module345.py)。F1、F2、F3、D1、D2 为历史补录。

| 配置与详情 | 改动位置与做法 | 新增参数 | 论文出处及年份 |
|---|---|---:|---|
| [MultiCh · 双路通道调节](methods/MultiCh.md) | **③ 特征融合**。先算两路 32 维编码的平均值，经 32→8→32 的小网络得到通道系数。每一维的原始和乘以两倍 sigmoid 系数。第二层初始为零，起始倍率为 1。这里使用两路 RNA 模型内部表示，未使用蛋白、额外模态或对抗训练。 | 512 | 只借鉴通道注意力。[Mengyuan Zhao 等](https://doi.org/10.1371/journal.pcbi.1014054) · PLOS Computational Biology 22（期刊，2026） |
| [DiffAtt · 差分注意力](methods/DiffAtt.md) | **③ 特征融合**。用对照编码与扰动编码之和生成两组 8 维查询，分别对这两路分配注意力。两组权重相减后作用于共享的值向量，结果投回 32 维，加到原有和上。本项目把差分系数固定为 1，未接入整套 Transformer。 | 1,536 | 两张注意力图相减。[Tianzhu Ye 等](https://proceedings.iclr.cc/paper_files/paper/2025/hash/00b67df24009747e8bbed4c2c6f9c825-Abstract-Conference.html) · ICLR 2025（会议） |
| [GateAtt · 门控注意力](methods/GateAtt.md) | **③ 特征融合**。由原来两路之和生成查询，给对照和扰动两个向量分配注意力。对所得 8 维加权结果，再乘由查询决定的逐维 sigmoid 门，投影回 32 维后加到原来的和。原加法始终参与预测。 | 1,280 | 查询相关的注意力输出门。[Zihan Qiu 等](https://papers.nips.cc/paper_files/paper/2025/hash/904e89bb4e632e75fb47f093b620b257-Abstract-Conference.html) · NeurIPS 2025（会议） |
| [HyperMix · 动态残差混合](methods/HyperMix.md) | **③ 特征融合**。两路 32 维编码分别做无参数层归一化，再由同一个向量产生两个标量。每一路原有系数 1 加上 0.1 倍的 tanh 输出。项目只在两路相加处混合一次，幅度上限由项目设定。 | 32 | 借鉴按输入变化的残差混合。[Defa Zhu 等](https://proceedings.iclr.cc/paper_files/paper/2025/hash/f1e8ff97057e0c3f6bcb7018c78d4df1-Abstract-Conference.html) · ICLR 2025（会议） |
| [F1 · 样本量门控](methods/F1.md) | **③ 特征融合**。沿用项目 B1-3 的动态门控 MLP。寻找同一批次、同一搭档背景下有无该扰动的匹配条件，两组都至少两个训练细胞。对每对条件的样本量 n、m 计算 nm/(n+m)，求均值后取对数。统计量按可见条件标准化，截到 ±2，用一个初值为零的系数加入原门控。它调节两路之和上的增量，没有增加外部预测器。 | 3,106 | 本项目 B1-3 的独立扩展，无单独发表记录。[Yan Wu 等](https://proceedings.neurips.cc/paper_files/paper/2025/hash/8aee537279a66ced96319dfca3c00002-Abstract-Datasets_and_Benchmarks_Track.html) · NeurIPS 2025 · Datasets and Benchmarks Track（会议） |
| [F2 · 表达波动门控](methods/F2.md) | **③ 特征融合**。沿用项目 B1-3 的动态门控 MLP。寻找同一批次、同一搭档背景下有无该扰动的匹配条件，两组都至少两个训练细胞。计算每组逐基因样本方差除以样本量，将配对两组的值相加后对基因和条件对求平均，取负对数。统计量按可见条件标准化，截到 ±2，用一个初值为零的系数加入原门控。它调节两路之和上的增量，没有增加外部预测器。 | 3,106 | 本项目 B1-3 的独立扩展，无单独发表记录。[Yan Wu 等](https://proceedings.neurips.cc/paper_files/paper/2025/hash/8aee537279a66ced96319dfca3c00002-Abstract-Datasets_and_Benchmarks_Track.html) · NeurIPS 2025 · Datasets and Benchmarks Track（会议） |
| [F3 · 跨背景一致性门控](methods/F3.md) | **③ 特征融合**。沿用项目 B1-3 的动态门控 MLP。寻找同一批次、同一搭档背景下有无该扰动的匹配条件，两组都至少两个训练细胞。计算每对条件逐基因均值加 0.1 后的 log₂ 差，在不同批次及背景之间取差值向量两两余弦的均值。统计量按可见条件标准化，截到 ±2，用一个初值为零的系数加入原门控。它调节两路之和上的增量，没有增加外部预测器。 | 3,106 | 本项目 B1-3 的独立扩展，无单独发表记录。[Yan Wu 等](https://proceedings.neurips.cc/paper_files/paper/2025/hash/8aee537279a66ced96319dfca3c00002-Abstract-Datasets_and_Benchmarks_Track.html) · NeurIPS 2025 · Datasets and Benchmarks Track（会议） |

<a id="decoder"></a>

## ④ 解码器

[查看新增实验的配对比较](stage345/README.md) · [查阅 10 个新增模块的实现](stage345/module345.py)。F1、F2、F3、D1、D2 为历史补录。

| 配置与详情 | 改动位置与做法 | 新增参数 | 论文出处及年份 |
|---|---|---:|---|
| [StarDec · 乘法交互](methods/StarDec.md) | **④ 解码器**。取原解码器第二次层归一化后的 128 维向量，做两路 8 维投影。其中一路经过 ReLU6 后与另一路逐元素相乘，投回 128 维并加回原隐藏层，再接原 ReLU、dropout 和输出层。省略视觉模型的卷积。 | 3,072 | 借鉴逐元素乘法。[Xu Ma 等](https://openaccess.thecvf.com/content/CVPR2024/papers/Ma_Rewrite_the_Stars_CVPR_2024_paper.pdf) · CVPR 2024（会议） |
| [FANDec · 傅里叶特征](methods/FANDec.md) | **④ 解码器**。在原解码器第二次层归一化后做 4 维投影，分别取正弦与余弦，再与另一路 6 维 GELU 特征拼接。把这 14 维结果投回 128 维并加回原层。与 StarDec 新增参数相同。没有对基因列做傅里叶变换，也没有假设基因按周期排序。 | 3,072 | 正余弦和常规非线性并联。[Yihong Dong 等](https://proceedings.neurips.cc/paper_files/paper/2025/hash/5fbdcd4d2190682b913c6b39b58e95f0-Abstract-Conference.html) · NeurIPS 2025（会议） |
| [RatDec · 分组有理激活](methods/RatDec.md) | **④ 解码器**。将解码器第二次层归一化后的向量投至 12 维，分为三组。各组学习二次多项式分子，分母共享，形式为 1 加一次项和二次项之和的绝对值。结果投回 128 维后加到原隐藏层。此处的分组数和阶数由本项目设置。保留 MLP 主干。 | 3,083 | 借鉴分组有理激活。[Xingyi Yang、Xinchao Wang](https://proceedings.iclr.cc/paper_files/paper/2025/hash/bd611df389a2e2fd6baa43c381b2b012-Abstract-Conference.html) · ICLR 2025（会议） |
| [D1 · 末层低秩增量](methods/D1.md) | **④ 解码器**。原解码器末层的 2,000×128 权重加上两个小矩阵的乘积，内维为 16。左矩阵零初始化，保留原偏置。与常用 LoRA 微调不同，这里所有主干参数仍然更新。 | 34,048 | 历史实验，仅借用低秩权重增量。[Edward J. Hu 等](https://openreview.net/forum?id=nZeVKeeFYf9) · ICLR 2022（会议，预印本 2021） |
| [D2 · 基因分组解码增量](methods/D2.md) | **④ 解码器**。沿用项目 A2 的分组思路。只用可见训练细胞，逐批中心化后投影至 48 维，分成 16 组，每组 125 个基因。每组共享一个 128 维增量方向，每个基因学习一个从零开始的幅度，修正解码末层对应的权重行。分组和权重增量由本项目定义。 | 4,048 | 历史实验，基因分组是间接启发。[Jiafa Ruan 等](https://proceedings.mlr.press/v306/ruan26b.html) · ICML 2026（会议，PMLR 306） |

<a id="output"></a>

## ⑤ 输出变换

[查看新增实验的配对比较](stage345/README.md) · [查阅 10 个新增模块的实现](stage345/module345.py)。F1、F2、F3、D1、D2 为历史补录。

| 配置与详情 | 改动位置与做法 | 新增参数 | 论文出处及年份 |
|---|---|---:|---|
| [OutSelect · 弱响应选择性调节](methods/OutSelect.md) | **⑤ 输出变换**。设解码值与同批训练对照均值之差为 d，训练对照的标准差为 σ。用 sigmoid(−abs(d)/(σ+0.01)) 衡量弱变化程度。模型从原输出中减去这个权重、d 和逐基因 tanh 系数的乘积。系数初始为零，可学收缩也可学放大。没有知识图谱或差异基因标签，弱变化判定是项目假设。 | 2,000 | 借用抑制虚假变化的动机。[Yinhua Piao 等](https://proceedings.mlr.press/v306/piao26a.html) · ICML 2026（会议，PMLR 306） |
| [OutDetect · 表达强度软门](methods/OutDetect.md) | **⑤ 输出变换**。每个基因学习一个系数 a，把原解码值 y 变为 y × 2 sigmoid(a × y)。初始 a 为零，倍率为 1。这个软门只随原输出和基因参数变化，没有额外的二分类标签、流匹配过程或采样。门值不能解释成实测检出概率。 | 2,000 | 借鉴检出与幅度分开处理的思路。[Hanwen Lyu、Jiawei Luo](https://ijcai.org/proceedings/2026/757) · IJCAI 2026（会议） |
| [OutScale · 逐基因效应缩放](methods/OutScale.md) | **⑤ 输出变换**。以同批训练对照均值为中心，给每个基因的预测变化乘以 softplus(a) / ln(2)，再加回该均值。参数 a 初始为零，正倍率从 1 开始。围绕对照缩放由本项目设计，未使用序列数据。正倍率保留相对对照的方向，不保证绝对输出为正。 | 2,000 | 借鉴各信号独立的正倍率。[Žiga Avsec 等](https://www.nature.com/articles/s41586-025-10014-0) · Nature 649（期刊，2026） |

<a id="training"></a>

## 训练损失与梯度

| 配置与详情 | 改动位置与做法 | 新增参数 | 论文出处及年份 |
|---|---|---:|---|
| [**BB · 同批次效应约束**](methods/BB.md) | ⑥ 训练损失。同批次的两个可见单靶分别减去对照，取两份效应的平均值作为参考。对隐藏单靶的预测效应与这个参考之间的平方偏差加罚。 | 0 | 本项目 [ByBatch 损失](https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/code/legacy.py)，无独立论文。[只加 BB 的结果](methods/BaseBB.md) |
| [Ortho · 正交梯度](methods/Ortho.md) | **⑥ 梯度更新**。反向传播之后、Adam 更新之前，对每个二维权重矩阵减去梯度沿该矩阵方向的投影。偏置等一维参数沿用原梯度。该操作改变更新方向，未增加新的损失项。 | 0 | 借用正交梯度更新。[Lucas Prieto 等](https://proceedings.iclr.cc/paper_files/paper/2025/file/c9e6ac15e689e06139d7b39e1667b165-Paper-Conference.pdf#page=8) · ICLR 2025（会议） |
| [Monge · 同组二点配对约束](methods/Monge.md) | **⑥ 训练损失**。在同一捕获批次且同一扰动条件内选两个训练样本，用逐基因平方距离比较原配对与交换两个预测后的代价。只惩罚原配对多出的部分，取平均后乘 0.1 加到 MSE。没有有效配对时该项为 0。这里没有求解完整的最优传输问题。 | 0 | 用两种配对近似传输代价约束。[Alice Driessen 等](https://www.nature.com/articles/s42256-026-01242-8) · Nature Machine Intelligence 8（期刊，2026） |
| [C5 · 多核分布损失](methods/C5.md) | **⑥ 训练损失**。在同一扰动条件内用四种带宽的高斯核比较预测与实测细胞群。每组至少两个有效细胞，按有效组内细胞数加权。把 0.5 倍的多核 MMD² 加到逐基因 MSE，没有合格组则只用 MSE。训练用表达空间的高斯核，表中 MMD PCA 用主成分空间的能量核。 | 0 | 只借用多尺度分布匹配。[Chenglei Yu 等](https://proceedings.iclr.cc/paper_files/paper/2026/hash/75f029a1289a47aa99c86588239f0c12-Abstract-Conference.html) · ICLR 2026（会议） |
| [ConR · 可见条件对比约束](methods/ConR.md) | **⑥ 训练损失**。六个可见非对照条件形成 15 对。用它们的实测效应距离中位数作阈值。同条件样本作正对。两组各至少两个样本、实测距离超过阈值但预测距离没有超过时，作为负对。对归一化的扰动编码计算对比损失，以 0.001 的系数加到逐基因 MSE。 | 0 | 将不平衡回归的对比约束用于扰动条件。[Mahsa Keramati 等](https://proceedings.iclr.cc/paper_files/paper/2024/file/704357127afabbd5a6eb979a57810767-Paper-Conference.pdf) · ICLR 2024（会议） |

<a id="tuning"></a>

## 微调对照

普通微调（FT）是继续训练的对照。BB 是同一阶段可加入的第⑥步损失。每行用相同起点分别训练 40 步，按非目标验证误差选步。第一行单独检验 BB，后两行检验它与编码改动的配合。

| 已训练的起点 | 普通微调 | 加 BB | 同起点比较 |
|---|---|---|---|
| [Base](methods/Base.md) | [BaseFT](methods/BaseFT.md) | [BaseBB](methods/BaseBB.md) | [逐方向结果](byloss/methods/Base.md) |
| [A1](methods/A1.md) | [A1FT](methods/A1FT.md) | [A1BB](methods/A1BB.md) | [逐方向结果](byloss/methods/A1.md) |
| [A1-2](methods/A1-2.md) | [A12FT](methods/A12FT.md) | [A12BB](methods/A12BB.md) | [逐方向结果](byloss/methods/A1-2.md) |

这六项沿用各自起点的主干和编码设计。微调本身没有新增可训练层。BB 的代码来源、公式、独立增量和训练曲线见 [BB 说明](methods/BB.md)。

<a id="papers"></a>

## 来源论文与原任务

下表按借鉴的机制列出论文。自设对照只列与其有关的思想来源，具体实现以各配置页为准。

| 论文 | 作者 | 期刊或会议及年份 | 原任务与方法 |
|---|---|---|---|
| [PerturBench: Benchmarking Machine Learning Models for Cellular Perturbation Analysis](https://proceedings.neurips.cc/paper_files/paper/2025/hash/8aee537279a66ced96319dfca3c00002-Abstract-Datasets_and_Benchmarks_Track.html) | Yan Wu 等 | NeurIPS 2025 · Datasets and Benchmarks Track（会议） | 统一比较单细胞扰动响应预测模型。LatentAdditive 是其中的基线之一，分别编码对照细胞和扰动，再把两种表示相加解码。 |
| [Systema: a framework for evaluating genetic perturbation response prediction beyond systematic variation](https://www.nature.com/articles/s41587-025-02777-8) | Ramon Viñas Torné 等 | Nature Biotechnology 44（期刊，2025 在线，2026 卷期） | 研究遗传扰动评测中的共同变化，检验模型能否区分不同扰动的特异反应。 |
| [scTab: Scaling cross-tissue single-cell annotation models](https://www.nature.com/articles/s41467-024-51059-5) | Felix Fischer 等 | Nature Communications 15（期刊，2024） | 在跨组织细胞注释中，利用同类细胞在不同供体间的表达差异构造训练样本。 |
| [FiLM: Visual Reasoning with a General Conditioning Layer](https://aaai.org/papers/11671-film-visual-reasoning-with-a-general-conditioning-layer/) | Ethan Perez 等 | AAAI 2018（会议） | 在视觉问答中，把问题编码为逐特征的缩放和平移量，控制图像网络中间层的响应。 |
| [InDyVAE: An interaction and dependency-aware variational autoencoder for single-cell perturbation response generation](https://doi.org/10.1016/j.compbiolchem.2026.109514) | Qi Yu 等 | Computational Biology and Chemistry（期刊，2026 年 10 月在线，编入 2027 年第 126 卷） | 用变分自编码器生成单细胞扰动响应，建模组合成员的相互作用以及细胞状态对响应的影响。 |
| [Predicting and interpreting cell-type-specific drug responses in the small-data regime using inductive priors](https://www.nature.com/articles/s42256-026-01202-2) | Reem Alsulami 等 | Nature Machine Intelligence 8（期刊，2026） | 预测不同细胞类型的药物转录响应。用图注意力编码共表达关系，把细胞类型信息引入小样本预测。 |
| [Compositional Models for Estimating Causal Effects](https://proceedings.mlr.press/v275/pruthi25a.html) | Purva Pruthi、David Jensen | CLeaR 2025（会议，PMLR 275） | 估计由多个组件构成的对象受到干预后的结果。各组件复用自己的预测网络，再按组合结构汇总。 |
| [Enhancing Cross-Category Learning in Recommendation Systems with Multi-Layer Embedding Training](https://proceedings.mlr.press/v222/deng24a.html) | Zihao Deng 等 | ACML 2023（会议，论文集 PMLR 222 于 2024 年出版） | 在推荐系统点击率预测中，为稀有类别引入更宽的中间表示，通过两个矩阵的乘积学习类别嵌入。 |
| [Structured Learning of Compositional Sequential Interventions](https://proceedings.neurips.cc/paper_files/paper/2024/hash/d10c7e24c96db4b222688efd11b02940-Abstract-Conference.html) | Jialin Yu 等 | NeurIPS 2024（会议） | 预测未见过的时序干预组合。将不同时间的干预因子逐维相乘，再结合个体特征预测结果。 |
| [PolySAE: Modeling Feature Interactions in Sparse Autoencoders via Polynomial Decoding](https://proceedings.mlr.press/v306/koromilas26a.html) | Panagiotis Koromilas 等 | ICML 2026（会议，PMLR 306） | 为解释语言模型的内部表示，在稀疏自编码器的解码端用低秩分解表示二阶及更高阶特征交互。 |
| [Sigmoid-weighted linear units for neural network function approximation in reinforcement learning](https://www.sciencedirect.com/science/article/pii/S0893608017302976) | Stefan Elfwing 等 | Neural Networks 107（期刊，2018，预印本 2017） | 在强化学习中系统研究 SiLU 激活。它将输入乘以自身的 sigmoid 值，让负输入也能传递部分信号。 |
| [Adaptive Parametric Activation](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/07153.pdf) | Konstantinos Panagiotis Alexandridis 等 | ECCV 2024（会议） | 在视觉分类中研究可调形状的激活函数，让网络学习对正负输入的敏感程度和不对称性。 |
| [Transformers without Normalization](https://openaccess.thecvf.com/content/CVPR2025/papers/Zhu_Transformers_without_Normalization_CVPR_2025_paper.pdf) | Jiachen Zhu 等 | CVPR 2025（会议） | 在 Transformer 中用动态双曲正切、逐通道缩放和平移替换归一化操作。 |
| [DoRA: Weight-Decomposed Low-Rank Adaptation](https://proceedings.mlr.press/v235/liu24bn.html) | Shih-Yang Liu 等 | ICML 2024（会议，PMLR 235） | 为高效微调预训练模型，将权重分成幅度与方向，单独学习幅度并对方向作低秩更新。 |
| [VeRA: Vector-based Random Matrix Adaptation](https://proceedings.iclr.cc/paper_files/paper/2024/file/1b53ad08de383a049e9668a9d0b6a053-Paper-Conference.pdf) | Dawid J. Kopiczko 等 | ICLR 2024（会议） | 在语言和视觉模型微调时共享固定的随机低秩矩阵，只为各层学习缩放向量，降低额外参数开销。 |
| [scDFM: Distributional Flow Matching Model for Robust Single-Cell Perturbation Prediction](https://proceedings.iclr.cc/paper_files/paper/2026/hash/75f029a1289a47aa99c86588239f0c12-Abstract-Conference.html) | Chenglei Yu 等 | ICLR 2026（会议） | 由对照细胞和扰动信息生成扰动后的表达分布，用最大均值差异（MMD）约束预测细胞群和实测细胞群。 |
| [ConR: Contrastive Regularizer for Deep Imbalanced Regression](https://proceedings.iclr.cc/paper_files/paper/2024/file/704357127afabbd5a6eb979a57810767-Paper-Conference.pdf) | Mahsa Keramati 等 | ICLR 2024（会议） | 处理不平衡回归。对真实标签相差较大、模型预测却很接近的样本，施加区分其表示的训练约束。 |
| [Grokking at the Edge of Numerical Stability](https://proceedings.iclr.cc/paper_files/paper/2025/file/c9e6ac15e689e06139d7b39e1667b165-Paper-Conference.pdf#page=8) | Lucas Prieto 等 | ICLR 2025（会议） | 研究长时间训练后的泛化现象。用正交梯度去掉顺着当前权重方向的更新，限制仅靠放大权重带来的变化。 |
| [Conditional Monge Gap enables generalizable single-cell perturbation modelling](https://www.nature.com/articles/s42256-026-01242-8) | Alice Driessen 等 | Nature Machine Intelligence 8（期刊，2026） | 从未配对的对照和处理细胞中学习条件传输映射，结合 Sinkhorn 散度和 Monge Gap 约束预测细胞群的变化。 |
| [MultiPert: An adversarial alignment and dual attention framework for single-cell multi-omics perturbation prediction](https://doi.org/10.1371/journal.pcbi.1014054) | Mengyuan Zhao 等 | PLOS Computational Biology 22（期刊，2026） | 面向单细胞多组学扰动预测，对齐不同模态的表示，用交叉注意力和通道注意力融合 RNA 与蛋白等信号。 |
| [Differential Transformer](https://proceedings.iclr.cc/paper_files/paper/2025/hash/00b67df24009747e8bbed4c2c6f9c825-Abstract-Conference.html) | Tianzhu Ye 等 | ICLR 2025（会议） | 在语言建模中让两组注意力权重相减，减少两组注意力共同关注的无关信息。 |
| [Gated Attention for Large Language Models: Non-linearity, Sparsity, and Attention-Sink-Free](https://papers.nips.cc/paper_files/paper/2025/hash/904e89bb4e632e75fb47f093b620b257-Abstract-Conference.html) | Zihan Qiu 等 | NeurIPS 2025（会议） | 在大语言模型的缩放点积注意力后加入由查询决定的门，控制各维注意力输出的通过量。 |
| [Hyper-Connections](https://proceedings.iclr.cc/paper_files/paper/2025/hash/f1e8ff97057e0c3f6bcb7018c78d4df1-Abstract-Conference.html) | Defa Zhu 等 | ICLR 2025（会议） | 在深层网络中维护多条残差流，用可学习的系数组合各路信息，并让权重随输入变化。 |
| [Rewrite the Stars](https://openaccess.thecvf.com/content/CVPR2024/papers/Ma_Rewrite_the_Stars_CVPR_2024_paper.pdf) | Xu Ma 等 | CVPR 2024（会议） | 针对轻量视觉模型，把输入投影到两条分支后逐元素相乘，产生高阶交互特征。 |
| [FAN: Fourier Analysis Networks](https://proceedings.neurips.cc/paper_files/paper/2025/hash/5fbdcd4d2190682b913c6b39b58e95f0-Abstract-Conference.html) | Yihong Dong 等 | NeurIPS 2025（会议） | 把正弦、余弦基函数和常规非线性映射放在同一层中，研究网络对周期性和非周期性信号的表示。 |
| [Kolmogorov-Arnold Transformer](https://proceedings.iclr.cc/paper_files/paper/2025/hash/bd611df389a2e2fd6baa43c381b2b012-Abstract-Conference.html) | Xingyi Yang、Xinchao Wang | ICLR 2025（会议） | 以图像分类等任务检验分组共享的有理激活函数，降低逐连接学习非线性函数的成本。 |
| [Learning Adaptive Perturbation-Conditioned Contexts for Robust Transcriptional Response Prediction](https://proceedings.mlr.press/v306/piao26a.html) | Yinhua Piao 等 | ICML 2026（会议，PMLR 306） | 针对不同扰动选择稀疏的相关子图，抑制非响应基因的虚假波动，并强调有响应基因。 |
| [sc2Flow: Mitigating Mean Prediction Bias in Single-Cell Perturbation with Dual-Stage Flow Matching](https://ijcai.org/proceedings/2026/757) | Hanwen Lyu、Jiawei Luo | IJCAI 2026（会议） | 先用离散流预测哪些基因表达，再建模表达幅度，处理单细胞响应中的零值和细胞间差异。 |
| [Advancing regulatory variant effect prediction with AlphaGenome](https://www.nature.com/articles/s41586-025-10014-0) | Žiga Avsec 等 | Nature 649（期刊，2026） | 由 DNA 序列预测多种基因组信号及变异效应。部分输出头给不同信号轨道设置独立的正倍率。 |
| [LoRA: Low-Rank Adaptation of Large Language Models](https://openreview.net/forum?id=nZeVKeeFYf9) | Edward J. Hu 等 | ICLR 2022（会议，预印本 2021） | 冻结语言模型的预训练权重，训练两个小矩阵，以它们的乘积表示权重增量。 |
| [Beyond Independent Genes: Learning Module-Inductive Representations for Single-Cell Gene Perturbation Prediction](https://proceedings.mlr.press/v306/ruan26b.html) | Jiafa Ruan 等 | ICML 2026（会议，PMLR 306） | 从基因模块的联系中学习单细胞基因扰动表示，利用相关基因共享的信息进行预测。 |
