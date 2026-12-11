# AI Data Center Liquid Cooling & Thermal Optimization — public evidence

[Project page](../../projects/ai-data-center-cooling.html)

This is the lightweight public selection from the computational project, not the complete reviewed archive. The full local repository additionally includes the original source tree, native OpenFOAM cases and logs, three-dimensional solution fields, trained PPO checkpoints, benchmark tables and the edited technical report.

## Included files

- [CAD: parallel](cad/parallel.scad), [serpentine](cad/serpentine.scad), [pin-fin](cad/pin_fin.scad): compact equivalent editable OpenSCAD bodies reconstructed from the archived 0.5 mm CAD spans. Dimensions in mm; ideal slot headers, no manufactured assembly.
- [OpenFOAM case setup](code/foam_case.py): selected reviewed source, originally `reviewed/foam_case.py`. Depends on the original project generator; it is not a standalone simulation package.
- [Grid convergence](code/grid_study.py): selected reviewed Richardson / GCI script, originally `reviewed/grid_study.py`. Three unit-grid summary inputs are included alongside it, sufficient for this calculation with NumPy and SciPy.
- [Original reduced rack](code/rack.py): original historical source, `source/AI_Data_Center_Cooling_Review/src/rack.py`; not the final revised CDU or fault-guard model.
- [Reviewed CDU, fault-aware challenge and MPC](code/rack_extension.py): original reviewed `reviewed/rack_extension.py`.
- [PPO training and evaluation](code/ppo_study.py): original `source/AI_Data_Center_Cooling_Review/ppo_study.py`. Both controller scripts depend on the complete project's network and data files.
- [CFD summary](cfd-summary.csv): selected numerical columns transcribed from the actual archived OpenFOAM summary records; flagged cases are diagnostic.
- [Axial heater profiles](axial-heater-profiles.csv): resampled actual heater maxima, rounded to 0.01 °C at 2 mm intervals.
- [Published thermometry](literature-thermometry.csv) and [hydraulics](literature-hydraulics.csv): archived experimental comparison data for a separate copper coupon. Primary reference: [Qu and Mudawar](https://engineering.purdue.edu/mudawar/files/articles-all/2002/2002_1.pdf).
- [Controller comparison](controller-comparison.csv): numerical results shown in the reviewed report.

The public SVG figures use the archived data, with downsampling for the thermal-field image. All results relate to a conceptual engineering model. The project is AI-assisted and does not claim fabrication, direct experimental validation of the proposed plates, or operating data from a commercial data centre.
