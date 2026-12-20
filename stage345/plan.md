# ③ 融合、④ 解码、⑤ 输出的十项独立实验

本次只做 GSE90063 零测。每个方案与同一份已归档的原始 LatentAdditive 逐方向、逐种子比较，不与 A1 或 BB 组合。72 个原版复用。正式新增 10 × 4 组 × 3 个目标 × 6 个种子共 720 次。种子为 42、314、2718、51735、44345、37769。小样本主表为三靶训练细胞少于 50 的第 2、3、4 组，副表为全部 12 方向。两张表有重叠。重复使用历史测试集，只做探索，不能用测试结果选轮、修改本轮方案或证明跨数据集泛化。

| 位置 | 代号 | 文献启发的局部机制 | 本项目的实现 |
|---|---|---|---|
|③|MultiCh|[MultiPert](https://doi.org/10.1371/journal.pcbi.1014054)|两路向量均值经过 32→8→32，逐通道调节原有和，零初始化时保持原样。|
|③|DiffAtt|[Differential Transformer](https://proceedings.iclr.cc/paper_files/paper/2025/hash/00b67df24009747e8bbed4c2c6f9c825-Abstract-Conference.html)|两个 8 维注意力头在两路上分配权重，取差，差分系数固定为 1。|
|③|GateAtt|[Gated Attention](https://papers.nips.cc/paper_files/paper/2025/hash/904e89bb4e632e75fb47f093b620b257-Abstract-Conference.html)|以两路之和查询两路，注意力加权后加查询相关的 8 维门。|
|③|HyperMix|[Hyper-Connections](https://proceedings.iclr.cc/paper_files/paper/2025/hash/f1e8ff97057e0c3f6bcb7018c78d4df1-Abstract-Conference.html)|共享权重按两路输入调整残差。归一化后用 tanh 和固定幅度 0.1。|
|④|StarDec|[Rewrite the Stars](https://openaccess.thecvf.com/content/CVPR2024/papers/Ma_Rewrite_the_Stars_CVPR_2024_paper.pdf)|第二次归一化后，两路 8 维表示相乘，其中一路经过 ReLU6。|
|④|FANDec|[FAN](https://proceedings.neurips.cc/paper_files/paper/2025/hash/5fbdcd4d2190682b913c6b39b58e95f0-Abstract-Conference.html)|4 维频率映射的正余弦和 6 维 GELU 特征并联。|
|④|RatDec|[Kolmogorov-Arnold Transformer](https://proceedings.iclr.cc/paper_files/paper/2025/hash/bd611df389a2e2fd6baa43c381b2b012-Abstract-Conference.html)|12 维映射，三组可学二阶有理函数，共享分母。|
|⑤|OutSelect|[AdaPert](https://proceedings.mlr.press/v306/piao26a.html)|借抑制伪响应的思路，用同批训练对照均值和标准差构造弱变化软门，允许学习衰减或放大。|
|⑤|OutDetect|[sc2Flow](https://ijcai.org/proceedings/2026/757)|借表达检出与幅度分离思路，原解码值乘以 2 sigmoid(逐基因参数 × 原值)，无流匹配或独立分类监督。|
|⑤|OutScale|[AlphaGenome](https://www.nature.com/articles/s41586-025-10014-0)|借用逐通道正倍率，调整每个基因偏离同批训练对照均值的幅度。|

各条是局部移植或受启发的项目设计，不是论文全模型。所有条件保留两路编码、原加法和解码器的全部 627,984 个可训练参数。⑤只能使用原解码结果、已知批次及对应训练对照统计量，没有独立预测器。各方案只训练一种改动。初始化和第一批输出与已存档原版逐值核对，固定验证配对，共同轮次核对训练顺序，关闭分支只核验计算图，无关主分数。保持原版重建损失和 Adam 训练，批量 128，学习率 0.0003，权重衰减 1e-8，最多 2500 轮，验证重建 MSE 连续 50 轮无改善早停，并列取最早。按原模型控制初始化和批次，不按参数量匹配所有方案。拟合脚本不载入目标单靶实测值。训练后回读权重，复核预测，封存所有配置后再统一评分。

主指标为 2000 个基因按批计算的 Cosine logFC，伪计数 0.1。附 MMD PCA（100 维主值，256 维复算）及 RMSE，均按七个捕获批次、目标方向和种子等权。全部比较保留退步方向。阈值和宽度只为本轮实验设置。不根据结果改变主表范围。
