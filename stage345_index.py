"""Local adaptations. Keep paper names distinct from the run names used in the score table."""
from pathlib import Path
import math, json, hashlib
from collections import defaultdict
from statistics import fmean, stdev

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'stage345'
PAPERS_345={
'MultiPert':('MultiPert: An adversarial alignment and dual attention framework for single-cell multi-omics perturbation prediction','Mengyuan Zhao 等','PLOS Computational Biology 22（期刊，2026）','https://doi.org/10.1371/journal.pcbi.1014054','面向单细胞多组学扰动预测，对齐不同模态的表示，用交叉注意力和通道注意力融合 RNA 与蛋白等信号。'),
'Diff':('Differential Transformer','Tianzhu Ye 等','ICLR 2025（会议）','https://proceedings.iclr.cc/paper_files/paper/2025/hash/00b67df24009747e8bbed4c2c6f9c825-Abstract-Conference.html','在语言建模中让两组注意力权重相减，减少两组注意力共同关注的无关信息。'),
'Gated':('Gated Attention for Large Language Models: Non-linearity, Sparsity, and Attention-Sink-Free','Zihan Qiu 等','NeurIPS 2025（会议）','https://papers.nips.cc/paper_files/paper/2025/hash/904e89bb4e632e75fb47f093b620b257-Abstract-Conference.html','在大语言模型的缩放点积注意力后加入由查询决定的门，控制各维注意力输出的通过量。'),
'Hyper':('Hyper-Connections','Defa Zhu 等','ICLR 2025（会议）','https://proceedings.iclr.cc/paper_files/paper/2025/hash/f1e8ff97057e0c3f6bcb7018c78d4df1-Abstract-Conference.html','在深层网络中维护多条残差流，用可学习的系数组合各路信息，并让权重随输入变化。'),
'Star':('Rewrite the Stars','Xu Ma 等','CVPR 2024（会议）','https://openaccess.thecvf.com/content/CVPR2024/papers/Ma_Rewrite_the_Stars_CVPR_2024_paper.pdf','针对轻量视觉模型，把输入投影到两条分支后逐元素相乘，产生高阶交互特征。'),
'FAN':('FAN: Fourier Analysis Networks','Yihong Dong 等','NeurIPS 2025（会议）','https://proceedings.neurips.cc/paper_files/paper/2025/hash/5fbdcd4d2190682b913c6b39b58e95f0-Abstract-Conference.html','把正弦、余弦基函数和常规非线性映射放在同一层中，研究网络对周期性和非周期性信号的表示。'),
'KAT':('Kolmogorov-Arnold Transformer','Xingyi Yang、Xinchao Wang','ICLR 2025（会议）','https://proceedings.iclr.cc/paper_files/paper/2025/hash/bd611df389a2e2fd6baa43c381b2b012-Abstract-Conference.html','以图像分类等任务检验分组共享的有理激活函数，降低逐连接学习非线性函数的成本。'),
'AdaPert':('Learning Adaptive Perturbation-Conditioned Contexts for Robust Transcriptional Response Prediction','Yinhua Piao 等','ICML 2026（会议，PMLR 306）','https://proceedings.mlr.press/v306/piao26a.html','针对不同扰动选择稀疏的相关子图，抑制非响应基因的虚假波动，并强调有响应基因。'),
'sc2Flow':('sc2Flow: Mitigating Mean Prediction Bias in Single-Cell Perturbation with Dual-Stage Flow Matching','Hanwen Lyu、Jiawei Luo','IJCAI 2026（会议）','https://ijcai.org/proceedings/2026/757','先用离散流预测哪些基因表达，再建模表达幅度，处理单细胞响应中的零值和细胞间差异。'),
'AlphaGenome':('Advancing regulatory variant effect prediction with AlphaGenome','Žiga Avsec 等','Nature 649（期刊，2026）','https://www.nature.com/articles/s41586-025-10014-0','由 DNA 序列预测多种基因组信号及变异效应。部分输出头给不同信号轨道设置独立的正倍率。'),
'LoRA':('LoRA: Low-Rank Adaptation of Large Language Models','Edward J. Hu 等','ICLR 2022（会议，预印本 2021）','https://openreview.net/forum?id=nZeVKeeFYf9','冻结语言模型的预训练权重，训练两个小矩阵，以它们的乘积表示权重增量。'),
'scBIG':('Beyond Independent Genes: Learning Module-Inductive Representations for Single-Cell Gene Perturbation Prediction','Jiafa Ruan 等','ICML 2026（会议，PMLR 306）','https://proceedings.mlr.press/v306/ruan26b.html','从基因模块的联系中学习单细胞基因扰动表示，利用相关基因共享的信息进行预测。')
}
# run key: (label, site, number of extra trainable parameters)
NEW={
    'MultiCh':('双路通道调节',3,512),
    'DiffAtt':('差分注意力',3,1536),
    'GateAtt':('门控注意力',3,1280),
    'HyperMix':('动态残差混合',3,32),
    'StarDec':('乘法交互',4,3072),
    'FANDec':('傅里叶特征',4,3072),
    'RatDec':('分组有理激活',4,3083),
    'OutSelect':('弱响应选择性调节',5,2000),
    'OutDetect':('表达强度软门',5,2000),
    'OutScale':('逐基因效应缩放',5,2000)}
