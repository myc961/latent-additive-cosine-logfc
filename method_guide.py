from literature import PAPERS as EARLIER_PAPERS
import stage345_index as ext
PAPERS={**EARLIER_PAPERS,**ext.PAPERS_345}

# Source key, relationship to the paper, motivation, actual change, inference behavior.
DESIGN = {
'Base': ('PerturBench','主干论文',
    '已知对照细胞的表达和扰动标签，模型要预测扰动后的表达。原版给出了检验其他改动所需的共同起点。',
    '表达 MLP 读取一个对照细胞的 2,000 个基因和 7 位批次标记。扰动 MLP 读取三个靶点的 0/1 标签。两路各得到 32 维向量，逐维相加后再拼上批次标记，原 MLP 解码器输出 2,000 个基因的表达。训练沿用高斯重建目标。',
    '同一套扰动编码器在双靶和三靶条件下见过 Stat3 这一位。单独开启这一位，即可查询单靶响应。'),
'I1': ('Systema','问题启发，输入列由本项目设计',
    '若不同扰动引起部分共同变化，细胞少的条件能否从其他可见条件借到这部分信息？',
    '在三位标签之外，派生一位“至少一个靶点被扰动”。对照取 0，其余取 1。它乘上一列从零开始学习的 128 维权重，加到扰动编码器第一层。Systema 研究共同变化对评估的影响，这列输入由本项目提出。',
    '单 Stat3 的标记为 1，沿用其他扰动也训练过的权重。共同变化过强时，不同单靶的预测也可能变得过于接近。'),
'Aug': ('scTab','借用表达差增广',
    '没有一一对应的干预前后细胞，随机抽到哪个对照可能影响训练。这里检验模型能否减少对单个对照的依赖。',
    '每个捕获批次的训练对照固定分成两半，取两半均值差的四分之一。训练时随机把这个差向量加到或减自输入，负值截为 0。实测训练响应和扰动标签不变。原文跨供体的操作在这里改为同批次分半。',
    '预测用原始对照，不再加减差向量。模型沿用原版网络。'),
'H4': ('FiLM','移植逐特征调节',
    '两路向量相加后，解码器还需要额外的靶点信息吗？',
    '把 32 维扰动表示送入一个零初始化的线性层，产生 128 个尺度修正和 128 个偏移。在解码器第二次归一化后、ReLU 前，把每个隐藏值乘以 1 加对应尺度修正，再加偏移。位置和初始化由本项目确定。',
    '单 Stat3 标签也产生一组调节量。仍由原解码器的末层给出 2,000 个预测值。'),
'A1': ('InDyVAE','借鉴组合成员的交互建模',
    'Stat3 单独出现的细胞被隐藏后，模型能否从多个含 Stat3 的组合中，学到一份可复用的靶点表示？',
    '为三个靶点各学一个 32 维向量。出现的靶点先贡献自身向量，再根据其余搭档向量的和计算逐维修正。把两部分合并后投影，加到原扰动编码上。共享向量、搭档修正和投影是本项目的实现，保留 LatentAdditive 解码器。',
    '单靶没有搭档，修正项按公式自然为零。共享向量仍起作用。可比较去掉搭档项后独立训练的 [A1-1](A1-1.md)。'),
'A1-1': ('InDyVAE','本项目对 A1 做的简化对照',
    'A1 的变化究竟来自复用靶点表示，还是还需要显式的搭档修正？',
    '从训练开始就去掉 A1 的搭档项。每个靶点保留一行 32 维向量，按标签选出后求和，经共享的 32×32 投影加回原扰动编码。这个配置同时是宽度实验的 32 维参照。',
    '预测只取 Stat3 对应的向量并投影。与 A1 的比较来自各自重新训练的权重。'),
'A1-2': ('InDyVAE','本项目对 A1 的固定衰减对照',
    '组合细胞数较少时，搭档修正可能受噪声影响。这里检验统一减弱这项修正能否保留更多共享信息。',
    '在本折取三个双靶和一个三靶的训练细胞数。用每组数量除以它与四组数量中位数之和，再按组内细胞数加权平均，得到一个固定系数。A1 的搭档项乘这个系数，自身向量不变。同一折内所有组合使用同一个系数。',
    '预测单靶时沿用自己训练出的共享向量，搭档项为零。固定系数只在存在搭档时产生影响。'),
'E3': ('InDyVAE','本项目在 A1-2 上设计的可学习增益',
    '同一靶点出现在不同组合时，共享向量是否应该始终按相同强度加入？',
    '保留 A1-2 的固定搭档系数。由三位扰动标签经一个带偏置的 3→3 线性层，再经 sigmoid 乘 2，得到三个初始为 1 的增益。只对激活靶点的自身向量加权。与 A1-2 相比，额外使用 12 个参数。',
    '输入单 Stat3 标签时只取它对应的增益。单靶没有搭档，但增益仍改变共享向量的强度。'),
'Graph': ('PrePR-CT','迁移对照共表达图和图注意力',
    '同一靶点在不同批次的细胞背景可能不同。可否从对照细胞估计这种差异，再调节扰动表示？',
    '只用 379 个训练对照。按批次中心化后，取残差方差最大的 64 个基因。每个基因按绝对相关选 6 个邻居（含自己），再把边对称化。用各批的均值和标准差作为节点特征，经图注意力得到 32 维批次向量。它调节标签投影，再把增量加到扰动编码。64 个基因仅用于建图。',
    '用该批训练对照生成的图表示调节 Stat3 编码。最终仍预测 2,000 个基因，无需从目标测试细胞建图。'),
'Reuse': ('Pruthi','迁移可复用的组件网络',
    '同一靶点在不同细胞状态下可能有不同的效应。固定向量能否换成读取细胞状态的小网络？',
    '为每个靶点分配一个 32→16→32 的 SiLU 网络，输入原对照编码。同一靶点在所有包含它的组合中共用参数。把标签激活的子网络输出相加，作为原扰动编码的增量，各子网络末层从零开始。',
    '单靶只采用 Stat3 子网络的贡献。即使扰动标签相同，对照编码不同也可能得到不同增量。'),
'Sum96': ('Sequential','本项目为 Mul96 设置的等参数对照',
    '比较相加与相乘时，需要固定向量数、维度和初始值。Sum96 给出最简单的相加参照。',
    '为三个靶点各分配一个零初始化的 32 维向量，把出现者的向量求和，加到原扰动编码上。额外 96 个参数。论文提供的是乘法思路，相加对照由本项目设置。',
    '单 Stat3 只贡献自身向量。比较 [Mul96](Mul96.md) 时，两者差别主要出现在组合条件怎样参与训练。'),
'Mul96': ('Sequential','将时序因子乘积移到无序组合',
    '组合的变化能否由成员之间的乘积项表示，而不为每对靶点单独分配参数？',
    '沿用 Sum96 的向量规模和零初值。把每个出现的靶点向量逐维加 1，连乘后减 1，再加到原扰动编码。例如两个向量相乘展开后，除两个自身项外还多一个逐维乘积。这里没有时序信息。',
    '单靶的乘法式化简为自身向量。相同公式下，独立训练出的向量仍可能不同。'),
'Rank2': ('PolySAE','本项目为 Cross2 设置的低维对照',
    '如果训练细胞少，两个维度的靶点表示能否提供足够的共享信息？',
    '三个靶点各有一个二维向量。选出当前成员并求和，再用一个零初始化的 2×32 矩阵投影，加到原扰动表示。这里仅保留一次项，用作 Cross2 的参照。',
    '只投影 Stat3 的二维向量。二维是新增分支的宽度，主干仍为 32 维。'),
'Cross2': ('PolySAE','借用低秩二阶交互',
    '在共享的二维表示之外，显式加入成对作用能否改善组合训练？',
    '保留 Rank2 的一次项。对所有不重复的成员对取二维向量的逐维乘积，求和后经另一张 2×32 投影加入扰动表示。三靶有三对，双靶有一对。原文的多项式解码思路在本项目用于扰动编码。',
    '单 Stat3 没有成员对，只剩一次项。相较 Rank2 多出 64 个参数，比较也包含容量的变化。'),
'SiLU': ('SiLU','激活函数出处，渐入做法为项目对照',
    '原扰动编码器的 ReLU 把负值截为零。保留一部分负响应是否有助于组合学习？',
    '在第二个 ReLU 位置，先计算 SiLU 与原 ReLU 输出的差，再乘一个从零开始学习、经 tanh 变换的系数，加回原输出。SiLU 的形状固定，仅新增一个可学习标量。训练依旧采用表达重建任务。',
    '沿用训练后的标量调节单靶表示，不需要额外的输入标签或强化学习奖励。'),
'AGLU': ('AGLU','移植可学习激活形状',
    '如果不同靶点需要不同强度的非线性变化，允许网络从数据学习激活曲线的形状是否有用？',
    '沿用 SiLU 对照的第二个 ReLU 位置和渐入系数，再学习斜率和对数形状参数。初始斜率为 1、对数形状为 0，此时新激活与 SiLU 相同。三个标量在训练时共同更新。',
    '使用训练出的同一组形状参数处理单靶编码。与 [SiLU](SiLU.md) 比较可观察这两个形状参数的附加影响。'),
'DyT': ('DyT','将动态双曲正切移入 MLP',
    '扰动标签只有三位。归一化之外保留一条响应输入幅度的通路，能否改善预测？',
    '保留扰动编码器第二个 LayerNorm。并行计算可调斜率的 tanh，再逐维缩放和平移。取新旧输出之差，乘从零开始的可学习系数后加回原层。斜率初值为 0.5。本项目未使用 Transformer 主干。',
    '预测继续使用已学习的斜率、缩放、平移和差值系数。'),
'DoRA': ('DoRA','迁移幅度与方向分解',
    '在扰动编码出口，分开调节映射的强度与方向能否提高小样本预测精度？',
    '对 128→32 的输出权重加一个秩 8 的矩阵增量，逐行归一化，再乘各行单独学习的幅度。幅度初值取原行范数，低秩增量从零开始。本项目从头训练，原权重也更新。',
    '预测使用分解后得到的映射，无需外部预训练模型。'),
'VeRA': ('VeRA','迁移共享随机投影',
    '能否让扰动编码器两层共用一组随机方向，只用少量额外参数调整这些方向的贡献？',
    '在两个 128→128 映射中共用一对固定的随机矩阵。每层各学 8 个中间缩放和 128 个输出缩放，输出缩放从零开始。两层共增加 272 个可训练参数，原权重仍更新。',
    '固定矩阵和训练得到的缩放共同参与预测。随机投影本身没有通过训练更新。'),
'Ortho': ('Ortho','借用正交梯度更新',
    '权重在训练中可能只改变大小。去掉梯度中沿当前权重的分量后，学习方向是否更有用？',
    '反向传播之后、Adam 更新之前，对每个二维权重矩阵减去梯度沿该矩阵方向的投影。偏置等一维参数沿用原梯度。该操作改变更新方向，未增加新的损失项。',
    '推断不计算梯度，使用按上述规则训练出的原版结构。'),
'Monge': ('Monge','用两种配对近似传输代价约束',
    '没有真实的前后细胞配对时，模型是否让对照细胞产生了不必要的大幅变化？',
    '在同一捕获批次且同一扰动条件内选两个训练样本，用逐基因平方距离比较原配对与交换两个预测后的代价。只惩罚原配对多出的部分，取平均后乘 0.1 加到 MSE。没有有效配对时该项为 0。这里没有求解完整的最优传输问题。',
    '单靶预测时不进行配对交换。训练约束不需要新的推断层。'),
'C5': ('scDFM','只借用多尺度分布匹配',
    '预测均值接近实测时，整群细胞的分散程度仍可能不同。C5 要求模型同时考虑群体分布。',
    '在同一扰动条件内用四种带宽的高斯核比较预测与实测细胞群。每组至少两个有效细胞，按有效组内细胞数加权。把 0.5 倍的多核 MMD² 加到逐基因 MSE，没有合格组则只用 MSE。训练用表达空间的高斯核，表中 MMD PCA 用主成分空间的能量核。',
    '预测仍通过原解码器生成表达。只迁移分布损失，未加入流匹配生成器。'),
'ConR': ('ConR','将不平衡回归的对比约束用于扰动条件',
    '不同组合的真实效应差别很大时，模型可能仍给出近似的预测。ConR 在训练时专门找出这类混淆。',
    '六个可见非对照条件形成 15 对。用它们的实测效应距离中位数作阈值。同条件样本作正对。两组各至少两个样本、实测距离超过阈值但预测距离没有超过时，作为负对。对归一化的扰动编码计算对比损失，以 0.001 的系数加到逐基因 MSE。',
    '预测只运行主干，训练时用来挑选样本对的统计量不会输入模型。'),
}
for width in (64,128,256):
    for normalized in (False,True):
        variant=('Norm' if normalized else 'Wide')+str(width)
        DESIGN[variant]=(
            'MLET','本项目同宽缩放对照' if normalized else '借鉴多层嵌入训练',
            (f'宽度增至 {width} 维时，增益来自可容纳更多信息，还是初始向量的总幅度也发生了变化？' if normalized else
             f'训练样本少的靶点可能难以学到稳定的表示。把共享映射从 32 维扩到 {width} 维，能否从其他组合中获得更多帮助？'),
            f'为三个靶点各学一个 {width} 维向量。根据扰动标签求和，再用共享的 {width}×32 线性映射投回 32 维，作为扰动编码的增量。'+
            ('取同种子 32 维初始向量的元素绝对值总和，除以当前宽度的对应总和。该比值从训练开始就固定，用于缩放投影结果。缩放规则由本项目设计。' if normalized else
             '投影权重从零开始，额外分支不加固定缩放。原论文中的推荐类别在这里对应扰动靶点，不使用推荐数据。'),
            f'单 Stat3 的 {width} 维向量经共享映射投影后'+('乘训练开始时确定的固定比例，再' if normalized else '')+'加入原扰动编码。原解码器的输入维度保持不变。')


