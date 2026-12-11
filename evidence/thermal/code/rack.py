"""Reduced order virtual rack, no hardware validation."""
import numpy as np
from dataclasses import dataclass
@dataclass
class Rack:
    factors: np.ndarray
    resistance: np.ndarray
    counts=(18,36,18); chip_capacity=220.; loop_capacity=200000.; dt=2.; tlimit=85.; pump_w=400.; fan_w=2400.; ua=15000.
    def transition(self,state,power,ambient,pump,fan):
        chip=np.asarray(state[:3]); supply=state[3]; flow=pump
        if flow < self.factors[0]-1e-10 or flow > self.factors[-1]+1e-10: raise ValueError('flow outside calibration')
        r=np.interp(flow,self.factors,self.resistance); equilibrium=supply+power*r
        newchip=equilibrium+(chip-equilibrium)*np.exp(-self.dt/(r*self.chip_capacity))
        q=float(np.dot(self.counts,power-(newchip-chip)*self.chip_capacity/self.dt))
        pp=self.pump_w*pump**3; fp=self.fan_w*fan**3; ua=self.ua*(.20+.80*fan**.8)
        teq=ambient+(q+pp)/ua; su=teq+(supply-teq)*np.exp(-self.dt*ua/self.loop_capacity)
        return np.r_[newchip,su],pp+fp

def profile(t,scenario):
    base=750+320*np.sin(t/160)**2+300*(np.sin(t/53)>0)+100*(np.sin(t/17)>0)
    if scenario=='stress': base+=200*(t>450)*(t<900)
    ambient=26+5*np.sin(t/600)**2+(4 if scenario=='stress' else 0)
    return np.clip(base*np.array([1.13,1.,.87]),200,1650),ambient

def run(rack,controller,scenario='nominal',seconds=1200):
    state=np.array([50.,50.,50.,33.]); prev=np.array([1.,1.]); integ=0.; records=[]
    for t in np.arange(0,seconds,rack.dt):
        p,amb=profile(t,scenario)
        if controller=='constant': u=np.array([1.,1.])
        elif controller=='feedback':
            e=max(state[:3])-74; integ=float(np.clip(integ+e*rack.dt,-800,800));u=np.array([np.clip(.77+.018*e+.00025*integ,.5,1.2),np.clip(.72+.055*(state[3]-38),.35,1.)])
        elif controller=='predictive':
            candidates=np.array([(a,b) for a in [.5,.65,.8,1.,1.2] for b in [.35,.5,.7,.85,1.]])
            states=np.tile(state,(len(candidates),1)); pumps,fans=candidates.T
            r=np.interp(pumps,rack.factors,rack.resistance); pp=rack.pump_w*pumps**3; fp=rack.fan_w*fans**3; ua=rack.ua*(.2+.8*fans**.8); peak=states[:,:3].max(axis=1)
            for _ in range(20):
                eq=states[:,3,None]+p[None,:]*r[:,None]; ch=eq+(states[:,:3]-eq)*np.exp(-rack.dt/(r[:,None]*rack.chip_capacity)); q=(p[None,:]-(ch-states[:,:3])*rack.chip_capacity/rack.dt)@np.array(rack.counts); teq=amb+(q+pp)/ua; su=teq+(states[:,3]-teq)*np.exp(-rack.dt*ua/rack.loop_capacity);states=np.column_stack([ch,su]); peak=np.maximum(peak,ch.max(axis=1))
            cost=pp+fp+5000*np.maximum(peak-79,0)**2+150*np.sum((candidates-prev)**2,axis=1);u=candidates[np.argmin(cost)]
        else: raise ValueError(controller)
        state,watts=rack.transition(state,p,amb,*u);prev=u
        records.append([t+rack.dt,*state,*u,watts,float(p@np.array(rack.counts)),amb])
    return np.array(records)