HISTORY={'F1':('样本量门控',3,3106),'F2':('表达波动门控',3,3106),'F3':('跨背景一致性门控',3,3106),
         'D1':('末层低秩增量',4,34048),'D2':('基因分组解码增量',4,4048)}
CANDIDATES={**NEW,**HISTORY}
LOC={3:('fusion','③ 特征融合'),4:('decoder','④ 解码器'),5:('output','⑤ 输出变换')}
STEPS={
'MultiCh':('MultiPert','只借鉴通道注意力','少数细胞的组合可能只在部分潜在维度提供可靠信息，是否应当逐维调节融合强度？',
    '先算两路 32 维编码的平均值，经 32→8→32 的小网络得到通道系数。每一维的原始和乘以两倍 sigmoid 系数。第二层初始为零，起始倍率为 1。这里使用两路 RNA 模型内部表示，未使用蛋白、额外模态或对抗训练。',
    '根据这一个对照细胞和 Stat3 的编码重新计算 32 个倍率。'),
'DiffAtt':('Diff','两张注意力图相减','两路的共同成分已经在原加法中保留。能否只为它们分歧最大的部分增加修正？',
    '用对照编码与扰动编码之和生成两组 8 维查询，分别对这两路分配注意力。两组权重相减后作用于共享的值向量，结果投回 32 维，加到原有和上。本项目把差分系数固定为 1，未接入整套 Transformer。',
    '两组注意力一致时，新增项为零。预测无需其他细胞的靶点标签。'),
'GateAtt':('Gated','查询相关的注意力输出门','同一靶点面对不同的对照细胞时，交互项需要保留的强度是否不同？',
    '由原来两路之和生成查询，给对照和扰动两个向量分配注意力。对所得 8 维加权结果，再乘由查询决定的逐维 sigmoid 门，投影回 32 维后加到原来的和。原加法始终参与预测。',
    '按当前 Stat3 与对照的编码计算门值，不使用其他目标的预测。'),
'HyperMix':('Hyper','借鉴按输入变化的残差混合','能否只用 32 个参数，让模型为两路编码分配不同的强度？',
    '两路 32 维编码分别做无参数层归一化，再由同一个向量产生两个标量。每一路原有系数 1 加上 0.1 倍的 tanh 输出。项目只在两路相加处混合一次，幅度上限由项目设定。',
    '两路系数都限制在 0.9 至 1.1 之间，既保留对照背景也保留 Stat3 信息。'),
'StarDec':('Star','借鉴逐元素乘法','融合信息进入解码器后，两个特征同时出现的信号是否值得单独表示？',
    '取原解码器第二次层归一化后的 128 维向量，做两路 8 维投影。其中一路经过 ReLU6 后与另一路逐元素相乘，投回 128 维并加回原隐藏层，再接原 ReLU、dropout 和输出层。省略视觉模型的卷积。',
    '在恢复 Stat3 时，交互只发生于原解码器内部。'),
'FANDec':('FAN','正余弦和常规非线性并联','组合细胞较少时，在解码器内用多种非线性函数，能否改善拟合？',
    '在原解码器第二次层归一化后做 4 维投影，分别取正弦与余弦，再与另一路 6 维 GELU 特征拼接。把这 14 维结果投回 128 维并加回原层。与 StarDec 新增参数相同。没有对基因列做傅里叶变换，也没有假设基因按周期排序。',
    '仅对每个样本的隐藏向量计算基函数，原输出层继续读取修正后的隐藏状态。'),
'RatDec':('KAT','借鉴分组有理激活','解码时，一组特征共用一条可学习的非线性曲线，能否兼顾灵活性和小样本稳定性？',
    '将解码器第二次层归一化后的向量投至 12 维，分为三组。各组学习二次多项式分子，分母共享，形式为 1 加一次项和二次项之和的绝对值。结果投回 128 维后加到原隐藏层。此处的分组数和阶数由本项目设置。保留 MLP 主干。',
    '预测使用训练得到的曲线系数，不额外拟合 Stat3 的真实表达。'),
'OutSelect':('AdaPert','借用抑制虚假变化的动机','预测略微偏离对照时，能否学到哪些基因该向对照靠近，哪些应当保留变化？',
    '设解码值与同批训练对照均值之差为 d，训练对照的标准差为 σ。用 sigmoid(−abs(d)/(σ+0.01)) 衡量弱变化程度。模型从原输出中减去这个权重、d 和逐基因 tanh 系数的乘积。系数初始为零，可学收缩也可学放大。没有知识图谱或差异基因标签，弱变化判定是项目假设。',
    '只以原解码结果和同批训练对照统计量计算修正，未使用单 Stat3 测试均值。'),
'OutDetect':('sc2Flow','借鉴检出与幅度分开处理的思路','低表达和高表达基因是否应该使用同一种输出变换？',
    '每个基因学习一个系数 a，把原解码值 y 变为 y × 2 sigmoid(a × y)。初始 a 为零，倍率为 1。这个软门只随原输出和基因参数变化，没有额外的二分类标签、流匹配过程或采样。门值不能解释成实测检出概率。',
    '每个 Stat3 预测表达值经同一基因的软门逐细胞变换，再求批次均值。'),
'OutScale':('AlphaGenome','借鉴各信号独立的正倍率','若一部分基因的预测变化系统性偏大或偏小，能否直接学习各自的校准倍率？',
    '以同批训练对照均值为中心，给每个基因的预测变化乘以 softplus(a) / ln(2)，再加回该均值。参数 a 初始为零，正倍率从 1 开始。围绕对照缩放由本项目设计，未使用序列数据。正倍率保留相对对照的方向，不保证绝对输出为正。',
    '对照统计量固定。逐细胞应用倍率后求均值，测试答案不参与估算倍率。'),
'D1':('LoRA','历史实验，仅借用低秩权重增量','用较低秩的修正改变最后一次投影，能否帮助许多基因共享信息？',
    '原解码器末层的 2,000×128 权重加上两个小矩阵的乘积，内维为 16。左矩阵零初始化，保留原偏置。与常用 LoRA 微调不同，这里所有主干参数仍然更新。',
    '原解码器的最后一层使用修正后的权重生成表达。'),
'D2':('scBIG','历史实验，基因分组是间接启发','同一表达模块内的基因能否共享部分解码参数？',
    '沿用项目 A2 的分组思路。只用可见训练细胞，逐批中心化后投影至 48 维，分成 16 组，每组 125 个基因。每组共享一个 128 维增量方向，每个基因学习一个从零开始的幅度，修正解码末层对应的权重行。分组和权重增量由本项目定义。',
    '用本折固定分组和训练得到的参数解码，无需从测试细胞重新分组。')}
