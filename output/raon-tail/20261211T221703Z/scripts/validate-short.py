"""Check output, final state and untouched slots against an independent FP32 recurrence."""
import json
import torch
from vllm.models.raon1_mini.rda_recurrent import fused_recurrent_rda_fwd

torch.manual_seed(2468)
device="cuda"
cases=[]
for lengths, flags, lower,heads in [
    ([1,1,1,1,1,1,1,4],[True]*8,-5.,40),
    ([4],[False],-5.,4),
    ([2,1,6,1],[True,False,True,False],None,4),
]:
    tokens=sum(lengths)
    dim=128
    q,k,v,g=(torch.randn((1,tokens,heads,dim),device=device,dtype=torch.bfloat16) for _ in range(4))
    beta=torch.randn(1,tokens,heads,device=device,dtype=torch.bfloat16)
    a_log=torch.randn(heads,device=device)*.2
    bias=torch.randn(heads*dim,device=device)*.1
    cached=torch.randn((2*len(lengths)+2,heads,dim,dim),device=device)*.1
    desired=cached.clone()
    slots=[2*i+1 for i in reversed(range(len(lengths)))]
    starts=[0]
    for n in lengths:starts.append(starts[-1]+n)
    expected=torch.zeros_like(q)
    for i,slot in enumerate(slots):
        state=cached[slot].clone() if flags[i] else torch.zeros_like(cached[slot])
        for t in range(starts[i],starts[i+1]):
            qt,kt,vt,gt=(x[0,t].float() for x in (q,k,v,g))
            qt=qt*torch.rsqrt((qt*qt).sum(-1,keepdim=True)+1.e-6)*dim**-.5
            kt=kt*torch.rsqrt((kt*kt).sum(-1,keepdim=True)+1.e-6)
            raw=gt+bias.reshape(heads,dim)
            rate=torch.exp(a_log)[:,None]
            gate=lower*torch.sigmoid(rate*raw) if lower is not None else -rate*torch.nn.functional.softplus(raw)
            state=state*torch.exp(gate)[:,None,:]
            update=(vt-(state*kt[:,None,:]).sum(-1))*torch.sigmoid(beta[0,t].float())[:,None]
            state=state+update[:,:,None]*kt[:,None,:]
            expected[0,t]=(state*qt[:,None,:]).sum(-1)
        desired[slot]=state
    got,_=fused_recurrent_rda_fwd(
        q=q,k=k,v=v,g=g,beta=beta,initial_state=cached,
        cu_seqlens=torch.tensor(starts,dtype=torch.int32,device=device),
        ssm_state_indices=torch.tensor(slots,dtype=torch.int32,device=device),
        row_has_state=torch.tensor(flags,dtype=torch.bool,device=device),
        A_log=a_log,dt_bias=bias,lower_bound=lower,
        use_gate_in_kernel=True,use_beta_sigmoid_in_kernel=True)
    unused=sorted(set(range(cached.shape[0]))-set(slots))
    assert torch.equal(cached[unused],desired[unused])
    torch.testing.assert_close(cached,desired,rtol=1e-4,atol=3e-6)
    torch.testing.assert_close(got,expected,rtol=.01,atol=1.3e-4)
    cases.append(dict(lengths=lengths,initialized=flags,heads=heads,
        output_max_abs=(got.float()-expected.float()).abs().max().item(),
        state_max_abs=(cached-desired).abs().max().item(),untouched_slots_equal=True))
print("SHORT_KERNEL_VALIDATION="+json.dumps(cases))
