# SwarmLab

[![Tests](https://github.com/8widerstand/swarmLab/actions/workflows/tests.yml/badge.svg)](https://github.com/8widerstand/swarmLab/actions)

A Python simulation framework for cooperative multi-robot mapping.

## 1. Problem

Mapping a large field with several robots is hard to coordinate. Without communication, each robot works alone: robots cover the same areas twice and leave other areas unmapped. This wastes time and energy.

If the robots share information, each one knows which parts of the field are already mapped and can move to the unmapped parts.

Testing this with real robots is expensive, slow and risky, especially with 100 or 1000 robots. SwarmLab simulates a group of robots in the same area. The robots communicate, share what they have mapped, and the results are measured before any real deployment.

## 2. Goals

### Core engine
1. **Movement**: design and implement how a robot moves.
2. **Time and world**: advance the simulation step by step and manage all robots in a shared area.
3. **Communication**: let robots exchange information (mapped areas, positions).
4. **Measurements**: measure mission time, coverage (%) and errors.
5. **Visualisation**: show the simulation, first as a simple Matplotlib animation, then in an interactive graphical interface.

### Experiments built on the engine
1. **Scalability**: how do coverage and communication behave with 10, 100 and 1000 robots?
2. **Soil mapping**: estimate a soil property map from the robots' samples (Gaussian process regression, iSDAsoil Ethiopia data).
3. **Co-design optimisation**: use a genetic algorithm to find the best combination of robot parameters (for example, number of robots, communication range, speed or battery).

## 3. Scope

### In scope
- Simulation of robots, world, communication and measurements in Python.
- Algorithms that are **independent of the hardware**: they only use a `Robot` interface, never the simulation directly.
- Visualisation and an interactive graphical interface.

### Out of scope
- Writing firmware for microcontrollers. Flight control stays in existing firmware (PX4, ArduPilot).
- Running on real hardware in the first version.

## 4. Requirements

| ID | Requirement |
|----|-------------|
| R1 | As a user, I want to set the number of robots and the size of the area, so that I can run different scenarios. |
| R2 | As a user, I want each robot to move in the area with a given velocity, so that it can explore the field. |
| R3 | As a user, I want the simulation to advance in time steps, so that all robots are updated together. |
| R4 | As a user, I want robots within communication range to share the cells they have mapped, so that they do not map the same cells twice. |
| R5 | As a user, I want to see the coverage (%) and the mission time, so that I can evaluate a strategy. |
| R6 | As a user, I want to compare coverage with and without communication, so that I can measure the benefit of communication. |
| R7 | As a user, I want to run the simulation with 10, 100 and 1000 robots, so that I can study scalability. |
| R8 | As a user, I want to watch the simulation in a graphical interface, so that I can understand the robots' behaviour. |
| R9 | As a user, I want to see the estimated map of the area, so that I can judge the quality of the mapping. |
| R10 | As a user, I want robots to choose where to go from what they know, so that communication changes the exploration. |

## 5. Design

The algorithms only depend on the abstract `Robot` interface. A simulated robot and a real drone are two implementations of the same interface, so moving to real hardware means adding one class without changing the rest of the code.

Two simulated behaviours exist: a `SimRobot` moves in a straight line and bounces off the edges, and a `FrontierRobot` heads to the nearest cell it does not know yet.

![SwarmLab class diagram](docs/class-diagram.png)

The diagram shows the simulation engine only; experiments and tools (`experiment`, `performance`, `scenario`, `visualization`) build on it and are not drawn. Its source, [docs/class-diagram.mmd](docs/class-diagram.mmd), is kept up to date with the code; the image is regenerated at each milestone.

## 6. Results

### Communication spreads the map faster

Setup: 20 × 20 cells, comm range 3 cells, speed 1 cell per time unit, dt 0.1, target 80 % knowledge, 5 seeds per configuration, at most 2000 steps (200 time units). *Knowledge* is the mean share of the map known by each robot.

![Mean share of the map known per robot over time, 50 robots, with vs without communication](docs/results/knowledge_over_time.png)

| Robots | Mean time to reach 80 % knowledge, without comms | Mean time to reach 80 % knowledge, with comms |
|---|---|---|
| 10 | not reached in 200 time units (0/5 seeds) | 71.4 time units (5/5 seeds) |
| 50 | not reached in 200 time units (0/5 seeds) | 13.4 time units (5/5 seeds) |
| 100 | not reached in 200 time units (0/5 seeds) | 5.0 time units (5/5 seeds) |

Without communication, each robot knows on average about 47 % of the map after 200 time units (at most 50 % in one run), although together the robots have visited almost every cell. With communication, every run reaches 80 %, and faster as the swarm grows.

Reproduce: `.venv\Scripts\python examples/run_experiment.py` (raw data: [docs/results/experiment.csv](docs/results/experiment.csv)).

### Steering towards unknown cells

In the experiment above, robots move in straight lines and bounce off the edges, whatever they know: communication changes what robots know, but not where they go. A `FrontierRobot` instead heads to the centre of the nearest cell it does not know yet. When a neighbour sends a map that contains this cell, it picks a new target, so communication now changes the robots' paths.

Setup: 20 × 20 cells, 10 robots, speed 1 cell per time unit, dt 0.1, target 80 % knowledge, 5 seeds per configuration, at most 2000 steps (200 time units). Both strategies start from the same positions for a given seed.

![Mean time to reach 80 % knowledge for random and frontier robots, without comms and with comm range 2, 5 and unlimited](docs/results/frontier.png)

| Comms | Mean time to reach 80 % knowledge, random robots | Mean time to reach 80 % knowledge, frontier robots | Time change, frontier vs random |
|---|---|---|---|
| none | not reached in 200 time units (0/5 seeds; final knowledge 0.47) | not reached in 200 time units (0/5 seeds; final knowledge 0.77) | — |
| range 2 | 81.7 time units (5/5 seeds) | 63.1 time units (5/5 seeds) | −23 % |
| range 5 | 60.6 time units (5/5 seeds) | 30.2 time units (5/5 seeds) | −50 % |
| unlimited | 54.5 time units (5/5 seeds) | 24.0 time units (5/5 seeds) | −56 % |

Without communication, neither strategy can reach 80 %: 80 % of the map is 320 cells, but a robot alone travels only 200 cell lengths in 200 time units, so it visits at most about 280 cells (200 × √2 on a diagonal path), less than the 320 needed. Frontier robots still end with a larger share of the map known (0.77 against 0.47), because they head for unknown cells instead of crossing known ones by chance. With communication, frontier robots are faster for every range, and the gain grows with the range, which suggests that the more of the map a robot receives, the better its choice of where to go.

The time step matters: with dt 0.5, robots map a cell and exchange maps only twice per time unit, and frontier robots with comm range 2 took 87.1 time units instead of 63.1 (set `DT = 0.5` and `MAX_STEPS = 400` in `examples/run_frontier.py`). In a separate check (not part of the script, comm range 2 and 5), lowering dt from 0.1 to 0.05 or 0.025 changed the mean times by at most 2.3 time units, so dt 0.1 is used here and in the communication, soil mapping and co-design experiments.

Reproduce: `.venv\Scripts\python examples/run_frontier.py` (raw data: [docs/results/frontier.csv](docs/results/frontier.csv)).

### Scalability

Setup: 50 × 50 cells, comm range 3 cells, speed 1 cell per time unit, dt 1 time unit, 20 steps per run, one seed. Times measured on a laptop, Windows 11, Python 3.14; they depend on the machine.

![Mean time per step and messages delivered per step versus number of robots, log-log scale](docs/results/scalability.png)

| Robots | Mean wall-clock time per step | Real-time factor (simulated time / wall-clock time) | Messages delivered per step |
|---|---|---|---|
| 10 | 0.05 ms | 20 507 | 0.9 |
| 100 | 1.74 ms | 574 | 99 |
| 1000 | 386 ms | 2.6 | 10 724 |

On the log-log plot, messages per step follow a line of slope 2: with 10 times more robots there are 100 times more messages, so the number of messages grows quadratically. Time per step grows even faster from 100 to 1000 robots (×222). The world size is fixed, so density grows with the number of robots. At 1000 robots the simulation is only 2.6 times faster than real time, and the all-pairs communication check is the likely bottleneck.

Reproduce: `.venv\Scripts\python examples/run_scalability.py` (raw data: [docs/results/scalability.csv](docs/results/scalability.csv)).

### Soil mapping with a Gaussian process

Every cell a robot maps becomes a soil sample. Gaussian process regression (scikit-learn, RBF + WhiteKernel kernel) then estimates the soil organic carbon of every cell, in g/kg, with an uncertainty (standard deviation). The map is estimated from the cells known by robot 0.

Setup: 20 × 20 cells, 10 robots, comm range 3 cells, speed 1 cell per time unit, dt 0.1, 20 time units (200 steps), 5 seeds per configuration. Baseline: the error made by guessing the mean of the true map everywhere, without any sample. It is an oracle: a robot cannot know this mean in advance, so it is a strong reference, not "doing nothing".

**Real data: iSDAsoil, Ethiopia.** Soil organic carbon at 0–20 cm depth from [iSDAsoil](https://registry.opendata.aws/isdasoil/) (30 m pixels, CC-BY-4.0, © iSDA), extracted on 14 December 2026 around Holeta (9.06° N, 38.50° E). A window of 60 × 60 pixels (1.8 km × 1.8 km) is averaged into 20 × 20 cells of 90 m. The window contains no missing pixels; cell values range from 13.9 to 21.2 g/kg. The source map is stored as whole numbers on a log scale, so the pixels in this window take only 7 distinct values (12.5 to 23.5 g/kg), which makes the real map step-like.

![True iSDAsoil map near Holeta, map estimated by a Gaussian process from the cells known by robot 0 with communication, and its uncertainty](docs/results/soil_map_isdasoil.png)

| Comms | Mean number of cells known by robot 0 | Mean RMSE of the estimated map | Baseline RMSE |
|---|---|---|---|
| without | 24.4 of 400 | 1.43 g/kg | 1.34 g/kg |
| with | 73.8 of 400 | 1.19 g/kg | 1.34 g/kg |

With communication, the error is 17 % lower, and lower for each of the 5 seeds. Without communication, the estimate is on average slightly worse than the baseline: the few samples come only from robot 0's own path and cover a small part of the area. The real map is much less smooth than the synthetic one, so the estimate only improves where robots have been, as the uncertainty map shows. In an earlier run with cells of 300 m (200 × 200 pixels, not kept in the repository), the field looked almost random from cell to cell and the estimate was barely better than the baseline.

**Synthetic field.** The same pipeline on a smooth synthetic field (three Gaussian bumps, 10 to 38 g/kg) gives a mean RMSE of 3.19 g/kg without and 1.92 g/kg with communication, against a baseline of 4.69 g/kg ([figure](docs/results/soil_map.png)).

Reproduce: `.venv\Scripts\python examples/run_soil_mapping.py` (raw data: [docs/results/soil_mapping_isdasoil.csv](docs/results/soil_mapping_isdasoil.csv), [docs/results/soil_mapping.csv](docs/results/soil_mapping.csv)). The iSDAsoil window is stored in `data/isdasoil_ethiopia_raw.npy`; to extract it again, install `rasterio` and run `.venv\Scripts\python examples/fetch_isdasoil.py`.

### Co-design with a genetic algorithm

With a fixed budget, is it better to buy many robots, longer-range radios, faster robots or bigger batteries? A design has four parameters: a number of robots (2 to 20), a communication range (0 to 8 cells), a speed (1, 2 or 3 cells per time unit) and a battery level (1, 2 or 3). A battery level gives 40 cells of travel; a robot with an empty battery stops, but still exchanges maps. Each robot costs `1 + 0.2 × comm range + 0.5 × (speed² − 1) + 0.3 × (battery − 1)`. The budget is 20, and the goal is to reach 80 % knowledge as fast as possible. A hand-written genetic algorithm (tournament selection, crossover, ±1 mutation, elitism) searches for the best design; an exhaustive search over all 408 designs within the budget checks its answer.

Setup: 20 × 20 cells, dt 0.1. The fitness of a design is its mean time to reach 80 % knowledge over 20 seeds (a seed that does not reach it counts as 200 time units). GA: 12 designs per generation, 30 generations, mutation rate 0.6, 10 runs with different seeds.

![Mean time to reach 80 % knowledge for the best design at each battery level: no design with battery 1 reaches it, 11 robots with battery 2 take 86.0 time units and reach it for 18 of 20 seeds, 9 robots with battery 3 take 78.7 and reach it for all 20 seeds](docs/results/codesign.png)

| Method | Best design found | Mean time to reach 80 % knowledge (mean over 20 seeds) | Designs evaluated per run |
|---|---|---|---|
| Exhaustive search | 9 robots, comm range 3, speed 1, battery 3 (cost 19.8) | 78.7 time units | 408 |
| Genetic algorithm, 10 runs | the same design in all 10 runs | 78.7 time units | 94.8 on average |

**The battery decides which designs work.** None of the 160 designs with battery 1 reaches 80 % for any seed. With battery 2, a robot with speed 1 stops after about 80 time units, close to the time the swarm needs, so even the best design (11 robots, comm range 2) fails for 2 of 20 seeds. Only 10 designs reach 80 % for all 20 seeds, and all of them have battery 3 and speed 1.

**Speed does not pay off here.** A faster robot does not travel further on the same battery, but it costs more, so fewer robots are affordable: the best design with speed 2 reaches 80 % for only 7 of 20 seeds, and no design with speed 3 ever does. This depends on the chosen prices and battery sizes.

![Share of the map known per robot over 120 time units, mean over 20 seeds, for the best design at each battery level, with the 80 % target; the curves of batteries 1 and 2 become flat when the batteries are empty, after about 40 and 80 time units](docs/results/codesign_swarms.png)

Several designs are about equally good: 8 robots with comm range 4 (80.1 time units) and 10 robots with comm range 2 (80.4), both with speed 1 and battery 3, are less than 2 time units slower than the best one, which is less than two standard errors of the difference. The number of seeds matters: over 3 seeds, the best design was 10 robots with comm range 3 and battery 2 (72.4 time units), but over 20 seeds it fails 3 times (90.0).

Reproduce: `.venv\Scripts\python examples/run_codesign.py` (every design within the budget: [docs/results/codesign.csv](docs/results/codesign.csv)).

## 7. Workflow

Setup (once):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install -e .
```

Run the tests, the demo and the experiments:

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python examples/demo_animation.py
.venv\Scripts\python examples/run_experiment.py
.venv\Scripts\python examples/run_frontier.py
.venv\Scripts\python examples/run_scalability.py
.venv\Scripts\python examples/run_soil_mapping.py
.venv\Scripts\python examples/run_codesign.py
```

The experiment scripts write to `results/` (ignored by git); copy the figures and CSVs to `docs/results/` to update this README.

## License

MIT, see [LICENSE](LICENSE).
