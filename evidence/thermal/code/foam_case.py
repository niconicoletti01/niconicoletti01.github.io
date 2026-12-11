"""Build a steady, two-region OpenCFD v2312 case on the archived binary mask."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys

BASE=Path(__file__).resolve().parent
SOURCE=Path(os.environ.get('COOLING_SOURCE', BASE.parent/'source/AI_Data_Center_Cooling_Review'))
sys.path.insert(0,str(SOURCE/'phase3/openfoam'))
from generate import generate, write


def build(root, name, refinement=1, iterations=400, flow_scale=1., pilot=False, pilot_width=240):
    if pilot_width not in (240,480) or (pilot_width!=240 and not pilot):
        raise ValueError('Transverse refinement requires a graded pilot mesh')
    root=Path(root); root.mkdir(parents=True,exist_ok=False)
    generate(root,'parallel' if name=='parallel_unit' else name,refinement)
    mesh=root/'system/blockMeshDict'; topology=root/'system/topoSetDict'
    expected=json.loads((root/'expected_mesh.json').read_text()); n=120*refinement
    if name=='parallel_unit':
        import re
        nx,ny,nz=24*refinement,8*refinement,8*refinement
        block=mesh.read_text().replace(' 60 0)', ' 1 0)').replace(' 60 4)', ' 1 4)')
        mesh.write_text(block.replace(f'({n} {n} {8*refinement})',f'({nx} {ny} {nz})'))
        topology.write_text(re.sub(r'boxes \(.*?\);', 'boxes ((0 .00025 .0005) (.06 .00075 .0035));', topology.read_text(), count=1, flags=re.S))
        expected.update(topology=name,planned_cells=nx*ny*nz,planned_water_cells=nx*ny*nz*3//8,planned_water_volume_m3=.06*.0005*.003,boxes=1)
        flow_scale/=60
    elif pilot:
        mesh.write_text(mesh.read_text().replace(f'({n} {n} {8*refinement}) simpleGrading (1 1 1)', f'(120 {pilot_width} 8) simpleGrading (1 1 ((0.125 0.25 1)(0.75 0.5 1)(0.125 0.25 1)))'))
        expected.update(planned_cells=120*pilot_width*8,planned_water_cells=round(expected['planned_water_volume_m3']/(.0005*(.06/pilot_width)*.00075)))
    expected['planned_copper_cells']=expected['planned_cells']-expected['planned_water_cells']
    expected['status']='GEOMETRY_TARGET'; (root/'expected_mesh.json').write_text(json.dumps(expected,indent=2))
    shutil.copyfile(root/'0/fluid/p',root/'0/solid/p')
    shutil.copyfile(root/'constant/fluid/g', root/'constant/g')
    # The native gravity object is read from the case database, shared by regions.
    for region in ('fluid','solid'):
        t=root/'0'/region/'T'; t.write_text(t.read_text().replace('turbulentTemperatureCoupledBaffleMixed','turbulentTemperatureRadCoupledMixed').replace('Tnbr T;', 'Tnbr T; useImplicit true;'))
        scheme=root/'system'/region/'fvSchemes'
        scheme.write_text(scheme.read_text().replace('default Euler','default steadyState'))
        write(root, f'constant/{region}/radiationProperties','radiation off; radiationModel none;')
        write(root, f'system/{region}/fvSolution', '''solvers {
    p_rgh { solver GAMG; tolerance 1e-8; relTol 0.02; smoother GaussSeidel; }
    U { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-9; relTol 0.03; }
    rho { solver diagonal; }
    "(h|hFinal)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-10; relTol 0.015; }
}
SIMPLE { nNonOrthogonalCorrectors 0; pRefCell 0; pRefValue 100000; momentumPredictor yes; }
relaxationFactors { fields { p_rgh 0.3; } equations { U 0.65; } }''')
    write(root,'system/fvSolution','coupledEnergyField true; SIMPLE { nNonOrthogonalCorrectors 0; }')
    from topologies import Q
    u=root/'0/fluid/U';u.write_text(u.read_text().replace('constant '+str(Q)+';', 'constant '+str(Q*flow_scale)+';'))
    methods=[('inMass','fluid','xmin','sum','phi'),('outMass','fluid','xmax','sum','phi'),('inP','fluid','xmin','areaAverage','p'),('outP','fluid','xmax','areaAverage','p'),('inT','fluid','xmin','weightedAverage','T'),('outT','fluid','xmax','weightedAverage','T'),('hot','solid','heater','max','T')]
    functions=[]
    for key,reg,patch,op,field in methods:
        weight='weightField phi;' if op=='weightedAverage' else ''
        functions.append(f'{key} {{ type surfaceFieldValue; libs (fieldFunctionObjects); region {reg}; regionType patch; name {patch}; operation {op}; {weight} fields ({field}); writeFields false; log false; writeControl timeStep; writeInterval 10; }}')
    write(root,'system/controlDict',f'''application chtMultiRegionSimpleFoam; startFrom latestTime; startTime 0; stopAt endTime; endTime {iterations}; deltaT 1;
writeControl timeStep; writeInterval {min(iterations,100)}; purgeWrite 1; writeFormat binary; writePrecision 12; writeCompression off; timeFormat general; timePrecision 8; runTimeModifiable true;
functions {{ {' '.join(functions)} }}''')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('geometry',choices=['parallel','serpentine','pin_fin','parallel_unit']);p.add_argument('destination',type=Path);p.add_argument('--refine',type=int,choices=[1,2,3,4,8],default=1);p.add_argument('--pilot',action='store_true');p.add_argument('--pilot-width',type=int,choices=[240,480],default=240);p.add_argument('--iterations',type=int,default=400);p.add_argument('--flow-scale',type=float,default=1.);a=p.parse_args();build(a.destination,a.geometry,a.refine,a.iterations,a.flow_scale,a.pilot,a.pilot_width)
