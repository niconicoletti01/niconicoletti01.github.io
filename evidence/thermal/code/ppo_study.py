"""CPU categorical PPO on the virtual thermal network, not hardware control.
Independent training seeds and held-out workload seeds. Discrete actions; a
supervisory action override is part of the simulated environment.
"""
from pathlib import Path
import csv,json,time
import numpy as np
import torch
from torch import nn
from torch.distributions import Categorical
from src.network import Network,ACTIONS,COUNTS,DT,profile,LIMIT
from design_study import write
O=Path(__file__).parent/'results_v2';torch.set_num_threads(1)
SCENARIOS=['nominal','load_step','heatwave','pump_derate','obstruction','sensor_bias']
class Agent(nn.Module):
    def __init__(self):
        super().__init__();self.body=nn.Sequential(nn.Linear(11,64),nn.Tanh(),nn.Linear(64,64),nn.Tanh());self.actor=nn.Linear(64,len(ACTIONS));self.critic=nn.Linear(64,1)
    def forward(self,x):
        h=self.body(x);return Categorical(logits=self.actor(h)),self.critic(h).squeeze(-1)
class Batch:
    def __init__(self,net,scenarios,seeds):
        self.net=net;self.n=len(seeds);self.t=0;self.x=np.tile([50.,50.,50.,33.,30.],(self.n,1)); self.start=net.stored(self.x);t=np.arange(0,1200,DT)
        self.p,self.amb,self.der,self.obs,self.bias=[np.stack(a,axis=1) for a in zip(*(profile(t,s,seed) for s,seed in zip(scenarios,seeds)))];self.cache={key:net.hydraulics(ACTIONS[:,0],*key) for key in [(1.,1.),(.72,1.),(1.,3.)]};self.data=[]
    def observation(self):
        i=min(self.t,len(self.p)-1);x=self.x.copy();x[:,:3]+=self.bias[i,:,None]
        return torch.tensor(np.column_stack([(x-40)/30,self.p[i]/1500,(self.amb[i]-25)/15,self.der[i],self.obs[i]/3]),dtype=torch.float32)
    def step(self,action):
        act=np.asarray(action).copy();energy=np.zeros(self.n);peak=np.zeros(self.n);viol=np.zeros(self.n);outside=np.zeros(self.n);closure=np.zeros(self.n);overrides=np.zeros(self.n)
        for _ in range(5):
            i=self.t;ap=act.copy();alert=(self.x[:,:3]+self.bias[i,:,None]).max(axis=1)>82;ap[alert]=len(ACTIONS)-1;overrides+=alert
            fs=np.empty((self.n,3));heads=np.empty(self.n);pps=np.empty(self.n)
            for key,hyd in self.cache.items():
                k=(self.der[i]==key[0])&(self.obs[i]==key[1]);fs[k]=hyd[0][ap[k]];heads[k]=hyd[1][ap[k]];pps[k]=hyd[2][ap[k]]
            bad=(fs.min(axis=1)<self.net.factors[0])|(fs.max(axis=1)>self.net.factors[-1]);outside+=bad*DT
            # network.step accepts per-device power arrays; ambient vector as usual.
            new,aux,rej=self.net.step(self.x,self.p[i],self.amb[i],ACTIONS[ap,1],(fs,heads,pps));closure=np.maximum(closure,abs(self.net.stored(new)-self.net.stored(self.x)-DT*(self.p[i]@COUNTS+pps+200-rej)));self.x=new;now=new[:,:3].max(axis=1);peak=np.maximum(peak,now);viol+=(now>85)*DT;energy+=aux*DT/3.6e6;self.t+=1
        self.data.append((energy,peak,viol,outside,closure,overrides))
        reward=-energy*360-0.18*np.maximum(peak-79,0)**2-2*viol-2*outside
        return torch.tensor(reward,dtype=torch.float32)

