"""Unequal-ratio Richardson estimate on the three genuine OpenFOAM unit-cell grids."""
import json
from math import tanh,pi
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
HERE=Path(__file__).resolve().parent


def estimate(levels, measurements):
    h=1/np.asarray(levels,dtype=float);coarse,medium,fine=measurements
    d32=coarse-medium; d21=medium-fine
    if d21*d32<=0:return {'status':'nonmonotone sequence'}
    observed=d32/d21
    def residual(p):return (h[0]**p-h[1]**p)/(h[1]**p-h[2]**p)-observed
    if residual(.001)*residual(10)>0:return {'status':'no positive identifiable order in range'}
    p=brentq(residual,.001,10.);correction=(fine-medium)/((h[1]/h[2])**p-1)
    return dict(observed_order=p,richardson_limit=fine+correction,absolute_fine_GCI=1.25*abs(correction),fine_value=fine,status='three-grid estimate')


def duct(width,flow):
    height=.003; mu=.000719; length=.06;shape=1-192*(width/height)/pi**5*sum(tanh(k*pi*height/(2*width))/k**5 for k in range(1,151,2))
    return 12*mu*length*flow/(60*height*width**3*shape)


if __name__=='__main__':
    out=HERE/'evidence';v=[json.loads((out/f'cfd/unit{k}/summary.json').read_text()) for k in (2,3,4)]
    if not all(row['numerical_checks_pass'] for row in v):raise ValueError('Unit-cell numerical checks failed')
    result={field:estimate([2,3,4],[s[field] for s in v]) for field in ('dp_Pa','peak_heater_C')}
    q=1500/(994*4178*10);result['fully_developed_tolerance_Pa']={str(w):duct(w/1000,q) for w in [.45,.5,.55]}
    result['Q_plate_m3_s']=q;data=out/'uniform_grid_estimates.json';data.write_text(json.dumps(result,indent=2));print(data.read_text())
