# AgriSense — Fault-Tolerant IoT Agricultural Monitoring

A Contiki-NG / COOJA wireless sensor network prototype for soil-moisture monitoring, irrigation recommendations, sensor unavailability detection and alternate-path routing. Inspired by agricultural water-management needs in Pakistan.

![AgriSense architecture](docs/diagrams/architecture.png)

**[Interactive presentation](docs/index.html) · [Original screenshot gallery](docs/gallery.html)**

> Academic simulation, not a deployed farm system. Moisture values are programmed inputs; physical soil accuracy, water savings and pump control were not tested.

## Stack

Windows / WSL 2 / Ubuntu, Contiki-NG `release/v5.2`, linked COOJA Git submodule, Java 25, Gradle Wrapper, C firmware, IPv6 / RPL / UDP, UDGM, Python and Matplotlib.

## Experiments

| Experiment | Scenario | Generated | TX | RX | PDR | Sample delivery | Mean latency |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Baseline | 40 | 40 | 40 | 100% | 100% | 24.25 ms |
| 2 | Dynamic moisture | 40 | 40 | 40 | 100% | 100% | 24.25 ms |
| 3 | Isolation and recovery | 64 | 51 | 49 | 96.08% | 76.56% | 25.69 ms |
| 4 | Automatic RPL failover | 48 | 48 | 47 | 97.92% | 97.92% | 28.11 ms |

Results transcribed from the original comparison output. All observed gateway decisions matched the programmed threshold. Experiment 3 skipped 13 readings and lost 2 attempted packets; Experiment 4 lost one. Experiment 2 has a log-coverage warning. Windows differ between experiments; these are scenario observations, not controlled equal-duration benchmarks.

### Experiment 1 — Baseline
![Original baseline screenshot](docs/images/exp1-topology.webp)

### Experiment 2 — Dynamic moisture
![Original dynamic moisture output](docs/images/exp2-output.webp)

### Experiment 3 — Failure detection and multi-hop recovery
![Original recovered topology](docs/images/exp3-recovery-topology.webp)

The gateway marked Zone D unknown during an outage. Restoring a reachable relay enabled renewed delivery. The exact failure time and pre-failure Zone D reception were not established from the available evidence.

### Experiment 4 — Automatic failover
![RPL failover illustration](docs/diagrams/rpl-failover.png)
![Original post-failure radio capture](docs/images/exp4-after-failure.webp)

The observed Zone D reception gap was 60.015 s, not an exact routing-convergence time. Zone C stopped generating readings after device deletion. PDR alone does not describe full field availability.

## Repository layout

Keep Contiki-NG and AgriSense as sibling directories.

```text
~/simulators/
├── contiki-ng/
│   └── tools/cooja/
└── AgriSense-COOJA-Project/
    ├── agrisense/
    ├── agrisense-exp2/
    ├── agrisense-exp3/
    ├── agrisense-exp4/
    ├── final-analysis/
    │   ├── final_analysis.py
    │   ├── visualize.py
    │   ├── comparison.csv
    │   ├── final-report.txt
    │   └── graphs/
    ├── docs/
    │   ├── images/
    │   ├── diagrams/
    │   ├── index.html
    │   └── gallery.html
    └── README.md
```

Each experiment contains its own firmware,
Makefile, simulation configurations and results.

The Makefiles use `../../contiki-ng`.
Simulation source paths use `[CONFIG_DIR]/../`.
No specific Linux username is required.

## Tested environment

- Ubuntu 24.04 LTS on WSL 2
- Contiki-NG: release/v5.2
- OpenJDK: 25.0.5.1
- COOJA commit:
  `fabff3ee41eeeb6f3de7bd11f7c9cdf0a7d7dfc4`
- Project-provided Gradle Wrapper
- All eight firmware builds verified
- All six saved simulation configurations tested

## Installation

For a fresh Windows installation, run in
Administrator PowerShell:

```powershell
wsl --install -d Ubuntu-24.04
```

Skip installation if Ubuntu is already available.

Inside Ubuntu:

```bash
sudo apt update
sudo apt install -y build-essential git git-lfs curl wget unzip ca-certificates openjdk-25-jdk x11-apps python3 python3-pip python3-venv nano
mkdir -p ~/simulators
cd ~/simulators
git clone --depth 1 --branch release/v5.2 https://github.com/contiki-ng/contiki-ng.git
cd contiki-ng
git submodule update --init --recursive
```

Do not clone again if a compatible Contiki-NG
installation already exists.

Download or clone this AgriSense repository
into `~/simulators/AgriSense-COOJA-Project`.

Verify GUI support using:

```bash
xclock
```

Close the clock after verification.

## Reproduction

Compile the baseline firmware:

```bash
cd ~/simulators/AgriSense-COOJA-Project/agrisense
make TARGET=cooja soil-sensor.cooja gateway.cooja
```

Launch COOJA:

```bash
cd ~/simulators/contiki-ng/tools/cooja
./gradlew run
```

Open the desired simulation through File > Open simulation.

| Experiment | Simulation file |
|---|---|
| Baseline | `agrisense/simulations/normal-network.csc` |
| Dynamic moisture | `agrisense-exp2/simulations/moisture-change.csc` |
| Network recovery | `agrisense-exp3/simulations/network-recovery.csc` |
| Recovered network | `agrisense-exp3/simulations/recovered-network.csc` |
| Automatic failover | `agrisense-exp4/simulations/automatic-failover.csc` |
| Recovered failover | `agrisense-exp4/simulations/failover-recovered.csc` |

Opening a CSC file starts a fresh simulation.
Historical results are preserved in the results directories.

Experiment 3 requires manual node repositioning
to demonstrate isolation and recovery.

Experiment 4 requires removal of Mote 4
to demonstrate alternate-path routing.

See the interactive presentation for the
complete experimental procedure.

## Performance analysis

```bash
cd ~/simulators/AgriSense-COOJA-Project/final-analysis
python3 final_analysis.py | tee final-report.txt
python3 -m venv .venv
source .venv/bin/activate
python -m pip install matplotlib
python visualize.py
```

The analyzer uses observation windows from the
original recorded experiments. Adjust those
windows when analyzing a new simulation run.

### Packet delivery ratio

![Packet delivery](final-analysis/graphs/01-packet-delivery.png)

### Average latency

![Average latency](final-analysis/graphs/02-average-latency.png)

### Sample delivery ratio

![Sample delivery](final-analysis/graphs/03-sample-delivery.png)

### Additional results

- [Skipped readings and lost packets](final-analysis/graphs/04-skipped-vs-lost.png)
- [Decision accuracy](final-analysis/graphs/05-decision-accuracy.png)
- [Per-zone performance](final-analysis/graphs/06-per-zone-performance.png)


## Limitations and future work

Programmed sensor inputs, simplified radio medium, small topology and unequal measurement windows limit generalization. Future work could evaluate repeatable failure injections, realistic radio conditions, energy consumption, calibrated physical sensors and field trials.

## Before public release

Review all screenshots, logs, HTML and metadata for identifiers or secrets. Confirm authorship, collaborator permission and licensing for any third-party code; retain applicable notices. No license is asserted by this starter kit.
