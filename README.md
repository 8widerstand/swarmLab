# SwarmLab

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
- Running on real hardware in the first version (see Roadmap).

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

![SwarmLab class diagram](docs/class-diagram.svg)

The diagram source is in [docs/class-diagram.mmd](docs/class-diagram.mmd). After any design change, update it and export the image again.

## 6. Roadmap

1. Core engine (R1–R5)
2. Visualisation (R8)
3. Experiments: scalability, soil mapping, co-design (R6, R7, R9)
4. Interactive graphical interface (R8)
5. `DroneRobot`: control real drones over MAVLink, tested first in PX4 SITL (simulated firmware), then on real drones

## 7. Workflow

Setup (once):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install -e .
```

Run the tests and the demo:

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python examples/demo_animation.py
```

Development process:

- Each task is a ticket `SL-<n>` in JIRA format (type, requirement, tasks, acceptance criteria, out of scope).
- One branch per ticket, named `<type>/SL-<n>-<short-name>` (e.g. `feat/SL-7-simulation`, `fix/SL-9-vector-rmul`).
- Tests first (TDD), then the implementation.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat`, `fix`, `docs`, `test`, `refactor`, `chore`).
- Every branch is merged into `main` through a pull request whose acceptance criteria are all checked, then deleted.
- The UML diagram is updated whenever the design changes.

## License

MIT, see [LICENSE](LICENSE).
