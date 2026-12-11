"""Counterflow CDU and a frozen, fault-blind controller challenge on synthetic profiles."""
import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'source/AI_Data_Center_Cooling_Review'
sys.path.insert(0, str(SOURCE))
from src.network import ACTIONS, CDEV, CF, CL, COUNTS, Network, Q0, WEIGHTS, profile

CP = 4178.0
RHO = 994.0
FULL = int(np.flatnonzero(np.all(ACTIONS == [1, 1], axis=1))[0])
FIXED = int(np.flatnonzero(np.all(ACTIONS == [.7, .3], axis=1))[0])
MAX_ACTION = len(ACTIONS) - 1


def exchanger(c_secondary, c_primary, ua):
    """Return epsilon*Cmin [W/K] for a counterflow exchanger, including Cr=1."""
    c_secondary = np.asarray(c_secondary, dtype=float)
    if np.any(c_secondary <= 0) or c_primary <= 0 or ua <= 0:
        raise ValueError('Heat-capacity rates and UA must be positive')
    low = np.minimum(c_secondary, c_primary)
    ratio = low / np.maximum(c_secondary, c_primary)
    ntu = ua / low
    numerator = -np.expm1(-ntu * (1 - ratio))
    denominator = 1 - ratio + ratio * numerator
    epsilon = np.divide(numerator, denominator, out=np.array(ntu / (1 + ntu)), where=denominator > 1e-10)
    return epsilon * low


@dataclass(frozen=True)
class Plant:
    ua: float = 30000.0
    primary_kg_s: float = 3.0
    pump_eff: float = .65


def hydraulic_map(network, plant, derate, obstruction):
    f, _, original_pump = network.hydraulics(ACTIONS[:, 0], derate, obstruction)
    capacity = (f @ WEIGHTS) * Q0 * RHO * CP
    ua_eff = exchanger(capacity, plant.primary_kg_s * CP, plant.ua)
    resist = np.interp(f, network.factors, network.resistance) + network.margin_K / 1500
    domain_ok = (f.min(axis=1) >= network.factors[0]) & (f.max(axis=1) <= network.factors[-1])
    return np.column_stack((resist, capacity, ua_eff, original_pump * .65 / plant.pump_eff, domain_ok))


def step(x, powers, ambient, fan, hydraulic, dt):
    x, hydraulic = np.atleast_2d(x), np.atleast_2d(hydraulic)
    r = hydraulic[:, :3]
    capacity, ua_eff, pump = hydraulic[:, 3:6].T
    hot_return, primary_cold = x[:, 3], x[:, 4]
    hx = ua_eff * (hot_return - primary_cold)
    secondary_supply = hot_return - hx / capacity
    target = secondary_supply[:, None] + powers * r
    chips = target + (x[:, :3] - target) * np.exp(-dt / (r * CDEV))
    transferred = (powers - (chips - x[:, :3]) * CDEV / dt) @ COUNTS
    rejection = 20000 * (.15 + .85 * np.asarray(fan)**.8) * (primary_cold - ambient)
    new = np.column_stack((chips, hot_return + dt * (transferred + pump - hx) / CL,
                           primary_cold + dt * (hx + 200 - rejection) / CF))
    return new, pump + 200 + 2400 * np.asarray(fan)**3, rejection, secondary_supply


def read_network():
    d = json.loads((SOURCE/'results_v2/design_summary.json').read_text())
    with (SOURCE/'results_v2/selected_flow.csv').open() as f:
        rows = list(csv.DictReader(f))
    return Network(np.array([float(a['flow_factor']) for a in rows]),
                   np.array([float(a['R_peak_K_W']) for a in rows]), d['fine']['dp_Pa'],
                   max(1., d['delta_mesh_C'] + d['surrogate_max_error_C']))


def prediction(measured, power, ambient, prev, nominal):
    x = np.broadcast_to(measured, (len(ACTIONS), 5)).copy()
    peak = x[:, :3].max(axis=1)
    for _ in range(30):
        x, watts, _, _ = step(x, power, ambient, ACTIONS[:, 1], nominal, 2.)
        peak = np.maximum(peak, x[:, :3].max(axis=1))
    feasible = (peak <= 82.) & (nominal[:, 6] > 0)
    if not np.any(feasible):return MAX_ACTION
    score = watts + 60 * ((ACTIONS - ACTIONS[prev])**2).sum(axis=1)
    return int(np.argmin(np.where(feasible, score, np.inf)))


def policy_action(model, measured, supply, power, ambient):
    import torch
    state = measured.copy();state[3] = supply
    inputs = np.r_[(state-40)/30, power/1500, (ambient-25)/15, 1., 1/3]
    with torch.no_grad():
        dist, _ = model(torch.tensor(inputs, dtype=torch.float32))
        return int(dist.probs.argmax().item())


def flow_guard(ratio, temperature, supply, latched):
    # Design thresholds are fixed across all hold-outs. The ratio compares a measured
    # minimum branch flow with the commissioned healthy flow at the previous command.
    if ratio < .85:latched=True
    elif ratio > .93:latched=False
    if latched or temperature+4 > 78 or supply > 40:
        return MAX_ACTION, latched
    return FIXED, latched