DESIGN.update(ext.STEPS)
OLD = 'https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/code/'
PLAIN='同批次的两个可见单靶分别减去对照，取两份效应的平均值作为参考。对隐藏单靶的预测效应与这个参考之间的平方偏差加罚。'
BB_NOTE='BB 沿用本项目早期 [ByBatch 损失项]('+OLD+'legacy.py)。只在训练时使用，新增可训练参数为 0，不含旧版的批次特征修正层。BB 是项目代号，没有独立发表的论文。'
LINKS={'A1':'A1-1','A1-2':'A1','E3':'A1-2','Mul96':'Sum96','Cross2':'Rank2','AGLU':'SiLU',
       'Wide64':'A1-1','Wide128':'A1-1','Wide256':'A1-1',
       'Norm64':'Wide64','Norm128':'Wide128','Norm256':'Wide256'}
TITLES={'Base':'PerturBench LatentAdditive','BaseBB':'原版＋BB 同批次效应约束','BaseFT':'原版普通微调',
        'A1FT':'A1 普通微调','A1BB':'A1＋BB 同批次效应约束','A12FT':'A1-2 普通微调','A12BB':'A1-2＋BB 同批次效应约束'}

def cite(code,short=False):
    title,author,venue,url,_=PAPERS[code]
    return f'[{title}]({url})' + ('' if short else f' · {author} · {venue}')

