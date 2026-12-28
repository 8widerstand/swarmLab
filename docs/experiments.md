# Experiments in detail

Full setup, results, checks and limits of each experiment. The [README](../README.md) gives the short version. Run the commands from the root of the repository.

## Communication spreads the map faster

Setup: 20 × 20 cells, comm range 3 cells, speed 1 cell per time unit, dt 0.1, target 80 % knowledge, 5 seeds per configuration, at most 2000 steps (200 time units). *Knowledge* is the mean share of the map known by each robot.

![Mean share of the map known per robot over time, 50 robots, with vs without communication](results/knowledge_over_time.png)

| Robots | Mean time to reach 80 % knowledge, without comms | Mean time to reach 80 % knowledge, with comms |
|---|---|---|
| 10 | not reached in 200 time units (0/5 seeds) | 71.4 time units (5/5 seeds) |
| 50 | not reached in 200 time units (0/5 seeds) | 13.4 time units (5/5 seeds) |
| 100 | not reached in 200 time units (0/5 seeds) | 5.0 time units (5/5 seeds) |

Without communication, each robot knows on average about 47 % of the map after 200 time units (at most 50 % in one run), although together the robots have visited almost every cell. With communication, every run reaches 80 %, and faster as the swarm grows.

Reproduce: `.venv\Scripts\python examples/run_experiment.py` (raw data: [results/experiment.csv](results/experiment.csv)).

## Losing messages

A real radio link loses messages. Here, every message sent to a robot within range is lost with a given probability, the loss rate, independently of the distance and of the other messages.

Setup: 20 × 20 cells, 10 or 50 robots, comm range 3 cells, speed 1 cell per time unit, dt 0.1, target 80 % knowledge, 10 seeds per configuration, at most 2000 steps (200 time units).

![Mean time to reach 80 % knowledge versus share of messages lost, for 10 and 50 robots](results/message_loss.png)

| Messages lost | Mean time to reach 80 % knowledge, 10 robots | Mean time to reach 80 % knowledge, 50 robots |
|---|---|---|
| 0 % | 72.7 time units | 13.7 time units |
| 50 % | 73.0 time units (+0 %) | 14.6 time units (+7 %) |
| 80 % | 74.2 time units (+2 %) | 17.1 time units (+25 %) |
| 90 % | 75.6 time units (+4 %) | 19.8 time units (+44 %) |
| 95 % | 80.1 time units (+10 %) | 23.3 time units (+70 %) |
| 99 % | 116.4 time units (+60 %) | 34.2 time units (+149 %) |

Every run reaches 80 %, even with 99 % of the messages lost. Losing a message costs little because a robot sends its whole map, not only the new cells, at every step: the next message that arrives brings everything the lost ones contained. With dt 0.1, a robot sends 10 messages per time unit to each robot in range, so these loss rates only hold for this sending rate; with fewer messages per time unit, the same loss rate would slow the swarm down more.

10 robots clearly slow down only between 95 % and 99 %, while 50 robots already need 25 % more time with 80 % of the messages lost. The larger swarm is therefore more sensitive in proportion, but it stays faster: with 99 % loss, 50 robots need less than half the time of 10 robots without any loss. A possible reason, not tested here, is that a short delay in the exchange of maps weighs more on a mission of 14 time units than on one of 73.

Reproduce: `.venv\Scripts\python examples/run_message_loss.py` (raw data: [results/message_loss.csv](results/message_loss.csv)).

## Steering towards unknown cells

In the experiments above, robots move in straight lines and bounce off the edges, whatever they know: communication changes what robots know, but not where they go. A `FrontierRobot` instead heads to the centre of the nearest cell it does not know yet. When a neighbour sends a map that contains this cell, it picks a new target, so communication now changes the robots' paths.

Setup: 20 × 20 cells, 10 robots, speed 1 cell per time unit, dt 0.1, target 80 % knowledge, 5 seeds per configuration, at most 2000 steps (200 time units). Both strategies start from the same positions for a given seed.

![Mean time to reach 80 % knowledge for random and frontier robots, without comms and with comm range 2, 5 and unlimited](results/frontier.png)

