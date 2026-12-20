"""Check paired summaries and the rendered pages with Python 3.9+ (standard library).
Default: read only. --render explicitly rebuilds generated Markdown from the posted data.
"""
import csv, json, hashlib, math, sys
from pathlib import Path
from statistics import fmean as mean, stdev
from collections import defaultdict
from itertools import product
if not __debug__:
    raise RuntimeError('Run without -O.')
P=Path(__file__).resolve().parent
D=P/'data'
def rows(name):
    with (D/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def fields(t,keys):return tuple(float(t[k])for k in keys)
def eq(x,y):
    assert math.isclose(float(x),float(y),rel_tol=1e-11,abs_tol=1e-11),(x,y)
def vector(a,b):
    assert len(a)==len(b)
    for x,y in zip(a,b):eq(x,y)
def avg(v):return tuple(map(mean,zip(*v)))
def delta(v,w):return tuple(x-y for x,y in zip(v,w))
def gains(values):return sum(t[0]>0 for t in values)
def joint(values):return sum(x>0 and y<0 and z<0 for x,y,z in values)
def key(t):return t['arm'],t['unit'],int(t['seed'])
def data(rr):
    z={key(r):r for r in rr}
    assert len(z)==len(rr)
    return z
def md(rel,lines):
    text='\n'.join(lines).rstrip()+'\n';f=P/rel
    if '--render' in sys.argv:
        f.parent.mkdir(exist_ok=True,parents=True)
        f.write_bytes(text.encode())
    else:assert f.read_text(encoding='utf-8')==text,rel
S=(42,314,2718,51735,44345,37769)
F=rows('folds')
U=[r['unit'] for r in F]
N={r['unit']:int(r['n7'])for r in rows('counts')}
G={'small':[u for u in U if N[u]<50],'all':U,'large':[u for u in U if N[u]>=50]}
MET=('cos','mmd','rmse')
DEL=('d_cos','d_mmd','d_rmse')
A={'Base':'原版','A1':'A1','A1-2':'A1-2'}
PAIR={'Base':('BaseFT','BaseBB'),'A1':('A1FT','A1BB'),'A1-2':('A12FT','A12BB')}
BB=[v[1]for v in PAIR.values()]
M={m:a for a,pair in PAIR.items()for m in (a,*pair)}
titles={a:'原版 LatentAdditive' if a=='Base'else a+' 起点' for a in A}
for a,(x,y) in PAIR.items():
    titles[x]=A[a]+' 普通微调';titles[y]=A[a]+'＋BB 约束'
r=data(rows('runs'));z=data(rows('starts'));R={**r,**z}
scores={k:fields(v,MET)for k,v in R.items()}
def val(a,g=U,ss=S):return avg(scores[a,u,s]for u in g for s in ss)
def diff(a,b,g=U,ss=S):return avg(delta(scores[a,u,s],scores[b,u,s])for u in g for s in ss)
def perunit(a,b,g):return [diff(a,b,[u])for u in g]
def perseed(a,b,g):return [diff(a,b,g,[s])for s in S]
def rank(g):return sorted(M,key=lambda a:-val(a,g)[0])
def file(t):return 'p'+t['panel']+'-'+t['target']
def check():
    stamp=json.loads((D/'audit.json').read_bytes())
    for path,h in stamp['exports'].items():assert digest(D/path)==h,path
    assert len(U)==len(set(U))==12 and [N[u]for u in U]==[157]*3+[35]*3+[30]*3+[29]*3
    for t in F:
        assert t['dataset']=='GSE90063' and t['budget']=='zero'and t['gene_count']=='2000'
        assert t['target_train']==t['target_val']==t['train_val_test_overlap']=='0'
        assert sum(map(int,t['test_batch_n'].split(',')))==int(t['target_test'])
    assert set(z)==set(product(A,U,S)) and set(r)==set(product(set(M)-set(A),U,S))
    assert sum(int(q['reused'])for q in r.values())==72
    receipts=data(rows('receipts'));assert set(receipts)==set(r)
    logs=defaultdict(list);batches=defaultdict(dict)
    for t in rows('curves'):logs[key(t)].append(t)
    for t in rows('by_batch'):
        k=key(t);j=t['batch'];assert j not in batches[k]
        batches[k][j]=fields(t,MET)
    assert set(logs)==set(batches)==set(r)
    B=sorted(next(iter(batches.values())))
    assert len(B)==7
    for k,t in r.items():
        a,u,s=k;v=logs[k]
        assert sorted(batches[k])==B and all(math.isfinite(x) for x in scores[k])
        vector(avg(batches[k].values()),scores[k])
        assert [int(x['step']) for x in v]==list(range(41))
        pick=min(range(41),key=lambda j:float(v[j]['val']))
        assert pick==int(t['selected']) and [int(row['step'])for row in v if int(row['chosen'])]==[pick]
        eq(v[pick]['val'],t['best_val'])
        assert t['source_sha']==receipts[k]['receipt'] and t['reused']==receipts[k]['reused']
        assert int(t['parameters'])==627984+(2144 if M[a]!='Base'else 0)
        assert int(t['reused'])==int(M[a]=='Base' and s in S[:3])
        for row in v:
            tr,pen,obj,va=fields(row,('train','penalty','objective','val'))
            assert all(math.isfinite(i) and i>=0 for i in (tr,pen,obj,va))
            eq(tr+pen,obj)
            if a.endswith('FT'):eq(pen,0)
        if a in BB:
            p=PAIR[M[a]][0],u,s
            for j in ('initial','start_receipt','start'):assert receipts[k][j]==receipts[p][j]
            for j in ('train','val'):eq(v[0][j],logs[p][0][j])
    summary=rows('summary')
    assert {(t['group'],t['arm'])for t in summary}==set(product(G,M))
    for t in summary:
        a=t['arm'];g=G[t['group']]
        vector(val(a,g),fields(t,MET));eq(diff(a,'Base',g)[0],t['delta_cos'])
    for name,count in [('paired',24),('directions',96),('batches',70)]:
        rr=rows(name);assert len(rr)==count
        for t in rr:
            a,b=t['arm'],t['reference'];g=G[t['group']] if name!='directions' else [t['unit']]
            if name=='batches':
                values=[avg(delta(batches[a,u,s][j],batches[b,u,s][j])for u in g for s in S)for j in B]
                i=B.index(t['batch']);vector(values[i],fields(t,DEL))
                vector(avg(values[:i]+values[i+1:]),fields(t,('without_cos','without_mmd','without_rmse')))
                continue
            vector(diff(a,b,g),fields(t,DEL))
            ds=perseed(a,b,g);du=perunit(a,b,g)
            eq(gains(ds),t['seeds_up'])
            if name=='paired':
                eq(gains(du),t['dirs_up']);eq(joint(du),t['dirs_all_three'])
                eq(stdev(x[0]for x in ds),t['seed_sd_cos'])
    assert set(data(rows('legacy')))==set(product(['Start','Plain','Penalty','Both'],U,(42,314,2718,1905,1906,1907)))
    for f in F:assert (P/'plots'/(file(f)+'.png')).is_file()
    print('OK: 216 starts, 216 matched pairs, 432 selected checkpoints, 17712 steps, 3024 batch scores, 288 historical results.')
def nums(t,sign=False):return ' | '.join(format(x,'+.6f'if sign else '.6f')for x in t)
def root():
    sys.path.insert(0,str(P.parent))
    from rankings import generate
    generate('--render' in sys.argv)
def ranking(g):
    t=['|方法或对照|Cosine logFC ↑|MMD PCA ↓|RMSE ↓|余弦较原版|','|---|---:|---:|---:|---:|']
    for a in rank(g):
        inc=f"{diff(a,'Base',g)[0]:+.6f}" if a!='Base'else '参照'
        t.append(f'|[{titles[a]}](../methods/{a}.md)|{nums(val(a,g))}|{inc}|')
    return t
def index():
    t=['# 同批次约束能提高单靶零测恢复精度吗？','','[仓库首页](../README.md#byloss) · [BB 独立说明](../methods/BB.md) · [实验设计](protocol.md) · [每个靶点的图表](plots/README.md) · [旧组合复算](history.md) · [前 29 个配置](earlier/README.md) · [Excel](scores.xlsx) · [训练与验证曲线 PDF](curves.pdf)','',
    '以训练阶段的同批次效应为参照。复用 216 个起始模型，各自做普通微调和加约束微调。432 条记录中复用 72 条，新增 360 次。每个目标的单靶实测细胞均未用于训练或选步。','']
    for name,title in [('small','小样本 · 9 个方向'),('all','全部 · 12 个方向'),('large','第 1 组 · 3 个方向')]:
        g=G[name]
        t+=['## '+title,'',*ranking(g),'','### '+title.split(' · ')[0]+'配对变化','','下表为左列减右列。余弦差为正、两项误差差值为负表示改善。先在对应方向或种子上取平均，再统计改善数量。','',
        '|实验配置|对照|Δ 余弦|Δ MMD|Δ RMSE|余弦上升种子|三项都改善的方向|','|---|---|---:|---:|---:|---:|---:|']
        for a,b in [(y,x)for x,y in PAIR.values()]+[(a,'BaseBB')for a in BB[1:]]:
            t.append(f'|{titles[a]}|{titles[b]}|{nums(diff(a,b,g),True)}|{gains(perseed(a,b,g))}/6|{joint(perunit(a,b,g))}/{len(g)}|')
        t+=['']
    t+=['## 判断依据','','固定起点后，加约束在 11/12 个方向提高了余弦。每个起点都出现了相同的例外，第 2 组 Nfkb1。固定约束后再改编码器，A1 的余弦只在 4/9 个小样本方向上更高。A1-2 在全部方向上余弦最高，A1 的两项平均误差更低。差值均用未取整分数计算。','',
        '![逐方向和逐批次的余弦变化](plots/directions.png)','','[逐方向差值](data/directions.csv) · [分批次及省略一个批次的结果](data/batches.csv) · [六种子配对差和标准差](data/paired.csv) · [复核命令与数据表](protocol.md#verify)']
    md('README.md',t)

def methods():
    intro={'Base':'原版保留表达与扰动两路 MLP、潜变量逐维相加及原解码器，共 627,984 个可学习参数。只有加约束微调使用⑥的额外损失，网络结构保持原样。',
    'A1':'② 扰动编码之后，③ 相加之前。每个靶点有一个可复用向量，用其他靶点的向量调整组合中的贡献。额外 2,144 个参数。做单靶预测时只剩共享向量，搭档修正自然为零。设计借鉴 [InDyVAE](https://pubmed.ncbi.nlm.nih.gov/42976571/) 的个体与组合表示，本项目使用轻量投影并保留 LatentAdditive 解码器。',
    'A1-2':'② 扰动编码之后，③ 相加之前。沿用 [A1](A1.md) 的共享向量和 2,144 个额外参数。取四种可见组合的训练细胞数 n，分别计算 n / (n + 四组计数的中位数)，按各自的 n 加权平均。每折用该固定系数减弱搭档修正。这是本项目的对照设计，单靶推断保留共享向量。'}
    for a,(x,y)in PAIR.items():
        t=['# '+A[a]+' · 普通微调与同批次约束','','[首页](../../README.md#byloss) · [三指标总表](../README.md) · [实现和控制变量](../protocol.md) · [原始曲线](../curves.pdf)','','## 改动位置','',intro[a],'',
            '⑥ 训练时，在同一批次内用可见两个单靶相对对照的平均效应，约束隐藏单靶的预测。这个附加项没有可训练参数。两边的所有主干和已有分支参数均可更新，预测都由原解码器输出。','']
        for key0,label in [('small','小样本 9 个方向'),('all','全部 12 个方向')]:
            g=G[key0]
            t+=['## '+label,'','|阶段|Cosine logFC ↑|MMD PCA ↓|RMSE ↓|','|---|---:|---:|---:|']
            for m in [a,x,y]:
                t.append(f'|[{titles[m]}](../../methods/{m}.md)|'+nums(val(m,g))+'|')
            t+=['|约束减普通微调|'+nums(diff(y,x,g),True)+'|','']
            ds=perseed(y,x,g)
            t+=[f'六个种子中有 {joint(ds)}/6 个种子的三项平均分同时改善。余弦差的跨种子样本标准差为 {stdev(q[0]for q in ds):.6f}。','']
        t+=['## 分方向核对','','点击靶点查看该方向三组对照的曲线、分数和每个种子的选步。各差值均为约束微调减普通微调。','',
        '|组|恢复目标|普通微调余弦|约束微调余弦|Δ 余弦|Δ MMD|Δ RMSE|上升种子数|','|---|---|---:|---:|---:|---:|---:|---:|']
        for f in F:
            g=[f['unit']]
            t.append(f"|{f['panel']}|[{f['target']}](../plots/{file(f)}.md)|{val(x,g)[0]:.6f}|{val(y,g)[0]:.6f}|{nums(diff(y,x,g),True)}|{gains(perseed(y,x,g))}/6|")
        t+=['','## 验证选步','','每次微调在第 0 至 40 步中选取可见条件验证 MSE 最低的一步。选中第 0 步表示保留起点。选到第 40 步不足以证明收敛。','',
        '|设置|第 0 步|第 40 步|总记录|','|---|---:|---:|---:|']
        for m in [x,y]:
            p=[int(v['selected']) for k,v in r.items() if k[0]==m]
            t.append(f'|{titles[m]}|{p.count(0)}|{p.count(40)}|{len(p)}|')
        t+=['','[逐次得分](../data/runs.csv) · [全部日志](../data/curves.csv) · [配对记录](../data/receipts.csv)']
        t[2:2]=[f'[原论文及独立实验](../../methods/{a}.md) · [普通微调说明](../../methods/{x}.md) · [加入 BB 的接法](../../methods/{y}.md) · [BB 单独介绍](../../methods/BB.md)','']
        md('methods/'+a+'.md',t)
def plots():
    t=['# 逐方向的预测结果与微调曲线','','[回到三指标总表](../README.md) · [37 页逐次曲线](../curves.pdf) · [逐步记录](../data/curves.csv) · [当前划分](../data/folds.csv)','',
        '每组轮换三个隐藏目标。点击靶点看各配置三项分数与曲线。右侧三列是同一起点的约束微调减普通微调，均为 Cosine logFC 差值。','',
        '|组|三靶组合|三靶训练数|还原靶点|测试数|原版 Δ|A1 Δ|A1-2 Δ|','|---:|---|---:|---|---:|---:|---:|---:|']
    for i,f in enumerate(F):
        u=f['unit'];g=[u];name=file(f)
        t.append(f"|{f['panel']}|{f['atoms']}|{N[u]}|[{f['target']}]({name}.md)|{f['target_test']}|"+nums([diff(y,x,g)[0]for x,y in PAIR.values()],True)+'|')
        v=[f"# 第 {f['panel']} 组 · 恢复 {f['target']}",'',
           f"[方向索引](README.md) · [总表](../README.md) · [逐种子曲线，第 {i*3+2}–{i*3+4} 页](../curves.pdf#page={i*3+2}) · [逐次分数](../data/runs.csv)",'',
           f"三靶组合 **{f['atoms']}**，三靶训练细胞 {N[u]} 个，目标单靶训练与验证各 0 个。使用 {f['target_test']} 个目标单靶测试细胞、7 个捕获批次、2,000 个评估基因。结果取六个种子的平均。",'',
           '|配置|Cosine logFC ↑|MMD PCA ↓|RMSE ↓|余弦较微调前原版|','|---|---:|---:|---:|---:|']
        for m in rank(g):
            dx=f"{diff(m,'Base',g)[0]:+.6f}" if m!='Base'else '参照'
            v.append(f'|[{titles[m]}](../../methods/{m}.md)|{nums(val(m,g))}|{dx}|')
        v+=['','## 训练与验证','','每个种子分别按可见条件的最低验证 MSE 选步。图中按步平均得到的轨迹仅用于观察训练变化，表中测试成绩按独立选步后汇总。','',
            f'![{name} 训练误差、优化目标与验证误差]({name}.png)','','## 各种子选中的步数','','|配置|'+'|'.join(map(str,S))+'|','|---|'+'---:|'*len(S)]
        for m in [k for pair in PAIR.values()for k in pair]:
            v.append('|'+titles[m]+'|'+'|'.join(r[m,u,s]['selected']for s in S)+'|')
        v+=['','[上一个方向]('+file(F[(i-1)%12])+'.md) · [下一个方向]('+file(F[(i+1)%12])+'.md)']
        md('plots/'+name+'.md',v)
    md('plots/README.md',t+['','![同批次约束各方向的改善与下降](directions.png)'])
def history():
    legacy=data(rows('legacy'));old={k:fields(t,MET)for k,t in legacy.items()}
    t=['# 旧 ByBatch 组合与本轮对照','','[本轮三指标](README.md) · [旧版 ByBatch 方法页](https://github.com/myc961/latent-additive-neural-ablations/blob/aec7eb9e8fba5c9c300d7dce31fcf8216616469d/inside/methods/ByBatch.md#tuning) · [旧记录的复算数据](data/legacy.csv)','',
    '旧版组合同时用了 1,024 参数的特征修正层和同批次训练约束。本轮仅沿用约束，分别配合原版、A1 或 A1-2。用已保存的权重复算旧预测。各表均包含全部 12 个方向。','',
    '旧组的六个种子为 42、314、2718、1905、1906、1907。本轮后三个种子改为 51735、44345、37769。不能从两个六种子均值直接归因，跨轮比较仅使用共同三个种子。']
    for ss,heading in [((42,314,2718,1905,1906,1907),'旧六种子'),(S[:3],'共同三种子')]:
        t+=['','## '+heading+'','','|配置|Cosine logFC ↑|MMD PCA ↓|RMSE ↓|','|---|---:|---:|---:|']
        for m,title in [('Start','旧原版'),('Plain','普通微调'),('Penalty','仅同批约束'),('Both','旧特征修正＋同批约束')]:
            t.append('|'+title+'|'+nums(avg(old[m,u,s]for u in U for s in ss))+'|')
        if len(ss)==3:
            for a in BB[1:]:t.append('|本轮 '+titles[a]+'|'+nums(val(a,U,ss))+'|')
    md('history.md',t+['','旧版单独约束的历史汇总曾做过微小的浮点校正。本页直接用旧权重的逐细胞预测评分。本页只比较采用相同评分方式的结果。'])
def earlier():
    with (P/'earlier/runs.csv').open(encoding='utf-8-sig',newline='')as f:q=data(list(csv.DictReader(f)))
    assert len(q)==2088
    listing=(P/'earlier/README.md').read_text(encoding='utf8')
    for a in {k[0] for k in q}:
        assert f'[{a}](../../methods/{a}.md)' in listing,a
    for k in z:vector(fields(q[k],MET),scores[k])
    prior={a for a,_,_ in q}
    assert len(prior)==29 and set(q)==set(product(prior,U,S))
    for (a,u,s),item in q.items():
        vector(fields(item,('delta_cos','delta_mmd','delta_rmse')),delta(fields(item,MET),fields(q['Base',u,s],MET)))
if __name__=='__main__':
    check();earlier();index();methods();plots();history();root()
    print('OK: 29 previous configurations, homepage, method pages and 12 direction tables.')