def ref_rows(p,bb=False):
    key,kind,*_=DESIGN[p]
    t=['| 依据 | 论文或实现 | 作者 | 期刊或会议及年份 |','|---|---|---|---|']
    for src in dict.fromkeys(['PerturBench',key]):
        title,author,venue,url,_=PAPERS[src]
        purpose='预测主干' if src=='PerturBench' else kind
        t.append(f'| {purpose} | [{title}]({url}) | {author} | {venue} |')
    if bb:
        t.append(f'| 约束来源 | [ByBatch 损失实现]({OLD}legacy.py) | 本项目 | 项目训练设计，无独立发表记录 |')
    return t

def compare_table(a,reference,small,full,diff,rises,seeds):
    rows=['| 评分范围 | Δ Cosine logFC ↑ | Δ MMD PCA ↓ | Δ RMSE ↓ | 余弦上升方向 | 余弦上升种子 |',
          '|---|---:|---:|---:|---:|---:|']
    for g,scope in [(small,'小样本 9 方向'),(full,'全部 12 方向')]:
        dc,dm,dr=diff(a,g,reference)
        rows.append(f'| {scope} | {dc:+.6f} | {dm:+.6f} | {dr:+.6f} | {rises(a,g,reference)}/{len(g)} | {sum(x>0 for x in seeds(a,g,reference))}/6 |')
    return rows

