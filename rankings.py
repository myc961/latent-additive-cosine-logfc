"""Build both rankings and per-configuration pages from the paired records."""
import csv
import gzip
import re
import method_guide as guide
import stage345_index as ext
from pathlib import Path
from collections import defaultdict
from statistics import fmean, stdev

ROOT=Path(__file__).resolve().parent
B=ROOT/'byloss'
S=(42,314,2718,51735,44345,37769)
MET=('cos','mmd','rmse')
def read(p):
    fn=gzip.open if p.suffix=='.gz' else open
    with fn(p,'rt',encoding='utf-8-sig',newline='')as f:
        return list(csv.DictReader(f))

def generate(render=False):
    def page(path,lines):
        data=('\n'.join(lines).strip()+'\n').encode('utf8')
        dest=ROOT/path
        if render:
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(data)
        else:
            assert dest.read_bytes()==data,path
    folds=read(B/'data/folds.csv')
    N={t['unit']:int(t['n7']) for t in read(B/'data/counts.csv')}
    full=[f['unit']for f in folds]
    small=[u for u in full if N[u]<50]
    assert len(full)==12 and len(small)==9
    prior=read(B/'earlier/runs.csv')
    tuned=read(B/'data/runs.csv')
    r={(v['arm'],v['unit'],int(v['seed'])):v for v in prior+tuned}
    assert len(r)==2520==len(prior)+len(tuned)
    names={};pos={}
    for row in (B/'earlier/README.md').read_text(encoding='utf8').splitlines():
        cols=[x.strip().replace('**','') for x in row.strip('|').split('|')]
        if len(cols)==12 and cols[0].isdigit():
            _,a,names_a,site=cols[:4]
            a=re.sub(r'^\[([^\]]+)\]\(.*\)$',r'\1',a)
            names[a]=names_a
            pos[a]=site
    assert len(names)==29
    starts={'Base':'原版','A1':'A1','A1-2':'A1-2'}
    pairs={'Base':('BaseFT','BaseBB'),'A1':('A1FT','A1BB'),'A1-2':('A12FT','A12BB')}
    parent={a:p for p,pair in pairs.items() for a in pair}
    for p,(x,y)in pairs.items():
        names[x]=starts[p]+' 普通微调'
        names[y]=starts[p]+'＋同批次约束'
        pos[x]='普通微调' if p=='Base' else '②＋微调'
        pos[y]='⑥ 约束' if p=='Base' else '②＋⑥'
    anchors={k:g for g,ls in {
        'backbone':'Base','inputs':'I1 Aug H4','sharing':'A1 A1-2 E3 Graph Reuse',
        'width':'A1-1 Wide64 Wide128 Wide256 Norm64 Norm128 Norm256',
        'pairs':'Sum96 Mul96 Rank2 Cross2 SiLU AGLU','weights':'DyT DoRA VeRA',
        'training':'C5 ConR Ortho Monge','tuning':' '.join(parent)}.items() for k in ls.split()}
    hist_ref=ext.supplement(read,r,names,pos,anchors,full,N,S)
    assert len(names)==50 and len(r)==3600
    assert set(anchors)==set(names)==set(a for a,_,_ in r)
    values={k:tuple(float(t[m])for m in MET)for k,t in r.items()}
    def avg(a,g,ss=S,ref=None):
        return tuple(fmean(values[a,u,s][i]-(values[ref,u,s][i]if ref else 0)
                           for u in g for s in ss)for i in range(3))
    def diff(a,g,b='Base'):return avg(a,g,ref=b)
    def rises(a,g,b='Base'):return sum(diff(a,[u],b)[0]>0 for u in g)
    def seeds(a,g,b='Base'):return [avg(a,g,[s],b)[0] for s in S]
    def order(g):return sorted(names,key=lambda a:-avg(a,g)[0])
    def label(a):
        if a=='Base':return 'LatentAdditive'
        if a=='BaseBB':return '原版＋BB 同批次约束'
        if a in parent:return names[a].replace('同批次约束','BB')
        return a+' · '+names[a]
    def nums(v):return ' | '.join(f'{x:.6f}'for x in v)
    def change(a,g):return f'{diff(a,g)[0]:+.6f}' if a!='Base'else '参照'
    def note(a,g):
        if a=='Base':return '**参照** · 未微调'
        if a in parent:
            if a.endswith('BB'):
                ft=pairs[parent[a]][0]
                return f"**约束** · 较普通微调 {diff(a,g,ft)[0]:+.6f}"
            return '**对照** · 续训 40 步'
        dc,dm,de=diff(a,g)
        both=sum(all([x>0,y<0,z<0])for x,y,z in (diff(a,[u])for u in g))
        if dc>0 and dm<0 and de<0:
            return f'三项均改善 · {both}/{len(g)} 方向一致'
        return '、'.join(k for k,v in zip(('余弦','MMD','RMSE'),(dc,-dm,-de)) if v>0)+'改善' if max(dc,-dm,-de)>0 else '三项均未改善'
    def ranking(g):
        headings=' | '.join(f'[{label}](columns.md#{anchor})' for label,anchor in guide.SCORE_COLUMNS)
        table=['| 方法或对照 | '+headings+' |',
               '|---|---|---:|---:|---:|---:|---:|---|']
        best=[fn(avg(a,g)[i] for a in names)for i,fn in enumerate([max,min,min])]
        for a in order(g):
            marker='🟪' if a in ext.NEW else '🔹' if a in ext.HISTORY else '🟦' if a.endswith('BB') else '🟨' if a in parent else '⬜' if a=='Base'else '🟩'
            title=label(a)
            if a=='Base':title='**原版 '+title+'**'
            v=avg(a,g)
            scores=' | '.join(f'**{x:.6f}**'if x==b else f'{x:.6f}' for x,b in zip(v,best))
            rise=f'{rises(a,g)}/{len(g)}'if a!='Base' else '—'
            table.append(f'| {marker} [{title}](methods/{a}.md) | {pos[a]} | {scores} | {change(a,g)} | {rise} | {note(a,g)} |')
        return table
    nav='[小样本 9 方向](README.md#ranking) · [全部 12 方向](all.md) · [论文中的性能变化](#paper-results) · [③④⑤ 新实验与曲线](stage345/README.md) · [方法与论文](sources.md) · [BB 具体怎么改](methods/BB.md#bb-how) · [同起点对照](byloss/README.md) · [逐靶曲线](byloss/plots/README.md) · [复算](byloss/protocol.md#verify)'
    legend='🟪 本轮新训练　🔹 历史补录　🟩 已有独立改动　🟨 普通微调　🟦 加约束微调　⬜ 原版。按 **Cosine logFC** 降序，粗体为各列最优。Δ 和上涨方向均按同范围、同种子下的余弦与原版比较。点击列名查看[定义、公式与例子](columns.md)，点击方法名查看论文出处、接入步骤、选轮依据、逐靶结果与损失曲线。'
    flow='**① 对照与扰动输入 → ② 两个 MLP 提取特征 → ③ 逐维相加 → ④ 原 MLP 解码 → ⑤ 扰动后基因表达**。⑥ 表示训练损失或参数更新。'
    # Keep external results separate from the local rankings and CSV exports.
    papers=(ROOT/'papers/README.md').read_text(encoding='utf8').strip()
    paper_section=['<a id="paper-results"></a>','','#'+papers.replace('](./', '](papers/)')]
    def intro(g):
        is_small=g==small
        title='小样本 9 个方向'if is_small else '全部 12 个方向'
        scope='第 2、3、4 组的三靶训练细胞分别有 35、30、29 个。' if is_small else '包含第 1 组的 157 个三靶训练细胞，以及第 2、3、4 组的 35、30、29 个。'
        win=order(g)[0]
        new_best=next(a for a in order(g) if a in ext.NEW)
        summary=f'本轮单独测试了 **10 个新改法**，其中 [**{new_best}**](methods/{new_best}.md) 的余弦最高，为 **{avg(new_best,g)[0]:.6f}**（较原版 {change(new_best,g)}）。另补录 5 项历史实验。[查看新增结果与对照](stage345/README.md) · [训练与验证曲线 PDF](stage345/curves.pdf)'

        if is_small:
            summary=summary.replace('另补录',f"其 MMD PCA 略升。[OutDetect](methods/OutDetect.md) 的三项指标均改善，余弦提高 {diff('OutDetect',g)[0]:.6f}。另补录")
        return ['# LatentAdditive · GSE90063 单靶零测','',nav,'','<a id="byloss"></a>','<a id="ranking"></a>','',
                '## '+title+' · 合并评分与取舍','',flow,'',scope+f'共 **50 个配置**，每项 {len(g)} 个方向 × 6 个种子。隐藏目标的单靶训练和验证细胞均为 0。','',
                f"原版 Cosine logFC 为 **{avg('Base',g)[0]:.6f}**。[{label(win)}](methods/{win}.md) 排名第一，达到 **{avg(win,g)[0]:.6f}**（{change(win,g)}）。",'',summary,'',
                legend,'',*ranking(g),'',
                '三个指标先在同批次内评分，再对 7 个捕获批次、还原方向和 6 个种子等权汇总。表中差值按未取整的成对结果计算。三项均改善表示余弦上升、两项误差下降，方向一致数表示同一方向三项都改善的次数。','']
    page('all.md',intro(full)+['[小样本排名](README.md#ranking) · [对照与消融](README.md#paired) · [各组三指标](byloss/README.md) · [可复算汇总](ranking.csv)','',*paper_section])
    home=intro(small)+['[含第 1 组的全部 12 方向排名](all.md) · [50 项汇总 CSV](ranking.csv) · [29 个起始配置](byloss/earlier/README.md) · [6 个微调配置及其起点](byloss/README.md) · [10 个新配置和 5 个补录配置](stage345/README.md)','',
        *paper_section,'','<a id="paired"></a>','','## 对照与消融','',
        '**小样本组中，A1＋BB 的增益主要来自同批次约束。** 保留原版结构，加入约束比普通微调提高 '+f"{diff('BaseBB',small,'BaseFT')[0]:.6f}。两边都加约束时，A1 的编码改动额外提高 {diff('A1BB',small,'BaseBB')[0]:.6f}，有 {rises('A1BB',small,'BaseBB')}/9 个方向提高。仅看相对未微调原版的差值，无法分清两个改动各自的贡献。",'',
        '| 小样本组内比较 | 比较内容 | Δ Cosine logFC ↑ | Δ MMD PCA ↓ | Δ RMSE ↓ | 余弦上涨种子 |',
        '|---|---|---:|---:|---:|---:|']
    for a,b,t in [('BaseBB','BaseFT','只加约束'),('A1BB','A1FT','只加约束'),('A12BB','A12FT','只加约束'),('A1BB','BaseBB','固定约束，改编码'),('A12BB','BaseBB','固定约束，改编码')]:
        home.append(f"| [{label(a)}](methods/{a}.md) 减 [{label(b)}](methods/{b}.md) | {t} | "+' | '.join(f'{x:+.6f}'for x in diff(a,small,b))+f" | {sum(x>0 for x in seeds(a,small,b))}/6 |")
    home+=['','同一起点的微调对照均更新 40 步，按可见条件的最低验证 MSE 选步。加约束后，三个起点在第 2 组 [Nfkb1](byloss/plots/p2-Nfkb1.md) 上的余弦都下降。不同方向共用部分靶点，测试集也经过多轮探索，本表不能证明小样本受益更大或结果可推广到新数据。','',
        '[![约束与编码改造相对各自对照的变化，按还原方向和批次展示](byloss/plots/directions.png)](byloss/plots/README.md)','',
        '## 两路输入如何得到表达预测','',
        '\x60\x60\x60mermaid','flowchart LR','  X["① 对照表达"] --> E["② 表达 MLP"]','  T["① 扰动标签"] --> P["② 扰动 MLP"]','  P --> R["A1 或 A1-2 编码改动"]','  P --> A["③ 逐维相加"]','  R -.->|可选增量| A','  E --> A','  A --> D["④ 原 MLP 解码"] --> Y["⑤ 表达预测"]','  Y -.-> L["⑥ 训练损失"]','  H["同批可见单靶与对照"] -.->|仅加约束时| L','\x60\x60\x60','',
        '本轮分别改动③两路融合、④解码隐藏层或⑤原解码值的输出变换，每次只改一处。各项没有叠加图中的 A1 或 BB。详见[三处接法](stage345/README.md)。','',
        '原版直接将两路编码相加。A1 和 A1-2 在相加前修改扰动表示。同批次约束只在训练阶段提供参照，推断时没有新的输出网络。可查阅[具体接法与出处](sources.md)、[编码器实现](byloss/encoders.md)和[约束公式](byloss/protocol.md)。','',
        '<a id="bb-how"></a>','','## BB 具体怎么修改 LatentAdditive？','',
        '**BB 只改第⑥步的微调损失，保留①到⑤。** 例如隐藏 Stat3 时，每个批次用单 Nfkb1 和单 Stat1 各自相对同批对照的表达变化取平均，作为该批参考。把同批训练对照和单 Stat3 标签输入模型，用预测表达均值减去同批训练对照均值，得到预测效应。预测效应偏离参考越远，附加的平方误差惩罚越大。','',
        '这项惩罚和普通微调损失一起更新两个编码器和原解码器，新增可训练参数为 0。微调时不读取单 Stat3 实测表达。预测时直接使用选中的模型权重，不再计算惩罚，也不把参考值混入输出。','',
        '[三、BB 具体怎么修改 LatentAdditive？逐步接法、代码与真实日志](methods/BB.md#bb-how) · [普通微调与 BB 的对照曲线](byloss/plots/p1-Stat3.md)','',
        '## 训练与还原效果','',
        '下图展示第 1 组 Stat3 的普通微调和约束微调。该方向属于全部 12 方向，不计入小样本榜。可逐一查看[12 个方向的分数和训练曲线](byloss/plots/README.md)，或直接点击评分表中任一配置查看 6 个种子的轨迹。','',
        '[![第 1 组 Stat3 的训练误差、总损失和验证误差](byloss/plots/p1-Stat3.png)](byloss/plots/p1-Stat3.md)','',
        '[微调曲线 PDF](byloss/curves.pdf) · [微调工作簿](byloss/scores.xlsx) · [历史组合按相同指标复算](byloss/history.md) · [指标与划分](byloss/protocol.md) · [文件校验](SHA256SUMS)','',
        '在仓库根目录运行 \x60python -B byloss/verify.py\x60，可用 Python 3.9 及以上版本的标准库复算表格、检查选轮和曲线日志。复算范围限于已公开的记录，原始细胞矩阵和权重未包含在仓库中。']
    page('README.md',home)
    lines=['scope,rank,arm,directions,seeds,cosine_logfc,mmd_pca,rmse,delta_cosine_vs_base,delta_mmd_vs_base,delta_rmse_vs_base,directions_up,seeds_up']
    for name,g in [('small',small),('all',full)]:
        for i,a in enumerate(order(g),1):
            lines.append(','.join(map(str,[name,i,a,len(g),6,*avg(a,g),*diff(a,g),rises(a,g),sum(x>0 for x in seeds(a,g))])))
    page('ranking.csv',lines)
    page('columns.md',guide.column_guide(small,full,avg,diff,rises))
    page('sources.md',guide.source_index(names,anchors,parent,pairs,pos,r))
    page('stage345/README.md',ext.report(avg,diff,small,full,seeds,rises,r))
    tuning_trace=read(B/'data/curves.csv')
    page('methods/BB.md',guide.bb_document(r,small,full,avg,diff,rises,seeds,tuning_trace))
    logs=defaultdict(list)
    for row in tuning_trace:
        logs[row['arm'],row['unit'],int(row['seed'])].append(row)
    for a in names:
        ft=a in parent
        url='../byloss/data/curves.csv' if ft else '../curves/'+a+'.csv.gz'
        if not ft:
            for row in read(ROOT/'curves'/(a+'.csv.gz')):
                assert row['arm']==a
                logs[a,row['unit'],int(row['seed'])].append(row)
        assert (ROOT/'curves'/(a+'.png')).stat().st_size>10000
        fcsv='../byloss/data/runs.csv' if ft else '../byloss/earlier/runs.csv'
        if a in ext.CANDIDATES:fcsv='../stage345/runs.csv'
        extra={int(t['parameters'])-627984 if ft else int(t['extra'])for (c,_,_),t in r.items()if c==a}
        assert len(extra)==1
        out=guide.intro(a,names,pos[a],extra.pop(),parent,pairs,anchors,fcsv,url,r,logs,full,small,diff,rises,seeds)
        out+=['','| GSE90063 零测 | Cosine logFC ↑ | MMD PCA ↓ | RMSE ↓ | 余弦较原版 | 上涨种子 | 种子差值标准差 |','|---|---:|---:|---:|---:|---:|---:|']
        for g,n in [(small,'小样本 9 方向'),(full,'全部 12 方向')]:
            ds=seeds(a,g)
            tail=f'{sum(x>0 for x in ds)}/6 | {stdev(ds):.6f}' if a!='Base'else '— | —'
            out.append(f'| {n} | {nums(avg(a,g))} | {change(a,g)} | {tail} |')
        out+=guide.comparison(a,parent,pairs,small,full,diff,rises,seeds)
        out+=ext.contrasts(a,hist_ref,small,full,r,S)
        out+=['','## 逐靶结果','',
              '每个还原方向取六个种子的均值。三靶训练数只计三个靶点同时出现的细胞。差值以对应方向未微调的原版为参照。','',
              '| 组 | 三靶组合 | 目标 | 三靶训练数 | 单靶测试数 | Cosine logFC ↑ | MMD PCA ↓ | RMSE ↓ | 余弦较原版 |','|---:|---|---|---:|---:|---:|---:|---:|---:|']
        for f in folds:
            u=f['unit']
            out.append(f"| {f['panel']} | {f['atoms']} | {f['target']} | {N[u]} | {f['target_test']} | {nums(avg(a,[u]))} | {change(a,[u])} |")
        unit='步'if ft else '轮'
        out+=['','## 训练和验证曲线','',
              '每个方向叠加六个种子的实际轨迹，实线为训练 MSE，虚线为验证 MSE，圆点为各自选中的最低验证误差。'+('每组上排为训练，下排为验证。同一方向的同类子图在六个微调配置间采用相同尺度。第 0 步是微调起点。' if ft else '曲线在实际结束轮次停止，不向后填充。')+'实际优化目标见日志中的 objective 列。','',
              f"![{a} 在 12 个方向的训练和验证曲线](../curves/{a}.png)",'',
              f'### 各种子选中的{unit}次','',
              '| 组 | 目标 | '+' | '.join(map(str,S))+' |','|---:|---|---:|---:|---:|---:|---:|---:|']
        for f in folds:
            cells=[]
            for s in S:
                k=a,f['unit'],s
                t=r[k]; v=logs[k]; j=int(t['selected'])
                idx='step'if ft else 'epoch'
                assert [int(x[idx])for x in v]==list(range(41) if ft else range(1,int(t['epochs'])+1))
                assert [int(x[idx])for x in v if int(x['chosen'])]==[j]
                assert abs(float(v[j if ft else j-1]['val'])-min(float(x['val'])for x in v))<1e-10
                cells.append(str(j))
            out.append(f"| {f['panel']} | {f['target']} | "+' | '.join(cells)+' |')
        page('methods/'+a+'.md',out+['','选中最后一'+unit+'不能单独证明收敛。各次训练只用可见条件的验证 MSE 选择模型。'])
    assert set(logs)==set(r)
    print('Verified 50 configurations, 3600 evaluations,',sum(map(len,logs.values())),'logged points.')