| Comms | Mean time to reach 80 % knowledge, random robots | Mean time to reach 80 % knowledge, frontier robots | Time change, frontier vs random |
|---|---|---|---|
| none | not reached in 200 time units (0/5 seeds; final knowledge 0.47) | not reached in 200 time units (0/5 seeds; final knowledge 0.77) | — |
| range 2 | 81.7 time units (5/5 seeds) | 63.1 time units (5/5 seeds) | −23 % |
| range 5 | 60.6 time units (5/5 seeds) | 30.2 time units (5/5 seeds) | −50 % |
| unlimited | 54.5 time units (5/5 seeds) | 24.0 time units (5/5 seeds) | −56 % |

Without communication, neither strategy can reach 80 %: 80 % of the map is 320 cells, but a robot alone travels only 200 cell lengths in 200 time units, so it visits at most about 280 cells (200 × √2 on a diagonal path), less than the 320 needed. Frontier robots still end with a larger share of the map known (0.77 against 0.47), because they head for unknown cells instead of crossing known ones by chance. With communication, frontier robots are faster for every range, and the gain grows with the range, which suggests that the more of the map a robot receives, the better its choice of where to go.

The time step matters: with dt 0.5, robots map a cell and exchange maps only twice per time unit, and frontier robots with comm range 2 took 87.1 time units instead of 63.1 (set `DT = 0.5` and `MAX_STEPS = 400` in `examples/run_frontier.py`). In a separate check (not part of the script, comm range 2 and 5), lowering dt from 0.1 to 0.05 or 0.025 changed the mean times by at most 2.3 time units, so dt 0.1 is used here and in the communication, soil mapping and co-design experiments.

Reproduce: `.venv\Scripts\python examples/run_frontier.py` (raw data: [results/frontier.csv](results/frontier.csv)).

## Scalability

With more robots in the same world, two things change at once: the number of robots and the number of neighbours of each robot. To separate them, two cases are measured:

- **same world**: 50 × 50 cells for every swarm;
- **constant density**: 25 cells per robot, so the world grows with the swarm (16 × 16, 50 × 50 and 158 × 158 cells).

Setup: comm range 3 cells, speed 1 cell per time unit, dt 1 time unit, 20 steps per run, 5 seeds per configuration, and a longer run of 100 steps with 1000 robots and 3 seeds. The runs are done one after the other, each in its own process. Times measured on a laptop, Windows 11, Python 3.14; they depend on the machine.

![Computing time of one simulation step, over the first 20 steps, versus number of robots, log scale: with 1000 robots, 356 ms in the same 50 × 50 world and 98 ms when the world grows with the swarm, both below the real-time limit of 1000 ms](results/scalability.png)

Over the first 20 steps:

| Case | Robots | World | Time per step, median (min to max) | Real-time factor (simulated time / wall-clock time), median | Messages per robot per step | Memory added by the run, median |
|---|---|---|---|---|---|---|
| same world | 10 | 50 × 50 | 0.04 ms (0.04 to 0.04) | 27 289 | 0.1 | less than 0.1 MB |
| same world | 100 | 50 × 50 | 1.48 ms (1.41 to 1.49) | 675 | 1.0 | 2.0 MB |
| same world | 1000 | 50 × 50 | 356 ms (345 to 365) | 2.8 | 10.7 | 130 MB |
| constant density | 10 | 16 × 16 | 0.04 ms (0.04 to 0.05) | 23 167 | 0.8 | less than 0.1 MB |
| constant density | 100 | 50 × 50 | 1.46 ms (1.36 to 1.61) | 684 | 1.0 | 2.0 MB |
| constant density | 1000 | 158 × 158 | 98 ms (97 to 99) | 10.2 | 1.1 | 29 MB |

The real-time factor counts one time unit as one second.

**Constant density, first 20 steps.** From 100 to 1000 robots, the time per step grows 67 times, although each robot keeps about one neighbour in range. The number of pairs of robots grows 100 times, and every pair is checked for communication at every step. In a separate timing of each part of a step (not part of the script), this check took more than 80 % of the time with 1000 robots.

**Same world, first 20 steps.** From 100 to 1000 robots, the number of messages per step grows about 100 times, and the time per step 240 times. The number of pairs to check is the same as at constant density, so this check explains at most about 100 of the 356 ms. Most of the rest goes into creating and merging the maps: a message held 981 cells on average, against 85 at constant density.

**Longer runs.** The time per step grows with the maps, because each message holds the whole map of the sender and the metrics are computed from all the maps. With 1000 robots, median (min to max) over 3 seeds:

