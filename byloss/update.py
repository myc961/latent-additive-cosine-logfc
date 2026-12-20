"""Verbatim fine-tuning loop and model adapter. Supply the trained network, forward function and regularizer as documented in protocol.md. No local paths or checkpoints."""
import math
import torch
from torch import nn

class Forward(nn.Module):
    def __init__(self,model,a):
        super().__init__();self.net=model;self.a=a
    def forward(self,x,d,c):
        return self.net(x,d,c if self.a=='Base' else c['batch'])

def refine(net,fn,reg,bb):
    params=list(net.parameters())
    opt=torch.optim.Adam(params,lr=3.e-5,foreach=True)
    rec=[];best=math.inf
    for i in range(41):
        opt.zero_grad(set_to_none=True)
        with torch.set_grad_enabled(i<40):
            eff,_,tr,val=fn(net);p=reg(eff,'ByBatch')if bb else tr.new_zeros(())
            obj=tr+p
            train,penalty,loss,v=torch.stack([tr,p,obj,val]).detach().cpu().tolist()
            assert all(math.isfinite(t) for t in (train,penalty,loss,v))
            rec.append(dict(step=i,train=train,penalty=penalty,objective=loss,val=v,grad_norm=''))
            if v<best:
                best=v;sel=i;state={k:t.detach().clone() for k,t in net.net.state_dict().items()}
            if i<40:
                obj.backward()
                rec[-1]['grad_norm']=float(torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True))
                opt.step()
    net.net.load_state_dict(state,strict=True)
    return rec,sel,best
