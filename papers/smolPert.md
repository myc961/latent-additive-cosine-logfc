# smolPert · 使用分子指纹的 Latent Additive

[返回论文对照表](../README.md#paper-results) · [全部方向](../all.md#ranking)

Markelova 等，International Journal of Molecular Sciences，2026 年，27 卷，11513。[scFMVAE: A Chemically Conditioned Flow-Matching Variational Autoencoder for Transcriptional Response Prediction from Single-Cell Data](https://www.mdpi.com/1422-0067/27/24/11513)

## 改了哪一步

论文用 smolPert 中的 LA 作对照模型。在第①步使用 MACCS 分子指纹提供药物结构信息。作者另行提出的 scFMVAE 是参加比较的独立模型。

## 原表中的对照是谁

sci-Plex3 实验将六种 HDAC 抑制剂全部排除在拟合和模型选择之外，检验模型对未见化合物的预测。[正文及图 4](https://www.mdpi.com/1422-0067/27/24/11513)中能直接核对下列结果。

| 指标 | 同背景均值基线 | LA（MACCS） | LA 减同背景均值 |
|---|---:|---:|---:|
| logFC RMSE ↓ | 0.208 | 0.104 | −0.104 |
| 前 100 个差异基因的 Jaccard 相似度 ↑ | 0.013 | 0.034 | +0.021 |

按展示均值，logFC RMSE 相对同背景均值降低 (0.208 − 0.104) ÷ 0.208 = **50%**。该比较没有将只输入药物编号的 LA 作为分母。正文中 scFMVAE 的 0.088 也不能记在 LA 名下。

另一个已见化合物实验比较不同输入表示，见原文图 5。未核实补充表 S8 中逐项数值，故不填该实验的改动差值。GSE90063 是基因扰动任务，现有靶点标签不提供相同的化合物结构信息。