def intro(a,names,site,extra,parent,pairs,anchors,fcsv,url,r,logs,full,small,diff,rises,seeds):
    p=parent.get(a,a)
    bb=a.endswith('BB')
    ft=a in parent
    key,relation,question,detail,infer=DESIGN[p]
    atom='zero__panel1__GSE90063_Stat3'
    rec=r[a,atom,42]
    selected=int(rec['selected'])
    history=logs[a,atom,42]
    best=history[selected if ft else selected-1]
    assert int(best['chosen'])==1
    name=TITLES.get(a,names[a])
    heading=name if a=='Base' else a+' · '+name
    if ft:
        question=('只给原版增加一项同批次约束，能否提高没有单靶答案时的恢复精度？' if p=='Base' else
                  f'固定 {p} 的编码器改法，同批次约束还能再提高多少？') if bb else (
                  f'从已训练的 {p} 继续训练 40 步，单靠额外训练能改善多少？这组保留相同的训练预算，供加 BB 的实验比较。')
    lead=question
    if bb:lead+=PLAIN
    t=[f'# {heading}','',lead,'',
       f'[首页](../README.md#ranking) · [全部方向](../all.md) · [改动依据](../sources.md#{anchors[a]}) · [逐次分数]({fcsv}) · [曲线日志]({url})','',
       '## 原论文与本项目的改动','',*ref_rows(p,bb),'',
       ('**原论文做什么**　' if key=='PerturBench' else '**借鉴的论文做什么**　')+PAPERS[key][-1],'']
    if ft:
        t+=[f'**起点**　使用 [{p}]({p}.md) 在该方向和种子下选出的权重。'+detail,'']
        if bb:
            t+=['**本次加了什么**　'+BB_NOTE+' [BB 原理、公式和独立结果](BB.md)','']
        else:
            t+=['**本次改了什么**　改用可见扰动条件的平均表达误差继续训练，按各条件训练细胞数加权。没有加入同批次效应惩罚。微调是本项目的对照流程，没有单独的论文题名。','']
    else:
        t+=[('**原版怎样预测**　' if p=='Base' else '**本项目怎样改**　')+detail,'']
    t+=[f'**接入位置**　{site}。原版 627,984 个主干参数全部参与训练，相对原版新增 {extra:,} 个可训练参数。'+('微调继续更新已有参数，本阶段不增加参数。' if ft else ''),'',
        '## GSE90063 怎么恢复单靶','',
        '以第 1 组隐藏 **Stat3** 为例。三个标签按 Nfkb1、Stat1、Stat3 排列。对照细胞提供 2,000 个基因表达值和 7 位批次标记，另一路提供三位扰动标签。训练和验证都看不到单 Stat3。可见条件包括对照、单 Nfkb1、单 Stat1、三个双靶组合和三靶组合。','']
    if a in ext.CANDIDATES:
        t[4]+=' · [③④⑤ 结果和对照](../stage345/README.md)'
        if a in ext.NEW:
            t[4]+=' · [模块实现](../stage345/module345.py) · [接入代码](../stage345/adaptation.py)'
            t[2]+=' 本轮只测试此项改动，不加 A1 或 BB。'
        else:
            t[2]+=' 本项补录历史成绩，未重新训练。'
    if p in ('A1','A1-2'):
        t[4]+=' · [编码实现](../byloss/encoders.md)'
    if ft:
        t[4]+=' · [微调代码](../byloss/update.py)'
        if bb:t[4]+=' · [BB 具体怎么改](BB.md#bb-how)'
        training='每个捕获批次用该批全部训练对照生成各条件的预测，按条件求均值。普通损失比较可见扰动的预测均值和实测均值，按训练细胞数加权。'
        if bb:
            training+=f"隐藏 Stat3 时，BB 另用同批 Nfkb1 和 Stat1 各自相对对照的训练效应均值作参照。此折约束权重为 {float(rec['eta']):.6f}，真实单 Stat3 不参与构造参照。"
        action='按批次算均值，使用梯度更新 40 步。第 0 步保留起点。选择可见条件验证 MSE 最小的一步，若并列取最早一步。'
        fact=f"共评估 0 至 40 步，入选第 **{selected} 步**"+('，即保留起始权重' if selected==0 else '')
    else:
        training='观测数据没有同一细胞干预前后的真实配对。训练时从同一捕获批次抽取训练对照，用对应扰动标签和实测表达监督预测。验证时固定对照配对，让不同轮次可以比较。'
        action='按可见条件的验证表达 MSE 选取误差最低的轮次。'+('训练中的附加损失不作为选轮分数。' if a in ('C5','ConR','Monge') else '')
        fact=f"实际训练 {rec['epochs']} 轮，入选第 **{selected} 轮**"
    t+=['**训练**　'+training,'',
        '**预测**　给同批训练对照配上单靶标签 \x60[0, 0, 1]\x60。'+('两路特征相加后，原解码器先生成表达。'+infer if a.startswith('Out') else infer+('BB 不进入预测计算。' if bb else '')+'两路特征相加后由原解码器预测表达。')+'逐批对预测和对照的基因均值各加 0.1，取两者比值的以 2 为底的对数，得到预测 logFC。用 355 个隐藏的单 Stat3 测试细胞计算实测值，只用于最终[评分](../byloss/protocol.md)。','',
        '**为什么选这个检查点**　'+action+f"第 1 组 Stat3、种子 42 的记录中，{fact}，验证 MSE 为 **{float(best['val']):.6f}**。这一次的测试 Cosine logFC 为 **{float(rec['cos']):.6f}**。测试分数不用于选择检查点。",'',
        '## 两个统计范围的结果','',
        '以下均为 GSE90063 零测。第 2–4 组三靶训练细胞分别有 35、30、29 个，合计 9 个方向。全部 12 个方向另含第 1 组。每一方向先在 7 个批次评分，再等权汇总 6 个种子。余弦差相对同范围的未微调原版。','']
    return t

def comparison(a,parent,pairs,small,full,diff,rises,seeds):
    if a=='Base':
        return ['','**原版对照**　[仅继续训练 40 步](BaseFT.md)与[继续训练时加入 BB](BaseBB.md)共用相同起点。单独衡量约束的作用，见 [BB 配对结果](BB.md)。']
    if a in parent:
        p=parent[a]
        x,y=pairs[p]
        ref=x if a==y else p
        note=('同一份起始权重、相同的 40 步预算和选步规则，唯一新增的训练项是 BB。' if a==y else
              '差值包含从细胞级训练改为均值微调和额外更新的共同作用。')
    else:
        ref=LINKS.get(a,'Base')
        note='在相同方向和种子下比较各自训练的模型。参数量不同的设计也可能受到容量影响。'
    out=['',f'### 与 [{ref}]({ref}.md) 的配对比较','',f'下表为 {a} 减 {ref}，以未取整分数计算。'+note,'',
         *compare_table(a,ref,small,full,diff,rises,seeds)]
    if a in parent:
        out+=['',f'[同一起点的完整比较](../byloss/methods/{parent[a]}.md) · [BB 约束的单独说明](BB.md)']
    return out

