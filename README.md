# SwarmLab

[![Continuous integration tests](https://github.com/8widerstand/swarmLab/actions/workflows/tests.yml/badge.svg)](https://github.com/8widerstand/swarmLab/actions)

A Python simulation framework for cooperative multi-robot mapping: robots explore a field, share what they have mapped, and the framework measures how well the team works.

**Main results**

- **Communication**: 50 robots that share their maps know 80 % of the field after 13.4 time units on average; without communication, they do not reach it in 200 ([more](#communication-spreads-the-map-faster)).
- **Bad radio link**: with 90 % of the messages lost, 50 robots still reach 80 %, but need 44 % more time ([more](#losing-messages)).
- **Scalability**: 1000 robots run at about real-time speed on a laptop over 100 steps of 1 time unit each; the other results use steps of 0.1 ([more](#scalability)).
- **Co-design**: a hand-written genetic algorithm finds the best of 408 designs in 10 of 10 runs, with about 95 evaluations per run ([more](#co-design-with-a-genetic-algorithm)).

## 1. Problem

Mapping a large field with several robots is hard to coordinate. Without communication, each robot works alone: robots cover the same areas twice and leave other areas unmapped. This wastes time and energy.

If the robots share information, each one knows which parts of the field are already mapped and can move to the unmapped parts.

Testing this with real robots is expensive, slow and risky, especially with 100 or 1000 robots. SwarmLab simulates a group of robots in the same area. The robots communicate, share what they have mapped, and the results are measured before any real deployment.

## 2. Goals

### Core engine
1. **Movement**: design and implement how a robot moves.
2. **Time and world**: advance the simulation step by step and manage all robots in a shared area.
3. **Communication**: let robots share the cells they have mapped with the robots in range.
4. **Measurements**: measure mission time, coverage (%) and errors.
5. **Visualisation**: show the simulation as a Matplotlib animation.

### Experiments built on the engine
1. **Scalability**: how do coverage and communication behave with 10, 100 and 1000 robots?
2. **Message loss**: how much does an unreliable radio link slow the swarm down?
3. **Exploration strategy**: is it better to move at random or towards unknown cells?
4. **Soil mapping**: estimate a soil property map from the robots' samples (Gaussian process regression, iSDAsoil Ethiopia data).
5. **Co-design optimisation**: use a genetic algorithm to find the best combination of robot parameters (for example, number of robots, communication range, speed or battery).

## 3. Scope

- Simulation of robots, world, communication and measurements in Python.
- Algorithms that are **independent of the hardware**: they only use a `Robot` interface, never the simulation directly.
- Visualisation with Matplotlib.

## 4. Design

The algorithms only depend on the abstract `Robot` interface. The simulated robots implement it today. `DroneRobot`, in the diagram, stands for a future real drone and is not written yet: the interface is meant to let such a class be added without changing the algorithms.

Two simulated behaviours exist: a `SimRobot` moves in a straight line and bounces off the edges, and a `FrontierRobot` heads to the nearest cell it does not know yet.

![SwarmLab class diagram](docs/class-diagram.png)

The diagram shows the simulation engine only; experiments and tools (`experiment`, `performance`, `scenario`, `visualization`) build on it and are not drawn. Its source, [docs/class-diagram.mmd](docs/class-diagram.mmd), is kept up to date with the code; the image is regenerated at each milestone.

## 5. Results

*Knowledge* is the mean share of the map known by each robot. Unless stated otherwise, the world has 20 × 20 cells, robots move at 1 cell per time unit in straight lines and bounce off the edges, and times are the mean time to reach 80 % knowledge. Full setups, checks and limits are in [docs/experiments.md](docs/experiments.md).

### Communication spreads the map faster

How much does sharing maps help?

![Mean share of the map known per robot over time, 50 robots, with vs without communication](docs/results/knowledge_over_time.png)

| Robots | Without communication | With communication (range 3) |
|---|---|---|
| 10 | not reached in 200 time units | 71.4 time units |
| 50 | not reached in 200 time units | 13.4 time units |
| 100 | not reached in 200 time units | 5.0 time units |

Without communication, a robot knows only about 47 % of the map after 200 time units. With communication, every run reaches 80 %, and faster as the swarm grows ([details](docs/experiments.md#communication-spreads-the-map-faster)).

### Losing messages

What happens when the radio link is bad?

![Mean time to reach 80 % knowledge versus share of messages lost, for 10 and 50 robots](docs/results/message_loss.png)

| Messages lost | 10 robots | 50 robots |
|---|---|---|
| 0 % | 72.7 time units | 13.7 time units |
| 90 % | 75.6 time units (+4 %) | 19.8 time units (+44 %) |
| 99 % | 116.4 time units (+60 %) | 34.2 time units (+149 %) |

The swarm still reaches 80 % in every run, because each message contains the whole map and robots send 10 messages per time unit: the next one that arrives makes up for the lost ones. The larger swarm is more sensitive in proportion, but always faster. The times without loss differ slightly from the previous section, because they are averaged over 10 seeds instead of 5 ([details](docs/experiments.md#losing-messages)).

### Steering towards unknown cells

Is it better to move at random or to head for the nearest unknown cell (`FrontierRobot`)?

![Mean time to reach 80 % knowledge for random and frontier robots, without comms and with comm range 2, 5 and unlimited](docs/results/frontier.png)

| Comm range, 10 robots | Random robots | Frontier robots | Time change |
|---|---|---|---|
| 2 cells | 81.7 time units | 63.1 time units | −23 % |
| 5 cells | 60.6 time units | 30.2 time units | −50 % |
| unlimited | 54.5 time units | 24.0 time units | −56 % |

Frontier robots are faster for every range, and the gain grows with the range. Without communication, neither strategy can reach 80 %: a robot alone cannot travel far enough in 200 time units ([details](docs/experiments.md#steering-towards-unknown-cells)).

### Scalability

How does the simulator behave with up to 1000 robots (dt 1)? Two cases are compared: the same 50 × 50 world for every swarm, where robots get more and more neighbours, and a world that grows with the swarm (25 cells per robot).

![Computing time of one simulation step, over the first 20 steps, versus number of robots, log scale: with 1000 robots, 356 ms in the same 50 × 50 world and 98 ms when the world grows with the swarm, both below the real-time limit of 1000 ms](docs/results/scalability.png)

Over the first 20 steps:

| Robots | Time per step, same world | Messages per robot per step | Time per step, constant density | Messages per robot per step |
|---|---|---|---|---|
| 10 | 0.04 ms | 0.1 | 0.04 ms | 0.8 |
| 100 | 1.5 ms | 1.0 | 1.5 ms | 1.0 |
| 1000 | 356 ms | 10.7 | 98 ms | 1.1 |

At constant density, 10 times more robots (100 to 1000) need about 67 times more computing time, mostly because every pair of robots is checked for communication. In the same world the time grows even more, because robots also exchange many more and larger maps.

Longer runs are slower, because the maps that robots exchange keep growing. With 1000 robots:

| Steps | Time per step, same world | Time per step, constant density |
|---|---|---|
| 1 to 20 | 358 ms | 97 ms |
| 41 to 60 | 765 ms | 339 ms |
| 81 to 100 | 771 ms | 927 ms |

Over these 100 steps, 1000 robots stay just below real time (1000 ms per step) on a laptop, but some runs go slightly above it, and longer runs would be slower. Measuring each part of a step showed that computing the metrics took about half of the time at the end of a run; merging whole maps instead of adding cells one by one made these steps 1.7 times faster at constant density, with identical results ([details](docs/experiments.md#scalability)).

### Soil mapping with a Gaussian process

Can a robot estimate a soil map from the cells it knows? Each known cell is a soil sample, and a Gaussian process estimates the soil organic carbon of the whole area, with its uncertainty. The data come from [iSDAsoil](https://registry.opendata.aws/isdasoil/) (CC-BY-4.0, © iSDA), near Holeta, Ethiopia.

![True iSDAsoil map near Holeta, map estimated by a Gaussian process from the cells known by robot 0 with communication, and its uncertainty](docs/results/soil_map_isdasoil.png)

| 10 robots, 20 time units | Cells known by robot 0 | Mean error (RMSE) |
|---|---|---|
| without communication | 24.4 of 400 | 1.43 g/kg |
| with communication | 73.8 of 400 | 1.19 g/kg |

Communication makes the error 17 % lower. Guessing the true mean everywhere gives 1.34 g/kg, so without communication the estimate is no better than that simple guess ([details](docs/experiments.md#soil-mapping-with-a-gaussian-process)).

### Co-design with a genetic algorithm

With a fixed budget, is it better to buy more robots, longer-range radios, faster robots or bigger batteries? A hand-written genetic algorithm searches for the best design, and an exhaustive search over all 408 affordable designs checks its answer.

![Mean time to reach 80 % knowledge for the best design at each battery level: no design with battery 1 reaches it, 11 robots with battery 2 take 86.0 time units and reach it for 18 of 20 seeds, 9 robots with battery 3 take 78.7 and reach it for all 20 seeds](docs/results/codesign.png)

| Method | Best design | Time | Designs evaluated |
|---|---|---|---|
| Exhaustive search | 9 robots, comm range 3, speed 1, battery 3 | 78.7 time units | 408 |
| Genetic algorithm | the same design in 10 of 10 runs | 78.7 time units | 94.8 per run on average |

The battery decides which designs work: with the smallest one, no design reaches 80 %. Faster robots do not pay off with these prices, because they cost more but do not travel further on the same battery ([details](docs/experiments.md#co-design-with-a-genetic-algorithm)).

## 6. Workflow

Python 3.12 or newer is needed. Setup on Windows (once):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install -e .
```

Setup on Linux and macOS (once):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install -e .
```

Try your own swarm (on Linux and macOS, write `.venv/bin/python` instead of `.venv\Scripts\python`, here and below):

```powershell
.venv\Scripts\python -m swarmlab --robots 50 --loss 0.9 --seeds 10
```

```
50 robots (random), comm range 3, speed 1, 90 % of the messages lost, 20 x 20 cells
80 % knowledge reached in 10 of 10 runs
Mean time: 19.8 time units
```

The other options are `--comm-range`, `--speed`, `--strategy` and `--size`; `--help` explains them all.

Run the tests, the demo and the experiments:

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python examples/demo_animation.py
.venv\Scripts\python examples/run_experiment.py
.venv\Scripts\python examples/run_message_loss.py
.venv\Scripts\python examples/run_frontier.py
.venv\Scripts\python examples/run_scalability.py
.venv\Scripts\python examples/run_soil_mapping.py
.venv\Scripts\python examples/run_codesign.py
```

The experiment scripts write to `results/` (ignored by git); copy the figures and CSVs to `docs/results/`, and update the numbers in this README and in [docs/experiments.md](docs/experiments.md).

## License

MIT, see [LICENSE](LICENSE).
