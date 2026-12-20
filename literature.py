"""Publication metadata and project-specific explanations, separate from measured scores."""
# Key, title, author, publication, stable paper link, original problem and mechanism.
PAPERS = {
    'PerturBench': (
        'PerturBench: Benchmarking Machine Learning Models for Cellular Perturbation Analysis',
        'Yan Wu 等', 'NeurIPS 2025 · Datasets and Benchmarks Track（会议）',
        'https://proceedings.neurips.cc/paper_files/paper/2025/hash/8aee537279a66ced96319dfca3c00002-Abstract-Datasets_and_Benchmarks_Track.html',
        '统一比较单细胞扰动响应预测模型。LatentAdditive 是其中的基线之一，分别编码对照细胞和扰动，再把两种表示相加解码。'),
    'Systema': (
        'Systema: a framework for evaluating genetic perturbation response prediction beyond systematic variation',
        'Ramon Viñas Torné 等','Nature Biotechnology 44（期刊，2025 在线，2026 卷期）',
        'https://www.nature.com/articles/s41587-025-02777-8',
        '研究遗传扰动评测中的共同变化，检验模型能否区分不同扰动的特异反应。'),
    'scTab': (
        'scTab: Scaling cross-tissue single-cell annotation models',
        'Felix Fischer 等','Nature Communications 15（期刊，2024）',
        'https://www.nature.com/articles/s41467-024-51059-5',
        '在跨组织细胞注释中，利用同类细胞在不同供体间的表达差异构造训练样本。'),
    'FiLM': (
        'FiLM: Visual Reasoning with a General Conditioning Layer',
        'Ethan Perez 等','AAAI 2018（会议）',
        'https://aaai.org/papers/11671-film-visual-reasoning-with-a-general-conditioning-layer/',
        '在视觉问答中，把问题编码为逐特征的缩放和平移量，控制图像网络中间层的响应。'),
    'InDyVAE': (
        'InDyVAE: An interaction and dependency-aware variational autoencoder for single-cell perturbation response generation',
        'Qi Yu 等','Computational Biology and Chemistry（期刊，2026 年 10 月在线，编入 2027 年第 126 卷）',
        'https://doi.org/10.1016/j.compbiolchem.2026.109514',
        '用变分自编码器生成单细胞扰动响应，建模组合成员的相互作用以及细胞状态对响应的影响。'),
    'PrePR-CT': (
        'Predicting and interpreting cell-type-specific drug responses in the small-data regime using inductive priors',
        'Reem Alsulami 等','Nature Machine Intelligence 8（期刊，2026）',
        'https://www.nature.com/articles/s42256-026-01202-2',
        '预测不同细胞类型的药物转录响应。用图注意力编码共表达关系，把细胞类型信息引入小样本预测。'),
    'Pruthi': (
        'Compositional Models for Estimating Causal Effects',
        'Purva Pruthi、David Jensen','CLeaR 2025（会议，PMLR 275）',
        'https://proceedings.mlr.press/v275/pruthi25a.html',
        '估计由多个组件构成的对象受到干预后的结果。各组件复用自己的预测网络，再按组合结构汇总。'),
    'MLET': (
        'Enhancing Cross-Category Learning in Recommendation Systems with Multi-Layer Embedding Training',
        'Zihao Deng 等','ACML 2023（会议，论文集 PMLR 222 于 2024 年出版）',
        'https://proceedings.mlr.press/v222/deng24a.html',
        '在推荐系统点击率预测中，为稀有类别引入更宽的中间表示，通过两个矩阵的乘积学习类别嵌入。'),
    'Sequential': (
        'Structured Learning of Compositional Sequential Interventions',
        'Jialin Yu 等','NeurIPS 2024（会议）',
        'https://proceedings.neurips.cc/paper_files/paper/2024/hash/d10c7e24c96db4b222688efd11b02940-Abstract-Conference.html',
        '预测未见过的时序干预组合。将不同时间的干预因子逐维相乘，再结合个体特征预测结果。'),
    'PolySAE': (
        'PolySAE: Modeling Feature Interactions in Sparse Autoencoders via Polynomial Decoding',
        'Panagiotis Koromilas 等','ICML 2026（会议，PMLR 306）',
        'https://proceedings.mlr.press/v306/koromilas26a.html',
        '为解释语言模型的内部表示，在稀疏自编码器的解码端用低秩分解表示二阶及更高阶特征交互。'),
    'SiLU': (
        'Sigmoid-weighted linear units for neural network function approximation in reinforcement learning',
        'Stefan Elfwing 等','Neural Networks 107（期刊，2018，预印本 2017）',
        'https://www.sciencedirect.com/science/article/pii/S0893608017302976',
        '在强化学习中系统研究 SiLU 激活。它将输入乘以自身的 sigmoid 值，让负输入也能传递部分信号。'),
    'AGLU': (
        'Adaptive Parametric Activation',
        'Konstantinos Panagiotis Alexandridis 等','ECCV 2024（会议）',
        'https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/07153.pdf',
        '在视觉分类中研究可调形状的激活函数，让网络学习对正负输入的敏感程度和不对称性。'),
    'DyT': (
        'Transformers without Normalization',
        'Jiachen Zhu 等','CVPR 2025（会议）',
        'https://openaccess.thecvf.com/content/CVPR2025/papers/Zhu_Transformers_without_Normalization_CVPR_2025_paper.pdf',
        '在 Transformer 中用动态双曲正切、逐通道缩放和平移替换归一化操作。'),
    'DoRA': (
        'DoRA: Weight-Decomposed Low-Rank Adaptation',
        'Shih-Yang Liu 等','ICML 2024（会议，PMLR 235）',
        'https://proceedings.mlr.press/v235/liu24bn.html',
        '为高效微调预训练模型，将权重分成幅度与方向，单独学习幅度并对方向作低秩更新。'),
    'VeRA': (
        'VeRA: Vector-based Random Matrix Adaptation',
        'Dawid J. Kopiczko 等','ICLR 2024（会议）',
        'https://proceedings.iclr.cc/paper_files/paper/2024/file/1b53ad08de383a049e9668a9d0b6a053-Paper-Conference.pdf',
        '在语言和视觉模型微调时共享固定的随机低秩矩阵，只为各层学习缩放向量，降低额外参数开销。'),
    'scDFM': (
        'scDFM: Distributional Flow Matching Model for Robust Single-Cell Perturbation Prediction',
        'Chenglei Yu 等','ICLR 2026（会议）',
        'https://proceedings.iclr.cc/paper_files/paper/2026/hash/75f029a1289a47aa99c86588239f0c12-Abstract-Conference.html',
        '由对照细胞和扰动信息生成扰动后的表达分布，用最大均值差异（MMD）约束预测细胞群和实测细胞群。'),
    'ConR': (
        'ConR: Contrastive Regularizer for Deep Imbalanced Regression',
        'Mahsa Keramati 等','ICLR 2024（会议）',
        'https://proceedings.iclr.cc/paper_files/paper/2024/file/704357127afabbd5a6eb979a57810767-Paper-Conference.pdf',
        '处理不平衡回归。对真实标签相差较大、模型预测却很接近的样本，施加区分其表示的训练约束。'),
    'Ortho': (
        'Grokking at the Edge of Numerical Stability',
        'Lucas Prieto 等','ICLR 2025（会议）',
        'https://proceedings.iclr.cc/paper_files/paper/2025/file/c9e6ac15e689e06139d7b39e1667b165-Paper-Conference.pdf#page=8',
        '研究长时间训练后的泛化现象。用正交梯度去掉顺着当前权重方向的更新，限制仅靠放大权重带来的变化。'),
    'Monge': (
        'Conditional Monge Gap enables generalizable single-cell perturbation modelling',
        'Alice Driessen 等','Nature Machine Intelligence 8（期刊，2026）',
        'https://www.nature.com/articles/s42256-026-01242-8',
        '从未配对的对照和处理细胞中学习条件传输映射，结合 Sinkhorn 散度和 Monge Gap 约束预测细胞群的变化。'),
}
