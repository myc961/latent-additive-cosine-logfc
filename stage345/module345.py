"""One residual adaptation per fit. X, d and b are the original inputs. No external predictor."""
import math
import torch
from torch import nn
from torch.nn import functional as F

def zero_in(dim,out):
    m=nn.Linear(dim,out,bias=False)
    nn.init.zeros_(m.weight)
    return m

class TwoStream(nn.Module):
    def __init__(self,name):
        super().__init__()
        self.name=name
        if name=='MultiCh':
            self.shrink=nn.Linear(32,8,bias=False);self.expand=zero_in(8,32)
        elif name=='HyperMix':
            self.mix=zero_in(32,1)
        else:
            self.query=nn.Linear(32,16 if name=='DiffAtt' else 8,bias=False)
            self.key=nn.Linear(32,16 if name=='DiffAtt' else 8,bias=False)
            self.value=nn.Linear(32,8,bias=False)
            self.out=zero_in(8,32)
            if name=='GateAtt':self.gate=nn.Linear(32,8,bias=False)
    def forward(self,g,u):
        if self.name=='MultiCh':
            return (2*torch.sigmoid(self.expand(F.relu(self.shrink((g+u)*.5))))-1)*(g+u)
        if self.name=='HyperMix':
            def adjust(t):
                return torch.tanh(self.mix(F.layer_norm(t,(32,))))*t
            return .1*(adjust(g)+adjust(u))
        # softmax([a,b])[0] == sigmoid(a-b) for two tokens. Same key and value maps.
        q=self.query(g+u)
        k=self.key(g-u)
        a=torch.sigmoid((q*k).reshape(-1,q.shape[1]//8,8).sum(-1)/math.sqrt(8))
        if self.name=='DiffAtt':
            # lambda fixed at 1. The difference between two attention maps sums to zero.
            z=(a[:,:1]-a[:,1:])*self.value(g-u)
        else:
            z=torch.sigmoid(self.gate(g+u))*(self.value(u)+a*self.value(g-u))
        return self.out(z)

class HiddenChange(nn.Module):
    def __init__(self,name):
        super().__init__()
        self.name=name
        if name=='StarDec':
            self.p=nn.Linear(128,16,bias=False);self.out=zero_in(8,128)
        elif name=='FANDec':
            self.p=nn.Linear(128,10,bias=False);self.out=zero_in(14,128)
        elif name=='RatDec':
            self.p=nn.Linear(128,12,bias=False);self.out=zero_in(12,128)
            self.num=nn.Parameter(torch.tensor([[0.,1.,0.]]*3))
            self.den=nn.Parameter(torch.tensor([.1,.1]))
        else:raise KeyError(name)
    def forward(self,h):
        x=self.p(h)
        if self.name=='StarDec':
            a,b=x.chunk(2,-1)
            z=F.relu6(a)*b
        elif self.name=='FANDec':
            t,v=x.split((4,6),-1)
            z=torch.cat((torch.cos(t),torch.sin(t),F.gelu(v)),dim=-1)
        else:
            x=x.reshape(-1,3,4)
            a,b,c=self.num.T.unsqueeze(-1).unbind(0)
            denom=1.+torch.abs(x*(self.den[0]+x*self.den[1]))
            z=((a+x*(b+x*c))/denom).flatten(1)
        return self.out(z)

class OutputChange(nn.Module):
    """Expression-scale transforms of the original decoder only. No second predictor."""
    def __init__(self,name,z):
        super().__init__()
        self.name=name
        self.alpha=nn.Parameter(torch.zeros(2000))
        if name!='OutDetect':
            controls=z['code_train']==0
            x=torch.from_numpy(z['X_train'][controls]).double()
            bt=torch.from_numpy(z['batch_train'][controls]).long()
            assert len(x)==379 and len(bt.unique())==7
            self.register_buffer('mu',torch.stack([x[bt==i].mean(0) for i in range(7)]).float())
            if name=='OutSelect':
                self.register_buffer('sigma',torch.stack([x[bt==i].std(0,unbiased=False) for i in range(7)]).float())
            else:assert name=='OutScale'
    def forward(self,y,b):
        if self.name=='OutDetect':
            return y*(2*torch.sigmoid(self.alpha*y))
        diff=y-b@self.mu
        if self.name=='OutScale':
            ratio=F.softplus(self.alpha)/math.log(2.)
            return y+(ratio-1)*diff
        weight=torch.sigmoid(-diff.abs()/(b@self.sigma+0.01))
        return y-torch.tanh(self.alpha)*weight*diff