for arm,method in {
    'F1':'对每对条件的样本量 n、m 计算 nm/(n+m)，求均值后取对数。',
    'F2':'计算每组逐基因样本方差除以样本量，将配对两组的值相加后对基因和条件对求平均，取负对数。',
    'F3':'计算每对条件逐基因均值加 0.1 后的 log₂ 差，在不同批次及背景之间取差值向量两两余弦的均值。'
}.items():
    STEPS[arm]=('PerturBench','本项目 B1-3 的独立扩展，无单独发表记录',
        '已知同一扰动在多个组合中的表现后，能否用这些训练信息调节两路的交互？',
        '沿用项目 B1-3 的动态门控 MLP。寻找同一批次、同一搭档背景下有无该扰动的匹配条件，两组都至少两个训练细胞。'+method+'统计量按可见条件标准化，截到 ±2，用一个初值为零的系数加入原门控。它调节两路之和上的增量，没有增加外部预测器。',
        'Stat3 的门控使用训练组合估计的统计量，不需要实测的单 Stat3。')
assert set(STEPS)==set(CANDIDATES)

def supplement(read,r,names,pos,anchors,full,counts,seeds):
    def idx(t):return t['arm'],t['unit'],int(t['seed'])
    new=read(DATA/'runs.csv')
    exp={(a,u,s) for a in CANDIDATES for u in full for s in seeds}
    assert len(exp)==len(new)==1080 and {idx(t) for t in new}==exp
    for a,(label,step,n) in CANDIDATES.items():
        names[a]=label
        anchors[a],pos[a]=LOC[step]
    for t in new:
        a,u,s=k=idx(t)
        assert k not in r and t['target']==u.split('_')[-1]
        assert int(t['n7'])==counts[u] and int(t['extra'])==CANDIDATES[a][2]
        assert len(t['sha'])==64 and t['origin']==('new' if a in NEW else 'archive')
        assert int(t['epochs'])==2500 or int(t['epochs'])==int(t['selected'])+50
        for m in ('cos','mmd','rmse','mmd256'):
            delta=float(t[m])-float(r['Base',u,s][m])
            assert abs(delta-float(t['delta_'+m]))<1e-11
        r[k]=t
    hist=read(DATA/'parent.csv')
    assert len(hist)==72 and {idx(v)for v in hist}=={('B1-3',u,s)for u in full for s in seeds}
    parent={idx(v):v for v in hist}
    by=defaultdict(dict)
    for v in read(DATA/'batches.csv.gz'):
        key=idx(v)
        assert v['batch'] not in by[key] and int(v['n_test'])>0
        by[key][v['batch']]=v
    assert set(by)==exp|set(parent)
    assert len({tuple(sorted(vals))for vals in by.values()})==1
    for key,batches in by.items():
        t=r[key] if key in r else parent[key]
        assert len(batches)==7
        for m in ('cos','mmd','rmse','mmd256'):
            q=fmean(float(x[m])for x in batches.values())
            assert math.isfinite(q) and abs(q-float(t[m]))<1e-10,(key,m,q,t[m])
    checks=read(DATA/'checks.csv.gz')
    assert len(checks)==720 and {idx(v)for v in checks}=={(a,u,s)for a in NEW for u in full for s in seeds}
    seen={}
    for t in checks:
        a,u,s=k=idx(t)
        assert r[k]['sha']==t['receipt'] and int(t['trainable'])==627984+CANDIDATES[a][2]
        assert t['off_verified']=='True' and float(t['grad'])>0 and float(t['on_off_max_abs_val'])>=0
        identity=tuple(t[k] for k in ('initial','order','output','val_ctrl','original'))
        assert seen.setdefault((u,s),identity)==identity and r['Base',u,s]['sha']==t['original']
    meta=json.loads((DATA/'provenance.json').read_bytes())
    check=meta['public_replay']
    for fn,key in (('adaptation.py','adaptation_sha'),('module345.py','module_sha')):
        assert hashlib.sha256((DATA/fn).read_bytes()).hexdigest()==check[key]
    assert hashlib.sha256((DATA/'plan.md').read_bytes()).hexdigest()==meta['plan_sha256']
    assert check['prediction_rows']==720*379 and check['checkpoints']==720
    assert check['max_absolute_expression_difference']==0 and check['max_absolute_validation_difference']<1e-7
    assert check['validation_bypass_verified'] and check['lock_sha']==meta['lock_sha256']
    print('Verified 720 new fits, 360 archived fits, 72 predecessor records and 8064 batch scores.')
    return parent

