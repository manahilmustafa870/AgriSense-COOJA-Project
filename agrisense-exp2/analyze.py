import re
from pathlib import Path
from statistics import mean

# Controlled measurement window (milliseconds)
START = 60000
END = 360000
CUTOFF = 370000

# Read the actual saved simulation logs
file = Path("results/moisture-change.txt")

samples = set()
sent = {}
received = {}
skipped = set()
decisions = {}
latest = {}
times = []

def milliseconds(value):
    # Support formatted COOJA time or raw milliseconds
    if ":" not in value:
        return float(value)

    seconds = 0
    for part in value.split(":"):
        seconds = seconds * 60 + float(part)

    return round(seconds * 1000)

for line in file.read_text(
        encoding="utf-8", errors="replace").splitlines():

    row = re.match(
        r"^\s*([\d:.]+)\s+ID:(\d+)\s+(.*)$", line)

    if not row:
        continue

    time = milliseconds(row.group(1))
    mote = int(row.group(2))
    message = row.group(3)
    times.append(time)

    # Count generated readings and skipped readings
    sample = re.search(
        r"SAMPLE: ID=(\d+).*?Seq=(\d+)", message)

    skip = re.search(
        r"SKIPPED:.*?Seq=(\d+)", message)

    if START <= time < END:

        if sample and mote in range(2, 6):
            samples.add((int(sample[1]), int(sample[2])))

        if skip and mote in range(2, 6):
            skipped.add((mote, int(skip[1])))

        # Record transmission attempts
        tx = re.search(
            r"TX:\s*(\d+),(\d+),(\d+)", message)

        if tx and mote == int(tx[1]):
            key = (mote, int(tx[2]))
            sent.setdefault(key, (time, int(tx[3])))

    # Record received packets from the gateway
    rx = re.search(
        r"RX: ID=(\d+) Zone=([A-D]) "
        r"Moisture=(\d+)% Seq=(\d+)", message)

    if rx and mote == 1:
        key = (int(rx[1]), int(rx[4]))
        latest[rx[2]] = key

        if (key in sent and
                sent[key][0] <= time <= CUTOFF):
            received.setdefault(
                key, (time, int(rx[3])))

    # Record the gateway's actual decision
    decision = re.search(
        r"(ALERT|STATUS): Zone ([A-D]) - "
        r"(IRRIGATION REQUIRED|MOISTURE SUFFICIENT)",
        message)

    if decision and mote == 1 and time <= CUTOFF:
        key = latest.get(decision[2])

        if key in received:
            decisions[key] = decision[3]

# Validate the log before calculating results
if not times or not sent:
    raise SystemExit(
        "No valid measurement data. Check saved logs.")

# Match transmitted and received packets
delays = [
    received[key][0] - sent[key][0]
    for key in received
]

total_tx = len(sent)
total_rx = len(received)
lost = total_tx - total_rx

pdr = total_rx / total_tx * 100

# Check the actual gateway decisions
correct = 0

for key, decision in decisions.items():
    moisture = sent[key][1]

    expected = (
        "IRRIGATION REQUIRED"
        if moisture < 30
        else "MOISTURE SUFFICIENT"
    )

    if (decision == expected and
            received[key][1] == moisture):
        correct += 1

# Print the experimental report
print("\n===== AGRISENSE BASELINE RESULTS =====")
print("Measurement window: 60-360 seconds")
print("Generated readings:", len(samples))
print("Skipped readings:", len(skipped))
print("Transmitted packets:", total_tx)
print("Received packets:", total_rx)
print("Lost packets:", lost)
print(f"PDR: {pdr:.2f}%")
print(f"Packet loss: {100-pdr:.2f}%")

if delays:
    print(f"Average latency: {mean(delays):.2f} ms")
    print(f"Minimum latency: {min(delays):.2f} ms")
    print(f"Maximum latency: {max(delays):.2f} ms")

print("Decisions observed:", len(decisions))
print("Correct decisions:", correct)

if decisions:
    accuracy = correct / len(decisions) * 100
    print(f"Decision accuracy: {accuracy:.2f}%")

print("\n----- PER SENSOR RESULTS -----")

for mote in range(2, 6):
    zone = chr(ord("A") + mote - 2)

    generated = sum(k[0] == mote for k in samples)
    tx = sum(k[0] == mote for k in sent)
    rx = sum(k[0] == mote for k in received)

    ratio = f"{rx/tx*100:.2f}%" if tx else "N/A"

    print(f"Zone {zone}: SAMPLE={generated}, "
          f"TX={tx}, RX={rx}, PDR={ratio}")

# Warn if the expected baseline data is incomplete
if min(times) > START or max(times) < END:
    print("\nWARNING: Log window may be incomplete.")

if len(samples) != 40:
    print("\nCHECK: Expected approximately 40 samples.")

if len(decisions) != total_rx:
    print("\nCHECK: Some received readings lack decisions.")