| Steps | Same world, time per step | Same world, cells known per robot at the end | Constant density, time per step | Constant density, cells known per robot at the end |
|---|---|---|---|---|
| 1 to 20 | 358 ms (356 to 363) | 2334 of 2500 | 97 ms (96 to 116) | 213 of 24 964 |
| 21 to 40 | 755 ms (754 to 775) | 2500 of 2500 | 168 ms (165 to 199) | 1117 of 24 964 |
| 41 to 60 | 765 ms (743 to 789) | 2500 of 2500 | 339 ms (331 to 350) | 3146 of 24 964 |
| 61 to 80 | 773 ms (757 to 1077) | 2500 of 2500 | 568 ms (566 to 581) | 6178 of 24 964 |
| 81 to 100 | 771 ms (759 to 1010) | 2500 of 2500 | 927 ms (914 to 1089) | 9760 of 24 964 |

In the same world, every robot soon knows the whole map, so the time stops growing. At constant density the world is 10 times larger and the maps are still growing after 100 steps: the time per step exceeds the one in the same world for steps 81 to 100. The median stays below real time (1000 ms) for all 100 steps, but only just at the end: single runs reach 1089 ms, and longer runs would be slower than real time.

**Faster metrics.** The first version of `Metrics.update` added every known cell of every robot to a set, one by one: about half of the time of a step for steps 81 to 100 at constant density. Merging whole sets instead gives the same values and is about 5 times faster for this part. To compare both versions fairly, both were run at every step of the same simulations (separate check, not part of the script; 1000 robots, median and range over 3 seeds):

| Steps | World | Time per step before | Time per step after | Speed-up |
|---|---|---|---|---|
| 1 to 20 | same world | 463 ms | 376 ms | 1.23 (1.23 to 1.26) |
| 81 to 100 | same world | 1278 ms | 1026 ms | 1.25 (1.25 to 1.27) |
| 1 to 20 | constant density | 114 ms | 108 ms | 1.06 (1.06 to 1.06) |
| 81 to 100 | constant density | 1863 ms | 1085 ms | 1.72 (1.67 to 1.80) |

After this change, the metrics take about 20 % of the time for steps 81 to 100 at constant density. Most of the rest goes into creating and merging the maps, so sending only the new cells is the next improvement to test.

**Limits.** With 10 robots, the small world has a larger share of robots near an edge, so they have fewer neighbours: the density is constant, but the number of messages per robot is not exactly. The times for 1000 robots vary by up to a factor of 2 with the state of the laptop: the comparison above was made at a slower moment than the other tables, so only its speed-ups should be compared, not its times.

Reproduce: `.venv\Scripts\python examples/run_scalability.py`, about 7 to 15 minutes (raw data: [results/scalability.csv](results/scalability.csv), [results/scalability_long.csv](results/scalability_long.csv)).

## Soil mapping with a Gaussian process

Every cell a robot maps becomes a soil sample. Gaussian process regression (scikit-learn, RBF + WhiteKernel kernel) then estimates the soil organic carbon of every cell, in g/kg, with an uncertainty (standard deviation). The map is estimated from the cells known by robot 0.

Setup: 20 × 20 cells, 10 robots, comm range 3 cells, speed 1 cell per time unit, dt 0.1, 20 time units (200 steps), 5 seeds per configuration. Baseline: the error made by guessing the mean of the true map everywhere, without any sample. It is an oracle: a robot cannot know this mean in advance, so it is a strong reference, not "doing nothing".