def bb_document(r,small,full,avg,diff,rises,seeds,trace):
    u='zero__panel1__GSE90063_Stat3'
    sel=r['BaseBB',u,42]
    paired={a:sorted((x for x in trace if x['unit']==u and x['arm']==a and int(x['seed'])==42),
                      key=lambda row:int(row['step'])) for a in ('BaseFT','BaseBB')}
    for a,records in paired.items():
        assert [int(x['step']) for x in records]==list(range(41))
        assert min(range(41),key=lambda j:float(records[j]['val']))==int(r[a,u,42]['selected'])
        assert all(abs(float(x['train'])+float(x['penalty'])-float(x['objective']))<1e-8 for x in records)
        assert all((float(x['penalty'])==0)==(a=='BaseFT') for x in records)
    assert all(paired['BaseFT'][0][k]==paired['BaseBB'][0][k] for k in ('train','val'))
    assert (int(r['BaseFT',u,42]['selected']),int(sel['selected']))==(0,6)
    assert float(paired['BaseBB'][40]['objective'])<float(paired['BaseBB'][6]['objective'])
    assert float(paired['BaseBB'][40]['val'])>float(paired['BaseBB'][6]['val'])
    for unit in full:
        weights={float(v['eta']) for (a,d,_),v in r.items() if a.endswith('BB') and d==unit}
        assert len(weights)==1 and 0<=next(iter(weights))<=1
    doc=['# BB · 同批次效应约束','',
         '[首页](../README.md#ranking) · [三、BB 具体怎么修改 LatentAdditive？](#bb-how) · [方法与文献](../sources.md#training) · [普通微调](BaseFT.md) · [原版只加 BB](BaseBB.md) · [分方向对照](../byloss/methods/Base.md)','',
         '**BB 约束隐藏单靶的预测效应，让它更接近同批可见单靶的平均效应。** 以恢复 Stat3 为例，训练看不到单 Stat3 的实测答案，但可以看到同批 Nfkb1、Stat1 和对照。先对每个基因分别求两个可见单靶相对对照的变化，再把两种变化取平均。预测的 Stat3 效应离这个参考值越远，附加损失越大。','',
         '**位置与来源**　⑥ 训练损失。'+BB_NOTE+' 网络主干来自 '+cite('PerturBench')+'。','',
         '## 一、BB 和微调各指什么','',
         '微调是从已有权重继续训练。BB 是这段训练中可以选择加入的一项约束。原有 [ByBatch 组合](../byloss/history.md) 还包含一个 1,024 参数的特征修正层，本次只检验其中的约束。这里的两次训练从相同的原版权重出发，均更新原有的 627,984 个参数，训练 40 步，在第 0 至 40 步中选步。两边都不接入 A1 或 A1-2。预测时由原解码器生成表达。','',
         '| 范围 | 配置 | Cosine logFC ↑ | MMD PCA ↓ | RMSE ↓ |','|---|---|---:|---:|---:|']
    for scope,g in [('小样本 9 方向',small),('全部 12 方向',full)]:
        for a,name in [('Base','未微调原版'),('BaseFT','普通微调'),('BaseBB','原版只加 BB')]:
            doc.append(f'| {scope} | [{name}]({a}.md) | '+' | '.join(f'{v:.6f}'for v in avg(a,g))+' |')
    doc+=['','## 二、只加 BB，三项分数改变多少','',
          '比较 BaseBB 减 BaseFT，扣除继续训练的影响。两者按非目标验证 MSE 独立选择最早达到最小值的步骤。','',
          *compare_table('BaseBB','BaseFT',small,full,diff,rises,seeds),'',
          '两个范围有重叠。第 2 组 [Nfkb1](../byloss/plots/p2-Nfkb1.md) 的余弦在六个种子上都下降。若目标单靶有独特的反应，过度靠近共同趋势可能会损失这部分信息。该解释尚未得到独立验证。','',
          '<a id="bb-how"></a>','',
          '## 三、BB 具体怎么修改 LatentAdditive？','',
          '**BB 改第⑥步的微调损失，保留①到⑤的网络结构。** 普通微调和 BB 微调都在同一次前向计算中生成各条件的预测。普通微调只用可见条件计算训练误差。BB 还利用其中的隐藏单靶预测，惩罚它与同批参考效应之间的偏差。训练时只需指定目标标签，无需读取该单靶的实测表达。','',
          '### 以第 1 组恢复 Stat3 为例','',
          '标签顺序为 Nfkb1、Stat1、Stat3。这里用同一份已训练的原版作为起点，比较 [BaseFT](BaseFT.md) 和 [BaseBB](BaseBB.md)。','',
          '| 环节 | LatentAdditive 怎样计算 | BB 在这里做什么 |','|---|---|---|',
          '| ① 输入 | 第一路输入训练对照的 2,000 维表达和 7 位捕获批次标记。第二路输入扰动标签，单 Stat3 为 \x60[0, 0, 1]\x60。 | 沿用原输入，不加入单 Stat3 实测细胞。 |',
          '| ② 编码与③相加 | 表达 MLP 与扰动 MLP 各输出 32 维特征，逐维相加。 | 保留两个编码器和原加法。 |',
          '| ④ 解码与⑤输出 | 将相加的特征与批次标记一起送入原解码器，输出每个细胞的 2,000 维表达。 | 保留原输出，参考值不直接混入预测。 |',
          '| ⑥ 微调 | 普通微调按可见条件的训练细胞数加权，计算各批次、各条件预测均值与实测均值的均方误差。 | 额外计算单 Stat3 预测效应和同批参考效应之间的均方误差，乘以权重 η 后加到普通损失。 |','',
          '**参考从哪里来？** 每个捕获批次单独计算。先用单 Nfkb1 的训练均值减同批训练对照均值，再用单 Stat1 做同样的减法。对两个差值逐基因取平均，得到该批的参考。7 个批次各有一条 2,000 维参考向量。双靶和三靶条件仍参与普通拟合。','',
          '**它怎样改变模型？** 对同批训练对照指定单 Stat3 标签，模型预测取均值后减去同批训练对照均值，得到预测效应。预测效应高于参考时，BB 这一项会推动它降低，低于参考时则推动它升高。普通损失也参与更新，所以参考值不会直接决定最后的预测。','',
          '**更新哪些参数？** 两组都用 Adam 更新原有的 627,984 个参数，学习率 0.00003，梯度范数上限为 1，关闭 dropout。BB 新增 0 个可训练参数。总损失的梯度从原解码器经加法回传到两个编码器。训练后的影响保留在这些权重中，推断时只执行①到⑤。','',
          '### 对应到代码','',
          '| 代码位置 | 实际作用 |','|---|---|',
          f'| [批次均值与拟合误差]({OLD}engine.py#L43-L73) | 同一轮前向计算覆盖全部标签。普通拟合只取 6 种可见扰动条件，按各批细胞数加权。对照用于生成预测和计算效应。 |',
          f'| [训练统计量]({OLD}features.py#L37-L73) | \x60HB\x60 保存各批的参考效应，\x60eta\x60 控制附加项的强度。 |',
          f'| [ByBatch 约束]({OLD}legacy.py#L35-L44) | 保留批次维度，比较隐藏单靶的预测效应与该批参考，再对 7 × 2,000 个平方差取平均并乘以 η。 |',
          '| [微调与选步](../byloss/update.py#L12-L31) | \x60tr\x60 是普通损失，\x60p\x60 是加权后的惩罚。普通微调令 \x60p=0\x60。两组都对 \x60obj=tr+p\x60 反向传播，按可见条件的验证 MSE 选步。 |','',
          '### 从真实日志看这项约束','',
          '以下摘自第 1 组 Stat3、种子 42 的[逐步训练日志](../byloss/data/curves.csv)。第 0 步还没有更新参数。粗体标出各组从第 0 至 40 步中选中的检查点。各数值分别保留九位小数。','',
          '| 配置 | 步数 | 普通损失 tr | BB 惩罚 p | 总损失 tr + p | 验证 MSE |','|---|---:|---:|---:|---:|---:|']
    for j in (0,6,40):
        for a in ('BaseFT','BaseBB'):
            row=paired[a][j]
            chosen=int(row['chosen'])==1
            assert chosen==(j==int(r[a,u,42]['selected']))
            step=f'**{j}（选中）**' if chosen else str(j)
            doc.append(f'| {a} | {step} | '+' | '.join(f'{float(row[k]):.9f}' for k in ('train','penalty','objective','val'))+' |')
    doc+=['','第 0 步两边的普通损失和验证误差完全相同，只有 BaseBB 多出惩罚。第 40 步的 BB 惩罚和总损失比第 6 步低，但验证误差已经回升，因此 BaseBB 取第 6 步，BaseFT 取第 0 步。两组都完成了 40 步更新。不同的训练目标不能靠总损失高低直接排名。','',
          f"选步完成后，才用 355 个隐藏的单 Stat3 测试细胞评分。这一次的 Cosine logFC 从 **{float(r['BaseFT',u,42]['cos']):.6f}** 变为 **{float(sel['cos']):.6f}**。这是一个方向、一个种子的结果，不计入上方小样本 9 方向均值。[该方向的训练和验证曲线](../byloss/plots/p1-Stat3.md)",'',
          '### 计算公式','',
          '令 A 为隐藏单靶，B、C 为两个可见单靶。b 表示捕获批次，g 表示基因，0 表示同批训练对照。μ 是实测训练表达均值。在每个批次内构造 2,000 个基因的参考效应。','',
          '\x60\x60\x60math',
          r'h_{b,g}=\frac{(\mu_{B,b,g}-\mu_{0,b,g})+(\mu_{C,b,g}-\mu_{0,b,g})}{2}',
          '\x60\x60\x60','',
          '将该批训练对照配上单 A 标签，预测表达取均值再减同批对照均值，得到模型的预测效应。普通微调损失为可见扰动条件的表达均值 MSE，按训练细胞数加权。加上 BB 后，总目标为','',
          '\x60\x60\x60math',
          r'L_{\mathrm{total}}=L_{\mathrm{FT}}+\frac{\eta}{7\times 2000}\sum_{b=1}^{7}\sum_{g=1}^{2000}(\widehat{\Delta}_{A,b,g}-h_{b,g})^2',
          '\x60\x60\x60','',
          '### η 决定约束有多强','',
          '每个还原方向只用可见训练数据算一个 η，七个批次和六个训练种子共用。各批的参考效应 h 仍然分别计算。','',
          '1. 估计每个可见条件均值的噪声。对每个基因，用各批细胞表达的样本方差除以该批细胞数，七批相加再除以 7²，记为该条件的均值方差。',
          '2. 估计两个可见单靶的差异 S。对每个基因，先将 B、C 的效应分别跨批等权平均，计算这两个值的样本方差，再减去 B、C 均值方差的平均。最后将 2,000 个基因的结果相加。',
          '3. 估计组合带来的噪声 V。对每个基因，取 BC 的均值方差，加上 AB 和 AC 各自均值方差的四分之一，再对基因求和。','',
          '\x60\x60\x60math',
          r'\eta=\frac{V}{V+1.5\,\max(S,0)}',
          '\x60\x60\x60','',
          '分母为零时取 0。组合的均值越不稳定，模型越依赖共同参考。可见单靶之间的差异越大，约束越弱。系数 1.5 沿用项目实现。η 是损失项的系数，不能解读为预测中参考值所占的百分比。','',
          f"第 1 组隐藏 Stat3 时，η 为 **{float(sel['eta']):.6f}**。种子 42 选中第 **{sel['selected']} 步**。参考值和惩罚都在表达差尺度上计算，最终评价使用 Cosine logFC、MMD PCA 和 RMSE。",'',
          f'[权重计算]({OLD}features.py#L37-L73) · [损失实现]({OLD}legacy.py#L35-L44) · [40 步微调代码](../byloss/update.py) · [每折权重和分数](../byloss/data/runs.csv) · [逐步日志](../byloss/data/curves.csv)','',
          '## 训练和验证曲线','',
          '同一组的上排为训练 MSE，下排为验证 MSE。每格叠加 6 个种子，点表示按验证误差选中的步骤。总优化目标另含 BB 惩罚，可查日志的 objective 列。','',
          '![原版主干只加 BB 的 12 个方向及六个种子的训练与验证曲线](../curves/BaseBB.png)','',
          '[对照曲线](../curves/BaseFT.png) · [普通微调和加约束的逐靶比较](../byloss/plots/README.md) · [完整微调 PDF](../byloss/curves.pdf)','',
          '这些结果只检验微调时加入 BB 的效果，不能推断从训练第一轮使用 BB 的结果。']
    return doc

