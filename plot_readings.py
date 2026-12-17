import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

df = pd.read_csv("measurements.csv", header=None)

# Compute mean and standard deviation across the 10 measurements (axis=0)
means = df.mean(axis=0).to_numpy()
stds = df.std(axis=0, ddof=1).to_numpy()

channels = [
    ("FZ", 450), ("FY", 555), ("FXL", 600), ("NIR", 855),
    ("VIS_TL_0", None), ("VIS_BR_0", None),
    ("F2", 425), ("F3", 475), ("F4", 515), ("F6", 640),
    ("VIS_TL_1", None), ("VIS_BR_1", None),
    ("F1", 405), ("F7", 690), ("F8", 745), ("F5", 550),
    ("VIS_TL_2", None), ("VIS_BR_2", None)
]

# Sort spectral channels by wavelength, then append clear channels
spectral = sorted(
    [
        (wavelength, f"{name}\n({wavelength} nm)", means[i], stds[i], "steelblue")
        for i, (name, wavelength) in enumerate(channels)
        if wavelength is not None
    ],
    key=lambda x: x[0]
)

clear = [
    (name, means[i], stds[i], "darkorange")
    for i, (name, wavelength) in enumerate(channels)
    if wavelength is None
]

labels = [item[1] for item in spectral] + [item[0] for item in clear]
y_means = [item[2] for item in spectral] + [item[1] for item in clear]
y_stds = [item[3] for item in spectral] + [item[2] for item in clear]
colors = [item[4] for item in spectral] + [item[3] for item in clear]
print(y_stds)
print(np.mean(y_stds))
x = np.arange(len(labels))

fig, ax = plt.subplots(figsize=(13, 6))

ax.bar(
    x,
    y_means,
    yerr=y_stds,
    capsize=4,
    color=colors,
    edgecolor="black",
    alpha=0.85,
    error_kw={"elinewidth": 1.2, "ecolor": "black"}
)

ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=45, ha="right")
ax.set_ylabel("Raw sensor counts")
ax.set_title("AS7343 Spectral & Clear Channels (Mean ± STD, n=10)")
ax.grid(axis="y", alpha=0.3)

# Subtle divider between spectral and clear channels
ax.axvline(len(spectral) - 0.5, color="gray", linestyle="--", linewidth=1)

# Legend for the two channel groups
from matplotlib.patches import Patch
legend_handles = [
    Patch(facecolor="steelblue", edgecolor="black", label="Spectral channels (nm)"),
    Patch(facecolor="darkorange", edgecolor="black", label="Clear channels")
]
ax.legend(handles=legend_handles)

plt.tight_layout()
plt.show()

fig, ax = plt.subplots(figsize=(13, 6))

ax.bar(
    x,
    y_stds,
    color=colors,
    edgecolor="black",
    alpha=0.85
)

ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=45, ha="right")
ax.set_ylabel("Standard deviation (raw sensor counts)")
ax.set_title("AS7343 Spectral & Clear Channels (STD, n=10)")
ax.grid(axis="y", alpha=0.3)

ax.axvline(len(spectral) - 0.5, color="gray", linestyle="--", linewidth=1)

legend_handles = [
    Patch(facecolor="steelblue", edgecolor="black", label="Spectral channels (nm)"),
    Patch(facecolor="darkorange", edgecolor="black", label="Clear channels")
]
ax.legend(handles=legend_handles)

plt.tight_layout()
plt.show()