def contrasts(a,hist,small,full,r,seeds):
    if a not in ('F1','F2','F3'):return []
    out=['','### 与前代 B1-3 单独比较','',
         'B1-3 以对照编码产生门值，调节由两路特征拼接后得到的残差。这里仅给它的门控增加一个统计量系数。下表的差值以[前代 B1-3](../stage345/parent.csv)为参照，排除基础门控的贡献。','',
         '| 方向 | B1-3 余弦 | Δ Cosine logFC ↑ | Δ MMD PCA ↓ | Δ RMSE ↓ | 余弦上涨种子 |','|---|---:|---:|---:|---:|---:|']
    for label,g in [('小样本 9 方向',small),('全部 12 方向',full)]:
        p=fmean(float(hist['B1-3',u,s]['cos'])for u in g for s in seeds)
        diffs=[[fmean(float(r[a,u,s][m])-float(hist['B1-3',u,s][m])for u in g) for s in seeds] for m in ('cos','mmd','rmse')]
        out.append(f'| {label} | {p:.6f} | '+' | '.join(f'{fmean(x):+.6f}'for x in diffs)+f' | {sum(d>0 for d in diffs[0])}/6 |')
    return out

def report(avg,diff,small,full,seeds,rises,r):
    t=['# GSE90063 零测 · ③ 融合、④ 解码、⑤ 输出','',
       '[小样本总表](../README.md#ranking) · [全部方向总表](../all.md) · [文献和说明](../sources.md#fusion) · [模块源码](module345.py) · [接入位置](adaptation.py) · [训练曲线合集](curves.pdf)','',
       '本轮十项均在原始 LatentAdditive 上单独改一处，从同一随机初始化分别训练。没有叠加 BB、A1 或其他模块。另补录五项历史实验，不算作本轮新训练。点击代号可查看论文、算法位置、单靶预测实例、选轮记录及 12 个方向的训练和验证曲线。','',
       '| 位置 | 更新了什么 | 预测仍依赖什么 |','|---|---|---|',
       '| ③ 特征融合 | 在两路特征的和上增加交互，或调节两路贡献 | 对照编码、扰动编码、原加法和原解码器 |',
       '| ④ 解码器 | 在原解码器第二次层归一化后增加残差 | 原隐藏层、非线性和 2,000 维末层 |',
       '| ⑤ 输出变换 | 在原解码器末层输出之后、计算损失之前逐基因变换 | 原解码值，部分方案还用同批训练对照统计量 |','',
       '⑤ 的变换参与训练和推断，不能脱离原解码器独立预测。所有主干参数均参与更新。每个新配置归零新增投影或系数后从原版输出开始，训练后取可见验证集前 128 个样本，绕过新增路径确认同权重主干能恢复原计算。表格对照始终是独立训练的原版权重。','',
       '## 十个新方法的结果','',
       '小样本指三靶条件训练细胞不足 50 个的第 2 至 4 组。全体在此基础上加上第 1 组，两个范围有重叠。每个方向汇总 6 个种子。三项同时改善要求余弦上升、MMD 和 RMSE 都下降。种子计数按各自跨方向均值，方向计数按各自跨种子均值。差值按未取整结果计算。','']
    for g,label in ((small,'小样本 9 方向'),(full,'全部 12 方向')):
        top=sorted(NEW,key=lambda a:-avg(a,g)[0])
        t+=['### '+label,'',
           '| 方法 | 位置 | Cosine logFC ↑ | MMD PCA ↓ | RMSE ↓ | Δ 余弦 | Δ MMD | Δ RMSE | 余弦上涨方向 | 余弦上涨种子 | 三项改善种子 |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        def cell(a):return ' | '.join(f'{v:.6f}' for v in avg(a,g))
        t.append('| [原版](../methods/Base.md) | 参照 | '+cell('Base')+' | — | — | — | — | — | — |')
        joint=[]
        for a in top:
            d=diff(a,g)
            vals=' | '.join(f'{v:+.6f}' for v in d)
            good=lambda x:x[0]>0 and x[1]<0 and x[2]<0
            if good(d):joint.append(a)
            both=sum(good(avg(a,g,[s],ref='Base'))for s in (42,314,2718,51735,44345,37769))
            hits=sum(v>0 for v in seeds(a,g))
            site=LOC[NEW[a][1]][1]
            t.append(f'| [{a}](../methods/{a}.md) | {site} | {cell(a)} | {vals} | {rises(a,g)}/{len(g)} | {hits}/6 | {both}/6 |')
        c=sum(diff(a,g)[0]>0 for a in NEW)
        t+=['',f'本范围有 {c}/10 项的余弦高于原版。'+('三项均值同时改善的有 '+ '、'.join(joint)+'。' if joint else '没有方案同时改善三项均值。'),'']
    t+=['## 三个位置中，哪一处值得继续研究','',
        '以下是查看结果后的探索性判断。主要看小样本余弦，同时检查两项误差、分种子和分方向变化。','',
        f"- **③ 特征融合**。四项里 [HyperMix](../methods/HyperMix.md) 的小样本余弦增量最大（{diff('HyperMix',small)[0]:+.6f}），加上第 1 组后变为 {diff('HyperMix',full)[0]:+.6f}。[DiffAtt](../methods/DiffAtt.md) 的三项小样本均值均有改善，但余弦只提高 {diff('DiffAtt',small)[0]:.6f}。",
        f"- **④ 解码器**。重点看 [RatDec](../methods/RatDec.md)。小样本余弦提高 {diff('RatDec',small)[0]:.6f}，6 个种子均提高。不过 MMD PCA 增加 {diff('RatDec',small)[1]:.6f}，预测分布与实测分布的差异略大。",
        f"- **⑤ 输出变换**。建议优先复核 [OutDetect](../methods/OutDetect.md)。小样本余弦提高 {diff('OutDetect',small)[0]:.6f}，MMD PCA 降低 {-diff('OutDetect',small)[1]:.6f}，RMSE 降低 {-diff('OutDetect',small)[2]:.6f}。小样本下 6 个种子各自的三项均值均改善，全部方向下为 5 个。",'',
        '两项候选的改善都不均匀。下表用各方向六种子的余弦均值与独立训练的原版比较。','',
        '| 新配置 | 小样本提升最大方向 | 该方向 Δ | 小样本下降方向及 Δ |','|---|---|---:|---|']
    for a in ('RatDec','OutDetect'):
        dd={u:diff(a,[u])[0] for u in small}
        def title(u):return '第 '+u.split('__')[1][5:]+' 组 '+u.rsplit('_',1)[1]
        best=max(dd,key=dd.get)
        neg='、'.join(f'{title(u)} {v:+.6f}' for u,v in dd.items()if v<0)
        t.append(f'| {a} | {title(best)} | {dd[best]:+.6f} | {neg} |')
    t+=['',f"这十项改动的小样本余弦均未超过既有的 [A1](../methods/A1.md)（{avg('A1',small)[0]:.6f}）。[A1＋BB](../methods/A1BB.md) 还使用了带约束的额外微调，单纯比较名次无法归因于主干结构。",'']
    t+=['## 小样本结果在各个随机种子下是否一致','',
        '每列都是该种子下 9 个方向的 Cosine logFC 均值减去同种子的原版。正数代表优于原版。最后一列是 6 个配对差值的样本标准差。下表包含全部新增配置，出现负值也保留。','',
        '| 方法 | 42 | 314 | 2718 | 51735 | 44345 | 37769 | 差值标准差 |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for a in sorted(NEW,key=lambda a:-avg(a,small)[0]):
        ds=seeds(a,small)
        t.append(f'| [{a}](../methods/{a}.md) | '+' | '.join(f'{x:+.6f}' for x in ds)+f' | {stdev(ds):.6f} |')
    t+=['','## 训练与验证','',
        '按下面的顺序查看 [16 页曲线](curves.pdf)。每页有 12 个方向，每个方向分别绘制 6 组实际训练和验证 MSE。点击表中名称可查看该项的单独图片。第 1 页为独立训练的原版，第 2–11 页为新增，第 12–16 页为补录。','',
        '| 页 | 配置 | 来源 | 训练轮数范围 | 最低验证 MSE 所在轮次范围 | 连续 50 轮无改善后停止 |',
        '|---:|---|---|---:|---:|---:|']
    for j,a in enumerate(['Base',*CANDIDATES],1):
        sub=[v for (b,u,s),v in r.items() if b==a]
        assert len(sub)==72
        epoch=[int(t['epochs'])for t in sub]
        selected=[int(t['selected'])for t in sub]
        n=sum(e-k==50 for e,k in zip(epoch,selected))
        origin='原版' if a=='Base' else '新训练' if a in NEW else '补录'
        t.append(f'| {j} | [{a}](../curves/{a}.png) | {origin} | {min(epoch)}–{max(epoch)} | {min(selected)}–{max(selected)} | {n}/72 |')
    t+=['','早停只说明在指定的等待轮数内，可见条件的验证误差没有刷新最低值。它不能证明训练达到全局最优，也不能证明对隐藏靶点的预测已收敛。','']
    t+=['## 补录范围与验证方法','',
       'F1、F2、F3 在前代 B1-3 门控上分别加入一种统计量，D1、D2 修改原解码器的权重。五项均来自先前独立训练的记录，使用与本轮相同的 72 个原版对照。它们在两份总表用 🔹 标注。前代仅用于单独比较统计量的增量，详见 [F1](../methods/F1.md)、[F2](../methods/F2.md)、[F3](../methods/F3.md)。','',
       '十项新实验在训练前固定方案，原版与新配置的主干初始化、首批输出、训练顺序和验证配对均有核对。固定种子 42、314、2718、51735、44345、37769。每批 128 个细胞，用原高斯重建损失，Adam 学习率 0.0003，权重衰减 1e−8。最多 2,500 轮，连续 50 轮非目标验证 MSE 未下降则停止，选最早达到最低值的一轮。每个配置的三项测试分数使用同一个验证检查点。','',
       '训练和验证均排除目标单靶。所有 720 个新训练结果封存后，再对 7 个批次分别评分并等权汇总。余弦按基因均值加 0.1 后相对同批对照计算 log₂ 倍数变化。MMD PCA 以 100 个主成分为主，另保留 256 维核对。测试细胞仅在封存后参与评分用的 PCA 拟合和指标计算。详见[统一评分协议](../byloss/protocol.md)。同一数据反复探索，参数量也不都相同。种子衡量训练随机性，不能代替独立数据集验证。','',
       '### 核验文件','',
       '- [逐次成绩](runs.csv) 包含本轮 720 条和补录 360 条，origin 区分 new 与 archive。另存 [B1-3 参照](parent.csv)。',
       '- [批次成绩](batches.csv.gz) 可复算 1,152 次评估的 8,064 条分批得分。[一致性检查](checks.csv.gz) 保留新训练的主干、样本顺序和检查点摘要以及激活变化。每条记录的 on_off_max_abs_val 是验证输入上的诊断，不用于排名。',
       '- 用公开的前向计算代码重新载入本机 720 份选中权重，共核对 272,880 行、每行 2,000 个基因的预测表达，与存档最大绝对差为 0。每份权重均在全部可见验证样本上核对绕过改动时的主干输出。这项检查只验证实现一致性。详情见 [public_replay 字段](provenance.json)。',
       '- [训练计划](plan.md) · [训练文件校验摘要](provenance.json) · [合并排名 CSV](../ranking.csv)。运行 \x60python -B byloss/verify.py\x60 核验公开结果与曲线。公开代码包含模块实现和接法，仅凭本仓库不能从头复现训练，原始矩阵和模型权重保留在本机。']
    return t