def source_index(names,anchors,parent,pairs,pos,r):
    extra={a:int(next(v['extra'] for (arm,_,_),v in r.items() if arm==a)) for a in DESIGN}
    sections=[
        ('backbone','主干'),('inputs','输入与解码'),('sharing','靶点共享'),('width','宽度与尺度'),
        ('pairs','成对比较'),('weights','权重与归一化'),*ext.LOC.values(),('training','训练损失与梯度'),('tuning','微调对照')]
    assert len(DESIGN)==44 and set(DESIGN)|set(parent)==set(names)
    t=['# LatentAdditive · 50 个配置的改动与出处','',
       '[首页评分](README.md#ranking) · [全部 12 方向](all.md) · [BB 独立说明](methods/BB.md) · [划分与指标](byloss/protocol.md) · [文献表](#papers)','',
       '点配置名称可直接查看原论文、实际接法、Stat3 预测示例、检查点、测试分数与损失曲线。表中的代号用于本项目，同一论文可启发多个对照。期刊和会议只对应来源论文。三项成绩均为本项目在 GSE90063 上的零测结果，不能当作论文原任务的复现成绩。','',
       ' · '.join(f'[{label}](#{anchor})' for anchor,label in sections),'',
       '① 输入 → ② 两路 MLP 分别编码 → ③ 逐维相加 → ④ 原 MLP 解码 → ⑤ 表达预测。⑥ 是损失或更新规则。','',
       '各配置都更新原有的 627,984 个主干参数。下表只统计增加的可训练参数，取自[已有记录](byloss/earlier/runs.csv)和[新增与补录记录](stage345/runs.csv)的 extra 列。参数量不同也可能影响表现。训练增广、损失和梯度处理只在训练时使用。','']
    for anchor,heading in sections:
        t+=[f'<a id="{anchor}"></a>','',f'## {heading}','']
        if anchor=='tuning':
            t+=['普通微调（FT）是继续训练的对照。BB 是同一阶段可加入的第⑥步损失。每行用相同起点分别训练 40 步，按非目标验证误差选步。第一行单独检验 BB，后两行检验它与编码改动的配合。','',
                '| 已训练的起点 | 普通微调 | 加 BB | 同起点比较 |','|---|---|---|---|']
            for p,(x,y) in pairs.items():
                t.append(f'| [{p}](methods/{p}.md) | [{x}](methods/{x}.md) | [{y}](methods/{y}.md) | [逐方向结果](byloss/methods/{p}.md) |')
            t+=['','这六项沿用各自起点的主干和编码设计。微调本身没有新增可训练层。BB 的代码来源、公式、独立增量和训练曲线见 [BB 说明](methods/BB.md)。','']
            continue
        if anchor in ('fusion','decoder','output'):
            t+=['[查看新增实验的配对比较](stage345/README.md) · [查阅 10 个新增模块的实现](stage345/module345.py)。F1、F2、F3、D1、D2 为历史补录。','']
        if anchor=='sharing':
            t+=['[查看 A1 和 A1-2 编码运算](byloss/encoders.md)。两者在只输入单靶时，搭档项自然为零，共享靶点向量仍参与预测。','']
        t+=['| 配置与详情 | 改动位置与做法 | 新增参数 | 论文出处及年份 |','|---|---|---:|---|']
        if anchor=='training':
            t+=['| [**BB · 同批次效应约束**](methods/BB.md) | ⑥ 训练损失。'+PLAIN+' | 0 | 本项目 [ByBatch 损失]('+OLD+'legacy.py)，无独立论文。[只加 BB 的结果](methods/BaseBB.md) |']
        for a,(key,relation,_,detail,_) in DESIGN.items():
            if anchors[a]!=anchor:continue
            title,author,venue,link,_=PAPERS[key]
            ident='PerturBench LatentAdditive' if a=='Base'else a+' · '+names[a]
            t.append(f'| [{ident}](methods/{a}.md) | **{pos[a]}**。{detail} | {extra[a]:,} | {relation}。[{author}]({link}) · {venue} |')
        t+=['']
    t+=['<a id="papers"></a>','','## 来源论文与原任务','',
       '下表按借鉴的机制列出论文。自设对照只列与其有关的思想来源，具体实现以各配置页为准。','',
       '| 论文 | 作者 | 期刊或会议及年份 | 原任务与方法 |','|---|---|---|---|']
    for key,(title,author,venue,link,original) in PAPERS.items():
        t.append(f'| [{title}]({link}) | {author} | {venue} | {original} |')
    return t