def train(net,seed,updates=15,n=8):
    torch.manual_seed(seed); rng=np.random.default_rng(seed);a=Agent();opt=torch.optim.Adam(a.parameters(),lr=3e-4);logs=[]
    for upd in range(updates):
        env=Batch(net,rng.choice(SCENARIOS,n),rng.integers(10000,10000000,n));obs=[];acts=[];lps=[];vals=[];rews=[]
        for t in range(120):
            x=env.observation()
            with torch.no_grad():dist,v=a(x);ac=dist.sample();lp=dist.log_prob(ac)
            obs.append(x);acts.append(ac);lps.append(lp);vals.append(v);rews.append(env.step(ac.numpy()))
        val=torch.stack(vals);rew=torch.stack(rews);adv=torch.zeros_like(rew);g=torch.zeros(n)
        for t in reversed(range(120)):
            nextv=val[t+1] if t<119 else torch.zeros(n);g=rew[t]+.99*nextv-val[t]+.99*.95*g;adv[t]=g
        ret=(adv+val).flatten();adv=adv.flatten();adv=(adv-adv.mean())/(adv.std()+1e-8);obs=torch.cat(obs);acts=torch.cat(acts);lps=torch.cat(lps)
        for epoch in range(4):
            for idx in torch.randperm(len(obs)).split(128):
                dist,v=a(obs[idx]);ratio=(dist.log_prob(acts[idx])-lps[idx]).exp(); loss=-torch.minimum(ratio*adv[idx],ratio.clamp(.8,1.2)*adv[idx]).mean()+.5*(v-ret[idx]).square().mean()-.01*dist.entropy().mean();opt.zero_grad();loss.backward();nn.utils.clip_grad_norm_(a.parameters(),.5);opt.step()
        logs.append(dict(seed=seed,update=upd+1,transitions=(upd+1)*n*120,mean_reward=float(rew.mean()),training_peak_C=float(np.array([d[1] for d in env.data]).max()),training_violation_s=float(np.array([d[2] for d in env.data]).sum())));print('PPO',logs[-1],flush=True)
    torch.save(a.state_dict(),O/f'ppo_seed{seed}.pt');return a,logs

def evaluate(net,a,seed):
    scenarios=[s for k in [202,303,404] for s in SCENARIOS];seeds=[k for k in [202,303,404] for s in SCENARIOS];env=Batch(net,scenarios,seeds)
    with torch.no_grad():
        for _ in range(120):dist,_=a(env.observation());env.step(dist.probs.argmax(dim=-1).numpy())
    es,ps,vs,os,cs,ovs=map(np.array,zip(*env.data));storage=(net.stored(env.x)-env.start)/3.6e6
    return [dict(training_seed=seed,workload_seed=k,scenario=s,peak_C=float(ps[:,i].max()),violation_s=float(vs[:,i].sum()),out_of_domain_s=float(os[:,i].sum()),aux_kWh=float(es[:,i].sum()),storage_delta_kWh=float(storage[i]),max_balance_error_J=float(cs[:,i].max()),supervisor_overrides=int(ovs[:,i].sum())) for i,(k,s) in enumerate(zip(seeds,scenarios))]

def main():
    d=json.loads((O/'design_summary.json').read_text()); f=list(csv.DictReader((O/'selected_flow.csv').open())); net=Network(np.array([float(a['flow_factor']) for a in f]),np.array([float(a['R_peak_K_W']) for a in f]),d['fine']['dp_Pa'],max(1.,d['delta_mesh_C']+d['surrogate_max_error_C']));logs=[];rows=[];start=time.time()
    for seed in [11,22,33]:
        a,log=train(net,seed);logs+=log;rows+=evaluate(net,a,seed);write('ppo_training.csv',logs);write('ppo_holdout.csv',rows)
    (O/'ppo_summary.json').write_text(json.dumps(dict(torch=torch.__version__,seeds=[11,22,33],transitions=len(logs)*8*120,holdout_runs=len(rows),feasible_runs=sum(r['violation_s']==0 and r['out_of_domain_s']==0 for r in rows),runtime_s=time.time()-start),indent=2))
if __name__=='__main__':main()
