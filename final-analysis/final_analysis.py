
import re
import csv
from pathlib import Path
from statistics import mean

# Locate the main project directory
BASE = Path(__file__).resolve().parent.parent

# Convert COOJA timestamps into milliseconds
def ms(value):
    seconds = 0
    for part in value.split(":"):
        seconds = seconds * 60 + float(part)
    return round(seconds * 1000)


# Experiment name, log path, start time, end time
EXPERIMENTS = [
    (
        "Experiment 1",
        "agrisense/results/normal-network.txt",
        "01:00", "06:00"
    ),
    (
        "Experiment 2",
        "agrisense-exp2/results/moisture-change.txt",
        "01:00", "06:00"
    ),
    (
        "Experiment 3",
        "agrisense-exp3/results/network-recovery.txt",
        "01:00", "08:55"
    ),
    (
        "Experiment 4",
        "agrisense-exp4/results/automatic-failover.txt",
        "24:28:30", "24:35:30"
    )
]


def percentage(a, b):
    return round(a / b * 100, 2) if b else "N/A"


def analyze(name, filename, start, end):

    start_ms = ms(start)
    end_ms = ms(end)
    cutoff = end_ms + 10000

    samples = set()
    skipped = set()
    sent = {}
    received = {}
    decisions = {}
    latest = {}
    times = []

    path = BASE / filename

    # Read saved COOJA logs
    for line in path.read_text(
        encoding="utf-8",
        errors="replace"
    ).splitlines():

        row = re.match(
            r"^\s*([\d:.]+)\s+ID:(\d+)\s+(.*)$",
            line
        )

        if not row:
            continue

        time = ms(row.group(1))
        mote = int(row.group(2))
        message = row.group(3)

        times.append(time)

        # Count generated readings and TX attempts
        # inside the selected measurement window
        if start_ms <= time < end_ms:

            sample = re.search(
                r"SAMPLE: ID=(\d+).*?Seq=(\d+)",
                message
            )

            if sample and mote in range(2, 6):
                samples.add(
                    (int(sample[1]), int(sample[2]))
                )

            skip = re.search(
                r"SKIPPED:.*?Seq=(\d+)",
                message
            )

            if skip and mote in range(2, 6):
                skipped.add((mote, int(skip[1])))

            tx = re.search(
                r"TX:\s*(\d+),(\d+),(\d+)",
                message
            )

            if tx and mote == int(tx[1]):
                key = (mote, int(tx[2]))

                sent.setdefault(
                    key, (time, int(tx[3]))
                )

        # Match gateway receptions with transmissions
        rx = re.search(
            r"RX: ID=(\d+) Zone=([A-D]) "
            r"Moisture=(\d+)% Seq=(\d+)",
            message
        )

        if rx and mote == 1:

            key = (int(rx[1]), int(rx[4]))
            latest[rx[2]] = key

            if (
                key in sent
                and sent[key][0] <= time <= cutoff
            ):
                received.setdefault(
                    key, (time, int(rx[3]))
                )

        # Identify gateway irrigation decisions
        decision = re.search(
            r"(ALERT|STATUS): Zone ([A-D]) - "
            r"(IRRIGATION REQUIRED|MOISTURE SUFFICIENT)",
            message
        )

        if decision and mote == 1 and time <= cutoff:

            key = latest.get(decision[2])

            if key in received:
                decisions[key] = decision[3]

    if not times or not samples:
        raise ValueError(
            "No valid measurement data in selected window."
        )

    # Calculate application-level latency
    delays = [
        received[key][0] - sent[key][0]
        for key in received
    ]

    # Verify decisions against transmitted moisture
    correct = 0

    for key, decision in decisions.items():

        moisture = sent[key][1]

        expected = (
            "IRRIGATION REQUIRED"
            if moisture < 30
            else "MOISTURE SUFFICIENT"
        )

        if (
            decision == expected
            and received[key][1] == moisture
        ):
            correct += 1

    generated = len(samples)
    tx_count = len(sent)
    rx_count = len(received)
    lost = tx_count - rx_count

    coverage = (
        min(times) <= start_ms
        and max(times) >= cutoff
    )

    # Prepare final metrics
    result = {
        "Experiment": name,
        "Window start": start,
        "Window end": end,
        "Log coverage": "OK" if coverage else "CHECK",
        "Generated": generated,
        "Skipped": len(skipped),
        "Transmitted": tx_count,
        "Received": rx_count,
        "Lost": lost,
        "PDR (%)": percentage(rx_count, tx_count),
        "Packet loss (%)": percentage(lost, tx_count),
        "Sample delivery (%)": percentage(
            len(samples.intersection(received)),
            generated
        ),
        "Average latency (ms)": (
            round(mean(delays), 2) if delays else "N/A"
        ),
        "Minimum latency (ms)": (
            min(delays) if delays else "N/A"
        ),
        "Maximum latency (ms)": (
            max(delays) if delays else "N/A"
        ),
        "Decisions observed": len(decisions),
        "Correct decisions": correct,
        "Decision accuracy (%)": percentage(
            correct, len(decisions)
        ),
        "Decision coverage (%)": percentage(
            len(decisions), rx_count
        )
    }

    print("\n" + "=" * 55)
    print(name.upper())
    print("=" * 55)

    for metric, value in result.items():
        print(f"{metric}: {value}")

    if not coverage:
        print("WARNING: Check measurement window coverage.")

    # Show individual sensor performance
    print("\nPER-SENSOR PERFORMANCE")

    for mote in range(2, 6):

        zone = chr(ord("A") + mote - 2)

        g = sum(k[0] == mote for k in samples)
        t = sum(k[0] == mote for k in sent)
        r = sum(k[0] == mote for k in received)
        s = sum(k[0] == mote for k in skipped)

        print(
            f"Zone {zone}: Generated={g}, "
            f"TX={t}, RX={r}, Skipped={s}, "
            f"PDR={percentage(r, t)}%, "
            f"Sample delivery={percentage(r, g)}%"
        )

    return result


# Execute analysis for all four experiments
results = []

for experiment in EXPERIMENTS:

    try:
        results.append(analyze(*experiment))

    except (OSError, ValueError) as error:
        print(f"\n{experiment[0]} ERROR: {error}")


# Save comparative data in CSV format
output = Path(__file__).resolve().parent / "comparison.csv"

if results:

    with output.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    print("\nComparison CSV saved:", output)
    print(f"Experiments analyzed: {len(results)}/4")

else:
    print("\nNo valid results available.")

print("\nAGRISENSE PERFORMANCE ANALYSIS FINISHED")
