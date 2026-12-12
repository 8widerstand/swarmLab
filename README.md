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
3. **Co-design optimisation**: use a genetic algorithm to find the best combination of robot parameters (for example, number of robots, sensor range or communication range).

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

## 5. Design

The algorithms only depend on the abstract `Robot` interface. A simulated robot and a real drone are two implementations of the same interface, so moving to real hardware means adding one class without changing the rest of the code.

![SwarmLab class diagram](docs/class-diagram.png)

The diagram shows the simulation engine only; experiments and tools (`experiment`, `performance`, `scenario`, `visualization`) build on it and are not drawn. Its source, [docs/class-diagram.mmd](docs/class-diagram.mmd), is kept up to date with the code; the image is regenerated at each milestone.

## 6. Results

### Communication spreads the map faster

Setup: 20 × 20 cells, comm range 3 cells, speed 1 cell per time unit, dt 0.5, target 80 % knowledge, 5 seeds per configuration, at most 400 steps (200 time units). *Knowledge* is the mean share of the map known by each robot.

![Mean share of the map known per robot over time, 50 robots, with vs without communication](docs/results/knowledge_over_time.png)

| Robots | Mean time to reach 80 % knowledge, without comms | Mean time to reach 80 % knowledge, with comms |
|---|---|---|
| 10 | not reached in 200 time units (0/5 seeds) | 79.4 time units (5/5 seeds) |
| 50 | not reached in 200 time units (0/5 seeds) | 18.4 time units (5/5 seeds) |
| 100 | not reached in 200 time units (0/5 seeds) | 7.8 time units (5/5 seeds) |

Without communication, robots know on average at most 45 % of the map after 200 time units, although together the robots have visited almost every cell. With communication, every run reaches 80 %, and faster as the swarm grows.

Reproduce: `.venv\Scripts\python examples/run_experiment.py` (raw data: [docs/results/experiment.csv](docs/results/experiment.csv)).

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

Each cell holds a hidden soil value in g/kg (between 10 and 38 g/kg over the 5 seeds). Every cell a robot maps becomes a sample. Gaussian process regression (scikit-learn, RBF + WhiteKernel kernel) then estimates the value of every cell, with an uncertainty (standard deviation). The field is synthetic, so the estimate can be compared with the truth; real iSDAsoil Ethiopia data is the next step.

Setup: 20 × 20 cells, 10 robots, comm range 3 cells, speed 1 cell per time unit, 20 time units, 5 seeds per configuration. The map is estimated from the cells known by robot 0.

![True soil map, map estimated by a Gaussian process from the cells known by robot 0 with communication, and its uncertainty](docs/results/soil_map.png)

| Comms | Mean number of cells known by robot 0 | Mean RMSE of the estimated map |
|---|---|---|
| without | 21.2 of 400 | 3.35 g/kg |
| with | 68.4 of 400 | 1.94 g/kg |

With communication, robot 0 knows about 3 times more cells and the error is 42 % lower. For each of the 5 seeds, the error is lower with communication. The error depends strongly on where the robots went: with communication it ranges from 0.23 g/kg (seed 1) to 3.43 g/kg (seed 3). The uncertainty map shows where the estimate cannot be trusted: far from the samples.

Reproduce: `.venv\Scripts\python examples/run_soil_mapping.py` (raw data: [docs/results/soil_mapping.csv](docs/results/soil_mapping.csv)).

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
.venv\Scripts\python examples/run_scalability.py
.venv\Scripts\python examples/run_soil_mapping.py
```

The experiment scripts write to `results/` (ignored by git); copy the figures and CSVs to `docs/results/` to update this README.

## License

MIT, see [LICENSE](LICENSE).
