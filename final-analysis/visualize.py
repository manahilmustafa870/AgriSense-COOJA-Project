
import csv
import re
from pathlib import Path

import matplotlib

# Generate images without requiring a GUI
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

# Project directory
BASE = Path(__file__).resolve().parent

# Create graphs folder
OUTPUT = BASE / "graphs"
OUTPUT.mkdir(exist_ok=True)

# Read actual experimental results
with (BASE / "comparison.csv").open(
    encoding="utf-8"
) as file:

    data = list(csv.DictReader(file))

if len(data) != 4:
    raise ValueError("Expected four experiment results.")

experiments = [
    row["Experiment"] for row in data
]

colors = [
    "#2563eb",
    "#16a34a",
    "#d97706",
    "#7c3aed"
]

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False
})


# Common function for bar charts
def create_graph(column, title, ylabel,
                 filename, percentage=False):

    values = [
        float(row[column]) for row in data
    ]

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(
        experiments,
        values,
        color=colors,
        width=0.55
    )

    ax.set_title(
        title,
        fontsize=17,
        fontweight="bold",
        pad=20
    )

    ax.set_ylabel(ylabel)

    ax.grid(
        axis="y",
        alpha=0.2
    )

    ax.set_axisbelow(True)

    if percentage:
        ax.set_ylim(0, 112)
    else:
        ax.set_ylim(0, max(values) * 1.25 or 1)

    for bar, value in zip(bars, values):

        label = f"{value:.2f}"

        if percentage:
            label += "%"

        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + ax.get_ylim()[1] * 0.02,
            label,
            ha="center",
            fontweight="bold"
        )

    fig.text(
        0.5, 0.02,
        "AgriSense | COOJA simulated results",
        ha="center",
        color="#64748b"
    )

    fig.tight_layout(rect=[0, 0.05, 1, 1])

    fig.savefig(
        OUTPUT / filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Generated:", filename)


# GRAPH 1: Packet Delivery Ratio
create_graph(
    "PDR (%)",
    "Packet Delivery Ratio",
    "PDR (%)",
    "01-packet-delivery.png",
    True
)

# GRAPH 2: Average latency
create_graph(
    "Average latency (ms)",
    "Average End-to-End Latency",
    "Latency (milliseconds)",
    "02-average-latency.png"
)

# GRAPH 3: Sample delivery
create_graph(
    "Sample delivery (%)",
    "Sample Delivery Ratio",
    "Sample Delivery (%)",
    "03-sample-delivery.png",
    True
)

# GRAPH 4: Skipped vs lost
skipped = [
    int(row["Skipped"]) for row in data
]

lost = [
    int(row["Lost"]) for row in data
]

x = np.arange(len(experiments))

fig, ax = plt.subplots(figsize=(10, 6))

bars1 = ax.bar(
    x - 0.18,
    skipped,
    width=0.36,
    label="Skipped readings",
    color="#d97706"
)

bars2 = ax.bar(
    x + 0.18,
    lost,
    width=0.36,
    label="Lost packets",
    color="#dc2626"
)

ax.set_xticks(x)
ax.set_xticklabels(experiments)

ax.set_title(
    "Skipped Readings vs Lost Packets",
    fontsize=17,
    fontweight="bold",
    pad=20
)

ax.set_ylabel("Count")
ax.set_ylim(0, max(skipped + lost) * 1.25 or 1)
ax.legend()
ax.grid(axis="y", alpha=0.2)

ax.bar_label(bars1, padding=3)
ax.bar_label(bars2, padding=3)

fig.tight_layout()

fig.savefig(
    OUTPUT / "04-skipped-vs-lost.png",
    dpi=300
)

plt.close(fig)

print("Generated: 04-skipped-vs-lost.png")


# GRAPH 5: Decision accuracy
create_graph(
    "Decision accuracy (%)",
    "Gateway Irrigation Decision Accuracy",
    "Decision Accuracy (%)",
    "05-decision-accuracy.png",
    True
)


# GRAPH 6: Experiment 4 per-sensor performance

report = (BASE / "final-report.txt").read_text(
    encoding="utf-8"
)

section = report.rsplit("EXPERIMENT 4", 1)[-1]

sensor_data = re.findall(
    r"Zone ([A-D]): Generated=(\d+), "
    r"TX=(\d+), RX=(\d+), Skipped=(\d+)",
    section
)

if len(sensor_data) == 4:

    zones = ["Zone " + row[0] for row in sensor_data]

    generated = [
        int(row[1]) for row in sensor_data
    ]

    received = [
        int(row[3]) for row in sensor_data
    ]

    x = np.arange(len(zones))

    fig, ax = plt.subplots(figsize=(10, 6))

    bars1 = ax.bar(
        x - 0.18,
        generated,
        width=0.36,
        label="Generated",
        color="#2563eb"
    )

    bars2 = ax.bar(
        x + 0.18,
        received,
        width=0.36,
        label="Received",
        color="#16a34a"
    )

    ax.set_xticks(x)
    ax.set_xticklabels(zones)

    ax.set_title(
        "Experiment 4 - Per-Zone Performance",
        fontsize=17,
        fontweight="bold",
        pad=20
    )

    ax.set_ylabel("Number of readings")
    ax.set_ylim(0, max(generated) * 1.3 or 1)

    ax.bar_label(bars1, padding=3)
    ax.bar_label(bars2, padding=3)

    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    fig.tight_layout()

    fig.savefig(
        OUTPUT / "06-per-zone-performance.png",
        dpi=300
    )

    plt.close(fig)

    print("Generated: 06-per-zone-performance.png")

else:
    print("WARNING: Check per-sensor report format.")


print("\nAGRISENSE VISUALIZATION COMPLETED")
print("Graphs saved in:", OUTPUT)
