"""Extracted forward pass of the 10 new fits. Supply the original model and fold training arrays.
The caller initializes the backbone before passing it in. Inputs for OutSelect/OutScale are
X_train (n x 2000), code_train (integer 0 for controls) and batch_train (integers 0..6).
These two modules use only the 379 training controls. No target test cells are consumed.
Use make_model below with a freshly initialized CPU backbone and move to GPU afterwards.
"""
from types import SimpleNamespace
import torch
from torch import nn
from .module345 import TwoStream, HiddenChange, OutputChange

def npar(model):
    return sum(p.numel() for p in model.parameters() if p.requires_grad)

NAMES={'MultiCh':'双路通道调节','DiffAtt':'差分注意力','GateAtt':'门控注意力','HyperMix':'动态残差混合','StarDec':'乘法交互','FANDec':'傅里叶特征','RatDec':'分组有理激活','OutSelect':'弱响应选择性调节','OutDetect':'表达强度软门','OutScale':'逐基因效应缩放'}
COUNT=dict(MultiCh=512,DiffAtt=1536,GateAtt=1280,HyperMix=32,StarDec=3072,FANDec=3072,RatDec=3083,OutSelect=2000,OutDetect=2000,OutScale=2000)
class Net(nn.Module):
    def __init__(self,a,f,backbone):
        super().__init__();self.arm=a
        self.main=backbone
        assert npar(self.main)==627984 and not self.main.decoder.softplus_output
        assert isinstance(self.main.decoder.network.network[6],nn.LayerNorm)
        assert not any('test'in k or 'val'in k for k in f.inputs)
        self.site=3 if a in ('MultiCh','DiffAtt','GateAtt','HyperMix') else 4 if a.endswith('Dec') else 5
        with torch.random.fork_rng(devices=[]):
            torch.random.default_generator.manual_seed(86000+f.s)
            self.branch=TwoStream(a) if self.site==3 else HiddenChange(a) if self.site==4 else OutputChange(a,f.inputs)
        assert npar(self.branch)==COUNT[a],(a,npar(self.branch))
    def forward(self,x,d,b,enabled=True):
        g=self.main.gene_encoder(torch.cat([x,b],1))
        u=self.main.pert_encoder(d)
        z=g+u
        if enabled and self.site==3:z=z+self.branch(g,u)
        z=torch.cat([z,b],1)
        if enabled and self.site==4:
            for i,layer in enumerate(self.main.decoder.network.network):
                z=layer(z)
                if i==6:z=z+self.branch(z)
            return z,None
        y=self.main.decoder(z,library_size=None)
        if enabled and self.site==5:y=self.branch(y,b)
        return y,None

def make_model(backbone,arm,seed,training=None):
    if arm not in NAMES:
        raise KeyError(arm)
    return Net(arm,SimpleNamespace(s=seed,inputs=training or {}),backbone)