SCORE_COLUMNS=(
    ('改动位置','position'),
    ('Cosine logFC ↑','cosine-logfc'),
    ('MMD PCA ↓','mmd-pca'),
    ('RMSE ↓','rmse'),
    ('较原版 Δ','delta'),
    ('上涨方向','directions-up'),
    ('取舍与依据','interpretation'),
)

def column_guide(small,full,avg,diff,rises):
    """Compute examples from the same unrounded paired values as the ranking."""
    from string import Template
    case='OutDetect'
    c,m,e=avg('Base',small)
    cc,mm,ee=avg(case,small)
    dc,dm,de=diff(case,small)
    directions={u:diff(case,[u]) for u in small}
    joint=sum(x>0 and y<0 and z<0 for x,y,z in directions.values())
    def stat1(i):
        return directions[f'zero__panel{i}__GSE90063_Stat1'][0]
    assert dc>0 and dm<0 and de<0 and stat1(3)<0 and stat1(4)<0
    text=Template(r"""# GSE90063 零测评分表怎么读

[小样本 9 方向](README.md#ranking) · [全部 12 方向](all.md#ranking) · [未取整分数](ranking.csv) · [划分与评分协议](byloss/protocol.md)

$menu

**一行代表一种配置。** 每组三个靶点轮流作为隐藏目标，目标单靶细胞不参与训练和验证。先在每个捕获批次内计算三项分数，再对 7 个批次、各还原方向和 6 个随机种子等权平均。细胞数更多的批次不额外加权。

| 评分范围 | 纳入哪些三靶组 | 每个配置有多少条方向与种子记录 |
|---|---|---:|
| 小样本 9 方向 | 第 2、3、4 组，三靶条件分别有 35、30、29 个训练细胞 | 9 × 6 = 54 |
| 全部 12 方向 | 上述三组加上第 1 组，该组三靶条件有 157 个训练细胞 | 12 × 6 = 72 |

下文用[原版 LatentAdditive](methods/Base.md)和 [OutDetect](methods/OutDetect.md) 的小样本结果贯穿说明。↑ 表示越高越好，↓ 表示越低越好。两张表各自按未取整的 Cosine logFC 降序排列，粗体表示该列最优。

<a id="position"></a>

## 改动位置

**这一列标出方法改了 LatentAdditive 的哪一步。** ①到⑤描述从输入到预测的过程，⑥只用于训练。点方法名可查参数量、代码和实际接法。

| 标记 | 原流程 | 改动举例 |
|---|---|---|
| ① 输入 | 准备对照细胞表达、批次标记和扰动标签 | [输入与训练增广](sources.md#inputs) |
| ② 特征提取 | 两个 MLP 分别编码表达和扰动 | [A1](methods/A1.md) 改扰动编码 |
| ③ 特征融合 | 将两路特征逐维相加 | [DiffAtt](methods/DiffAtt.md) 在原有和上加入差分注意力 |
| ④ 解码器 | 由原 MLP 把融合特征解码为表达值 | [RatDec](methods/RatDec.md) 改隐藏层的非线性变换 |
| ⑤ 输出变换 | 处理原解码器给出的逐基因表达值 | [OutDetect](methods/OutDetect.md) 按表达强度调节输出 |
| ⑥ 训练目标或更新规则 | 计算损失并更新原参数 | [BB](methods/BB.md#bb-how) 在微调损失中加同批次约束 |

“②＋⑥”表示同时使用编码改动与训练约束。“普通微调”表示从已有检查点继续更新参数。它是衡量额外训练本身有多少作用的对照。

$back

<a id="cosine-logfc"></a>

## Cosine logFC ↑

**模型预测的基因变化方向和实测有多一致？** 对每个基因，先计算同批预测细胞、实测单靶测试细胞和训练对照细胞的平均表达，分别记为 P、T、C。再用同批对照计算预测和实测的对数倍数变化（logFC）。每个向量有 2,000 个分量。

```math
p_g=\log_2\frac{P_g+0.1}{C_g+0.1},\qquad t_g=\log_2\frac{T_g+0.1}{C_g+0.1}
```

```math
\mathrm{Cosine\ logFC}=\frac{\sum_{g=1}^{2000}p_g t_g}{\sqrt{\sum_{g=1}^{2000}p_g^2}\sqrt{\sum_{g=1}^{2000}t_g^2}}
```

0.1 是本项目沿用的伪计数。两个向量非零时，余弦取值为 −1 到 1。越接近 1，整体方向越一致。如果每个预测 logFC 都恰好是实测值的两倍，余弦仍为 1，因此还要看表达量误差。

**实测例子**　原版 $base_cos，OutDetect $out_cos，余弦提高 $out_gain。这个分数是向量相似度，不能读成预测正确的基因百分比。

$back

<a id="mmd-pca"></a>

## MMD PCA ↓

**预测和实测的两群细胞，整体分布有多接近？** PCA 是主成分分析，MMD 是最大均值差异。即使两群细胞的平均表达相同，细胞之间的差异和分布形状也可能不同。

本项目在模型和预测封存后，用该方向的实测单靶测试细胞与训练对照拟合共同的 PCA 空间。各方法使用相同的投影，主表取 100 个主成分。实测测试细胞只在评分时参与。再将每个批次的预测细胞和实测单靶细胞分别投影到该空间，按 PerturBench 的能量核实现计算分数。

```math
\mathrm{MMD\ PCA}=D(X,Y)-\frac{D(X,X)+D(Y,Y)}{2}
```

X、Y 分别代表投影后的预测和实测细胞群。D 表示两组细胞之间所有细胞对的平均欧氏距离。计算同组距离时也包含细胞与自身的配对。前一项衡量两群之间的距离，后一项扣除各自内部的离散程度。分数越接近 0，两个分布越接近。这个数可以大于 1。

**实测例子**　原版 $base_mmd，OutDetect $out_mmd，分布差异减小 $mmd_drop。这里只比较同一评分范围、同一投影设置下的数值。

$back

<a id="rmse"></a>

## RMSE ↓

**每个基因的平均表达量预测得有多准？** RMSE 是均方根误差。每个批次内，P 和 T 分别表示预测细胞及实测单靶测试细胞的逐基因平均表达。两者沿用项目归一化后取 log1p 的表达尺度。

```math
\mathrm{RMSE}=\sqrt{\frac{1}{2000}\sum_{g=1}^{2000}(P_g-T_g)^2}
```

越接近 0，预测均值越接近实测均值。平方会让较大的误差占更多权重。这里先对各组细胞取均值，再对 2,000 个基因计算误差，无需逐个配对预测细胞与实测细胞。

**实测例子**　原版 $base_rmse，OutDetect $out_rmse，误差降低 $rmse_drop。RMSE 直接比较两份平均表达，无需先计算 logFC。

$back

<a id="delta"></a>

## 较原版 Δ

**这一列只看 Cosine logFC 的分数变化，保留正负号，不换算成百分比。** 同一个还原方向、同一个随机种子下，用当前配置分数减去原版分数，再对所有配对差值等权平均。正值代表提升，负值代表下降。原版自身标为“参照”。

```math
\Delta=\frac{1}{6N}\sum_{d=1}^{N}\sum_{s=1}^{6}(c_{d,s}^{\mathrm{method}}-c_{d,s}^{\mathrm{Base}})
```

N 为 9 或 12，d 是还原方向，s 是种子序号，c 是该次实验的 7 个批次平均余弦。小样本表使用原版 $base_cos，全部方向表使用原版 $all_cos。两张表的基准不能互换。

**实测例子**　OutDetect 在小样本表的 Δ 为 $out_delta。差值直接用未取整的记录计算，手动相减表中的六位小数偶尔会相差末位。[完整差值](ranking.csv) 还单列了 MMD 和 RMSE 的变化。

$back

<a id="directions-up"></a>

## 上涨方向

**在多少个还原任务上，当前配置的平均余弦高于原版？** 一种三靶组合中选一个靶点作为恢复目标，算一个方向。第 2 组恢复 Stat1 和第 3 组恢复 Stat1 的组合背景不同，分别计数。

先在同一方向对 6 个种子的余弦配对差求平均。结果严格大于 0 就计为上涨，持平和下降都不计。分母为本表的 9 或 12 个方向，原版自身用“—”表示。

**实测例子**　OutDetect 为 **$out_up/9**，表示 9 个方向中有 $out_up 个方向的平均余弦高于原版。第 3 组和第 4 组恢复 Stat1 时分别变化 $p3 和 $p4。[查看逐靶结果](methods/OutDetect.md)。这个计数和 6 个种子中有几次上涨是两个不同的问题。

$back

<a id="interpretation"></a>

## 取舍与依据

**这一列说明哪些指标改善，或者该行在实验中承担哪种对照作用。** 表格保留所有配置，依据来自同一范围的配对比较。这里没有设置统计显著性门槛。

| 表中写法 | 怎样判断 |
|---|---|
| 三项均改善 | 相对未微调原版，平均余弦严格上升，平均 MMD PCA 和 RMSE 均严格下降。 |
| 方向一致 | 在单个方向内先对 6 个种子取均值，再统计同时满足三项改善的方向数。 |
| 只列出部分指标改善 | 只列均值变好的指标。没有列出的指标可能持平或变差。 |
| 三项均未改善 | 三项都没有朝更好的方向变化。 |
| 参照、对照 | 参照为未微调原版。普通微调对照从指定起点继续训练 40 步，可选第 0 步。 |
| 约束 · 较普通微调 | 比较相同起点的 BB 微调与普通微调，显示两者的余弦差，以区分额外训练与约束的贡献。 |

**为什么同一行可以同时写 $out_up/9 和 $joint/9？** OutDetect 的余弦在 $out_up 个方向上涨，其中 $joint 个方向还同时降低了两项误差。前者只看余弦，后者同时看三项。

**为什么 BB 行有两个不同的增量？** 小样本表中，[原版＋BB](methods/BaseBB.md) 的“较原版 Δ”为 $bb_base，比较的是[未微调原版](methods/Base.md)。“取舍与依据”中的 $bb_ft 比较的是[同起点普通微调](methods/BaseFT.md)。要判断 BB 约束额外带来了多少提升，应看后一个数。

$back · [对照与消融](README.md#paired) · [计算与复核代码](rankings.py)
""")
    return text.substitute(
        menu=' · '.join(f'[{label}](#{anchor})' for label,anchor in SCORE_COLUMNS),
        back='[返回小样本表](README.md#ranking) · [返回全部方向表](all.md#ranking)',
        base_cos=f'{c:.6f}',out_cos=f'{cc:.6f}',out_gain=f'{dc:.6f}',
        base_mmd=f'{m:.6f}',out_mmd=f'{mm:.6f}',mmd_drop=f'{-dm:.6f}',
        base_rmse=f'{e:.6f}',out_rmse=f'{ee:.6f}',rmse_drop=f'{-de:.6f}',
        all_cos=f"{avg('Base',full)[0]:.6f}",out_delta=f'{dc:+.6f}',
        out_up=rises(case,small),joint=joint,p3=f'{stat1(3):+.6f}',p4=f'{stat1(4):+.6f}',
        bb_base=f"{diff('BaseBB',small)[0]:+.6f}",bb_ft=f"{diff('BaseBB',small,'BaseFT')[0]:+.6f}"
    ).splitlines()
