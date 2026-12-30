# Nicolò Nicoletti · Engineering portfolio

The live portfolio is served by [GitHub Pages](https://niconicoletti01.github.io/). This repository contains a static English-language site with ten engineering case studies, one interdisciplinary review, original workstation photographs, CAD and simulation outputs, and figures based on reported measurements.

## Project index

- [Robotic laser marking](projects/supsi-robotic-laser.html) — physical SUPSI thesis demonstrator, contact-based card pickup and a preliminary marking trial.
- [Adaptive robotic assembly](projects/ai-adaptive-assembly.html) — measured OpenUSD geometry, bounded residual PPO, CPU and CUDA software checks, and ROS 2 transport. Native PhysX insertion trials are pending.
- [Beyond Biological Mortality](projects/beyond-biological-mortality.html) — a critical review of personal simulation, neural interfaces and humanoid robotics. [Read the review (PDF)](research/Beyond_Biological_Mortality.pdf).
- [ABB deburring cell](projects/abb-deburring.html) — RobotStudio team project covering tool changes, virtual I/O, cycle timing and drive energy.
- [Dual-arm precision assembly](projects/eth-precision-assembly.html) — independent design assessment, fixture datums, offline motion checks and inspection planning.
- [STM32 greenhouse](projects/stm32-greenhouse.html) — physical sensors, relay control, BLE and mobile integration.
- [Suspension rocker](projects/abaqus-suspension-rocker.html) — static finite-element modelling and topology optimisation.
- [Urban wind loads](projects/urban-wind-cfd.html) — four STAR-CCM+ flow directions and their resulting forces and centres of pressure.
- [Robot motion and tracking](projects/matlab-robot-motion.html) — MATLAB joint-space planning and differential-drive tracking.
- [Production and material flow](projects/production-material-flow.html) — academic methods study of stock issue rules and ERP/MRP.

## Maintain the site

Edit the HTML directly. The homepage and all project pages use the shared site.css stylesheet. The small site.js script filters the project index. The homepage still lists every project with JavaScript disabled. All images and fonts are served by the same origin. Font licences are in assets/fonts.

The public evidence directory contains numerical data referenced by the Franka case. Case-study captions identify original photographs, numerical results and explanatory drawings. Preserve the distinctions between individual work, team work, physical trials, simulations and specified targets.

To preview locally, run `python3 -m http.server 8000 --bind 127.0.0.1` from the repository root and open http://127.0.0.1:8000/. GitHub Pages serves the root of the main branch.