**Real data: iSDAsoil, Ethiopia.** Soil organic carbon at 0–20 cm depth from [iSDAsoil](https://registry.opendata.aws/isdasoil/) (30 m pixels, CC-BY-4.0, © iSDA), extracted on 14 December 2026 around Holeta (9.06° N, 38.50° E). A window of 60 × 60 pixels (1.8 km × 1.8 km) is averaged into 20 × 20 cells of 90 m. The window contains no missing pixels; cell values range from 13.9 to 21.2 g/kg. The source map is stored as whole numbers on a log scale, so the pixels in this window take only 7 distinct values (12.5 to 23.5 g/kg), which makes the real map step-like.

![True iSDAsoil map near Holeta, map estimated by a Gaussian process from the cells known by robot 0 with communication, and its uncertainty](results/soil_map_isdasoil.png)

| Comms | Mean number of cells known by robot 0 | Mean RMSE of the estimated map | Baseline RMSE |
|---|---|---|---|
| without | 24.4 of 400 | 1.43 g/kg | 1.34 g/kg |
| with | 73.8 of 400 | 1.19 g/kg | 1.34 g/kg |

With communication, the error is 17 % lower, and lower for each of the 5 seeds. Without communication, the estimate is on average slightly worse than the baseline: the few samples come only from robot 0's own path and cover a small part of the area. The real map is much less smooth than the synthetic one, so the estimate only improves where robots have been, as the uncertainty map shows. In an earlier run with cells of 300 m (200 × 200 pixels, not kept in the repository), the field looked almost random from cell to cell and the estimate was barely better than the baseline.

**Synthetic field.** The same pipeline on a smooth synthetic field (three Gaussian bumps, 10 to 38 g/kg) gives a mean RMSE of 3.19 g/kg without and 1.92 g/kg with communication, against a baseline of 4.69 g/kg ([figure](results/soil_map.png)).

Reproduce: `.venv\Scripts\python examples/run_soil_mapping.py` (raw data: [results/soil_mapping_isdasoil.csv](results/soil_mapping_isdasoil.csv), [results/soil_mapping.csv](results/soil_mapping.csv)). The iSDAsoil window is stored in `data/isdasoil_ethiopia_raw.npy`; to extract it again, install `rasterio` and run `.venv\Scripts\python examples/fetch_isdasoil.py`.

## Co-design with a genetic algorithm

With a fixed budget, is it better to buy many robots, longer-range radios, faster robots or bigger batteries? A design has four parameters: a number of robots (2 to 20), a communication range (0 to 8 cells), a speed (1, 2 or 3 cells per time unit) and a battery level (1, 2 or 3). A battery level gives 40 cells of travel; a robot with an empty battery stops, but still exchanges maps. Each robot costs `1 + 0.2 × comm range + 0.5 × (speed² − 1) + 0.3 × (battery − 1)`. The budget is 20, and the goal is to reach 80 % knowledge as fast as possible. A hand-written genetic algorithm (tournament selection, crossover, ±1 mutation, elitism) searches for the best design; an exhaustive search over all 408 designs within the budget checks its answer.

Setup: 20 × 20 cells, dt 0.1. The fitness of a design is its mean time to reach 80 % knowledge over 20 seeds (a seed that does not reach it counts as 200 time units). GA: 12 designs per generation, 30 generations, mutation rate 0.6, 10 runs with different seeds.

![Mean time to reach 80 % knowledge for the best design at each battery level: no design with battery 1 reaches it, 11 robots with battery 2 take 86.0 time units and reach it for 18 of 20 seeds, 9 robots with battery 3 take 78.7 and reach it for all 20 seeds](results/codesign.png)

| Method | Best design found | Mean time to reach 80 % knowledge (mean over 20 seeds) | Designs evaluated per run |
|---|---|---|---|
| Exhaustive search | 9 robots, comm range 3, speed 1, battery 3 (cost 19.8) | 78.7 time units | 408 |
| Genetic algorithm, 10 runs | the same design in all 10 runs | 78.7 time units | 94.8 on average |

**The battery decides which designs work.** None of the 160 designs with battery 1 reaches 80 % for any seed. With battery 2, a robot with speed 1 stops after about 80 time units, close to the time the swarm needs, so even the best design (11 robots, comm range 2) fails for 2 of 20 seeds. Only 10 designs reach 80 % for all 20 seeds, and all of them have battery 3 and speed 1.

**Speed does not pay off here.** A faster robot does not travel further on the same battery, but it costs more, so fewer robots are affordable: the best design with speed 2 reaches 80 % for only 7 of 20 seeds, and no design with speed 3 ever does. This depends on the chosen prices and battery sizes.

![Share of the map known per robot over 120 time units, mean over 20 seeds, for the best design at each battery level, with the 80 % target; the curves of batteries 1 and 2 become flat when the batteries are empty, after about 40 and 80 time units](results/codesign_swarms.png)

Several designs are about equally good: 8 robots with comm range 4 (80.1 time units) and 10 robots with comm range 2 (80.4), both with speed 1 and battery 3, are less than 2 time units slower than the best one, which is less than two standard errors of the difference. The number of seeds matters: over 3 seeds, the best design was 10 robots with comm range 3 and battery 2 (72.4 time units), but over 20 seeds it fails 3 times (90.0).

Reproduce: `.venv\Scripts\python examples/run_codesign.py` (every design within the budget: [results/codesign.csv](results/codesign.csv)).
