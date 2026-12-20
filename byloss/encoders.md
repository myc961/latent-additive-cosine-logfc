# 扰动编码改造的实现

[实验流程](protocol.md) · [A1 结果](methods/A1.md) · [A1-2 结果](methods/A1-2.md) · [微调更新](update.py)

下面摘录本次模型中的 PyTorch 运算。省略了其他分支及诊断代码。两个分支都只更新加法前的扰动向量，输出仍由原解码器产生。

## A1 共享靶点表示与搭档修正

扰动标签 d 有三列。每行开一个或多个靶点，未受扰动时全为 0。训练起始时使用如下参数。

```python
self.own = nn.Parameter(torch.empty(3, 32))
nn.init.normal_(self.own, std=.18)
self.mod = nn.Linear(32, 32, bias=False)
self.out = nn.Linear(32, 32, bias=False)
nn.init.zeros_(self.out.weight)
```

第一次训练前投影为零，微调时直接使用训练后选中的权重。参数量为 3 × 32 + 32 × 32 + 32 × 32 = 2,144。

```python
shared = d @ self.own
others = shared[:, None, :] - self.own[None, :, :]
pair = self.own[None, :, :] * torch.tanh(self.mod(others))
h = shared + (pair*d[:, :, None]).sum(1)
return self.out(h)
```

当只有靶点 A 时，A 对应的 others 是零，其他靶点会被标签 d 屏蔽。因此单靶预测仍有共享向量，搭档修正为零。学习组合时，搭档项还会参与梯度更新。

## A1-2 固定衰减

使用当前方向训练集的标签计数。3、5、6、7 分别表示 AB、AC、BC、ABC。固定系数每个方向算一次，包含所有组合的计数。

```python
codes=np.array([3,5,6,7])
n=np.bincount(np.asarray(z['code_train']).reshape(-1).astype(int),minlength=8)[codes]
assert min(n)>0
weights=n/(n+np.median(n))
self.fixed=float(np.average(weights,weights=n))
```

该版本使用前一节的共享向量及映射。下式的 c 为对应的 A1 编码器，版本编号为 2，始终选用固定系数。

```python
shared=d@c.own
others=shared[:,None,:]-c.own[None,:,:]
cross=c.own[None,:,:]*torch.tanh(c.mod(others))
z=self.fixed if self.v==2 else self.partner(d)
return c.out(shared+(cross*d[:,:,None]).sum(1)*z)
```

## 与主干的连接

以下列出分别选用其中一个分支时的计算。x 是对照表达，b 是批次独热向量。r 是上面的增量。训练时更新两路编码器、分支和解码器。ByBatch 只对由预测表达计算的效应施加额外损失。

```python
g=self.main.gene_encoder(torch.cat([x,b],1))
u=self.main.pert_encoder(d)
r=self.branch(x,d,b,g,u)
u=u+r
y=g+u
return self.main.decoder(torch.cat([y,b],1),library_size=None)
```

### 来源

- [InDyVAE 论文记录](https://pubmed.ncbi.nlm.nih.gov/42976571/)和[作者仓库](https://github.com/yuqi0373-rgb/InDyVAE)提供个体与组合建模思路。这里的实现和训练任务均由本项目定义。
- A1 所在原始实验文件 `encoders15.py` 的 SHA-256 为 `a4e5e0d1d2de95ead78966705d7182e9a959d7b4e6351b12f656af88e478cc30`。
- A1-2 所在原始实验文件 `variants12.py` 的 SHA-256 为 `bad1d7416e1496d3c61e26cbe6c34d04aebb101807f76f956d1d578bae18aea4`。