def scenario_inputs(seed, scenario):
    times = np.arange(0, 1200, 2.)
    p, amb, der, obs, bias = profile(times, 'nominal', seed)
    if scenario != 'nominal':
        p = profile(times, 'load_step', seed)[0];amb = amb + 9.
        fault = (times >= 400) & (times < 820)
        der[fault] = .72; obs[fault] = 3.; bias[fault] = -4.
    if scenario=='guard_holdout':
        rng=np.random.default_rng(seed+50000)
        start=int(rng.integers(340,461));duration=int(rng.integers(330,478));fault=(times>=start)&(times<start+duration)
        amb=profile(times,'nominal',seed)[1]+rng.uniform(7.,11.)
        der=np.where(fault,rng.uniform(.65,.78),1.);obs=np.where(fault,rng.uniform(2.4,3.8),1.);bias=np.where(fault,-rng.uniform(2.,4.),0.)
    return p, amb, der, obs, bias


def simulate(network, model, controller, seed, scenario, dt=2.):
    if dt not in (.5, 1., 2.):raise ValueError('dt must subdivide the held 2 s workload samples')
    plant = Plant(22500., 2.4, .5) if scenario in ('combined_degraded','guard_holdout') else Plant()
    normal = hydraulic_map(network, Plant(), 1., 1.)
    ps, ambs, ds, obs, biases = scenario_inputs(seed, scenario)
    keys=set(zip(ds,obs));maps={k:hydraulic_map(network,plant,*k) for k in keys}
    flow_maps={k:network.hydraulics(ACTIONS[:,0],*k)[0].min(axis=1) for k in keys};latched=False
    x = np.array([50., 50., 50., 33., 30.]); action=FULL; supply=31.
    peak=0.; energy=0.; recovery_energy=0.; over=0.; outside=0.; max_closure=0.; overrides=0.
    for i in range(round(2100/dt)):
        t=i*dt; j=int(t//2); recovery=t>=1200
        if recovery:
            power, ambient, key, bias=np.full(3,900.),26.,(1.,1.),0.;action=FULL
        else:
            power,ambient,key,bias=ps[j],ambs[j],(ds[j],obs[j]),biases[j]
            measured=x.copy();measured[:3]+=bias
            if i%round(10/dt)==0:
                if controller=='fixed':action=FIXED
                elif controller=='fixed_full':action=FULL
                elif controller=='fixed_max':action=MAX_ACTION
                elif controller=='flow_guard':
                    ratio=flow_maps[key][action]/flow_maps[(1.,1.)][action]
                    action,latched=flow_guard(ratio,measured[:3].max(),supply,latched)
                elif controller=='MPC':action=prediction(measured,power,ambient,action,normal)
                else:action=policy_action(model,measured,supply,power,ambient)
            if controller not in ('fixed','fixed_full','fixed_max','flow_guard') and measured[:3].max()>82:
                action=MAX_ACTION;overrides+=dt
        hyd=maps[key][action];new,w,rejection,sup=step(x,power,ambient,ACTIONS[action,1],hyd,dt)
        new=new[0];load=float(power@COUNTS)
        balance=network.stored(new)-network.stored(x)-dt*(load+hyd[5]+200-rejection[0]);max_closure=max(max_closure,abs(balance))
        x=new;supply=sup[0];now=float(x[:3].max());peak=max(peak,now);over+=dt*(now>85);outside+=dt*(hyd[6]==0)
        if recovery:recovery_energy+=float(w[0])*dt/3.6e6
        else:energy+=float(w[0])*dt/3.6e6
    return dict(controller=controller,scenario=scenario,seed=seed,dt_s=dt,peak_copper_C=peak,time_above_85_s=over,outside_flow_table_s=outside,
                supervisor_active_s=overrides,workload_kWh=energy,recovery_kWh=recovery_energy,total_kWh=energy+recovery_energy,
                final_stored_kWh=network.stored(x)/3.6e6,max_step_closure_J=max_closure)


def main():
    parser=argparse.ArgumentParser(description=__doc__);modes=parser.add_mutually_exclusive_group()
    modes.add_argument('--guard-only',action='store_true');modes.add_argument('--max-reference-only',action='store_true');args=parser.parse_args()
    if args.guard_only or args.max_reference_only:
        controllers=('fixed_max',) if args.max_reference_only else ('fixed','fixed_full','MPC','flow_guard')
        name='guard_max_reference.csv' if args.max_reference_only else 'guard_holdout.csv'
        network=read_network();rows=[simulate(network,None,c,seed,'guard_holdout') for seed in [2401,2411,2423,2437,2459,2473] for c in controllers]
        with (HERE/'evidence'/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
        print('Completed',len(rows),'unseen fault and ambient combinations / controllers');return
    import torch
    from ppo_study import Agent
    network=read_network(); models={}
    for seed in [11,22,33]:
        m=Agent();m.load_state_dict(torch.load(SOURCE/f'results_v2/ppo_seed{seed}.pt',map_location='cpu',weights_only=True));m.eval();models[f'PPO_{seed}']=m
    rows=[]
    for scenario in ['nominal','combined','combined_degraded']:
        for seed in [1601,1603,1613]:
            for ctrl in ['fixed','MPC',*models]:rows.append(simulate(network,models.get(ctrl),ctrl,seed,scenario))
    time_check=[simulate(network,None,'fixed',1601,'combined_degraded',dt) for dt in [2.,1.,.5]]
    for name,data in [('fault_challenge',rows),('rack_timestep',time_check)]:
        with (HERE/'evidence'/f'{name}.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
    print(f'{len(rows)} controller cases and {len(time_check)} timestep runs; largest balance error {max(r["max_step_closure_J"] for r in rows):.3g} J')

if __name__=='__main__':main()
