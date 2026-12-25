#!/usr/bin/env python3
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
s = json.loads((ROOT / "results/summary.json").read_text())
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

# Fig 1: composition + qualified split
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9),
                         gridspec_kw={"width_ratios": [1.6, 1]})
comp = s["composition_pct"]
labels = ["no_overlay", "no_main_jar", "overlay_unqualified",
          "resolved", "truly_unresolved", "parse_error"]
vals = [comp[k] for k in labels]
colors = ["#b8c4ce", "#e0d6b8", "#8fb8d8", "#4c9a6c", "#c0392b", "#888888"]
axes[0].barh(labels[::-1], vals[::-1], color=colors[::-1])
for i, v in enumerate(vals[::-1]):
    axes[0].text(v + 1.2, i, f"{v:.2f}%", va="center", fontsize=8)
axes[0].set_xlim(0, 108)
axes[0].set_xlabel("% of 2,000 frame artifacts")
axes[0].set_title("Frame composition", fontsize=10)
hl = s["headline"]
axes[1].bar(["resolved", "truly\nunresolved"],
            [hl["resolved"], hl["truly"]], color=["#4c9a6c", "#c0392b"])
for i, v in enumerate([hl["resolved"], hl["truly"]]):
    axes[1].text(i, v + 0.7, str(v), ha="center", fontsize=9)
axes[1].set_ylim(0, hl["resolved"] * 1.22)
axes[1].set_ylabel("artifacts")
axes[1].set_title(f"{hl["pct"]:.2f}% unreachable",
                  fontsize=10)
fig.tight_layout()
fig.savefig(FIG / "fig1_composition.pdf")
fig.savefig(FIG / "fig1_composition.png", dpi=200)
plt.close(fig)

# Fig 2: rank bands headline + qualified prevalence
bands = s["bands"]
names = list(bands)
fig, ax = plt.subplots(figsize=(7.2, 2.9))
x = range(len(names))
ax.bar([i - 0.2 for i in x], [bands[n]["pct"] for n in names], width=0.4,
       color="#c0392b", label="truly / qualified (%)")
ax.bar([i + 0.2 for i in x],
       [bands[n]["qualified_pct_of_band"] for n in names], width=0.4,
       color="#8fb8d8", label="qualified / band (%)")
for i, n in enumerate(names):
    b = bands[n]
    ax.text(i - 0.2, b["pct"] + 0.8, f"{b['truly']}/{b['denominator']}",
            ha="center", fontsize=8)
    ax.text(i + 0.2, b["qualified_pct_of_band"] + 0.8,
            f"{b['qualified_pct_of_band']:.2f}%", ha="center", fontsize=8)
ax.set_xticks(list(x))
ax.set_xticklabels([f"rank {n}" for n in names])
ax.set_ylabel("%")
ax.set_ylim(0, 49)
ax.legend(fontsize=8, frameon=False)
ax.set_title("Unreachable overlays concentrate below the top 100",
             fontsize=10, pad=14)
fig.tight_layout()
fig.savefig(FIG / "fig2_bands.pdf")
fig.savefig(FIG / "fig2_bands.png", dpi=200)
plt.close(fig)
print("figures done")
