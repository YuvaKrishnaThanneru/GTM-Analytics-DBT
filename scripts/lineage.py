"""Draw the model lineage from dbt's manifest.json (sources -> staging -> intermediate -> marts)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#1f2937", "#6b7280", "#e5e7eb"
LAYERS = ["source", "staging", "intermediate", "core marts", "reporting marts"]
TITLES = ["Raw sources", "Staging", "Intermediate + dimension", "Facts", "Reporting marts"]


def main():
    m = json.load(open(ROOT / "target/manifest.json"))
    nodes, edges = {}, []
    for uid, s in m["sources"].items():
        nodes[uid] = ("source", s["name"])
    for uid, n in m["nodes"].items():
        if n["resource_type"] == "model":
            layer = n["fqn"][1]
            if layer == "marts":
                layer = "reporting marts" if n["name"].startswith("mart_") else "core marts"
            nodes[uid] = (layer, n["name"])
            edges += [(d, uid) for d in n["depends_on"]["nodes"]]
    # Column = longest path from a source, so every line runs left to right.
    depth = {}
    def d(u):
        if u not in depth:
            ps = [p for p in parents.get(u, []) if p in nodes]
            depth[u] = 0 if not ps else 1 + max(d(p) for p in ps)
        return depth[u]
    # Order each column by the average position of its parents, so arrows cross as little as possible.
    pos = {}
    parents = {}
    for a, b in edges:
        parents.setdefault(b, []).append(a)
    for x, layer in enumerate(LAYERS):
        names = [u for u in nodes if d(u) == x]
        key = lambda u: (sum(pos[p][1] for p in parents.get(u, []) if p in pos) / max(1, len([p for p in parents.get(u, []) if p in pos])), nodes[u][1])
        names = sorted(names, key=lambda u: nodes[u][1]) if x == 0 else sorted(names, key=key, reverse=True)
        for i, u in enumerate(names):
            pos[u] = (x * 1.25, (len(names) - 1) / 2 - i)
    fig, ax = plt.subplots(figsize=(12, 5.4), dpi=150)
    for a, b in edges:
        if a in pos and b in pos:
            (x0, y0), (x1, y1) = pos[a], pos[b]
            ax.annotate("", xy=(x1, y1), xytext=(x0, y0), zorder=1,
                        arrowprops=dict(arrowstyle="-", color="#c3cad3", lw=0.9, connectionstyle="arc3,rad=0"))
    for u, (x, y) in pos.items():
        layer, name = nodes[u]
        color = ORANGE if layer == "source" else BLUE if "marts" in layer else "white"
        ax.text(x, y, name, ha="center", va="center", fontsize=8, zorder=3,
                color="white" if color != "white" else INK,
                bbox=dict(boxstyle="round,pad=0.35", fc=color, ec=color if color != "white" else "#9aa5b1", lw=1))
    for x, t in enumerate(TITLES):
        ax.text(x * 1.25, 3.6, t, ha="center", fontsize=10, color=MUTED, fontweight="bold")
    ax.set_xlim(-0.6, (len(LAYERS) - 1) * 1.25 + 0.6); ax.set_ylim(-3.3, 4.0); ax.axis("off")
    ax.text(-0.6, -3.25, "Orange: raw sources.  White: staging and intermediate views.  Blue: tables analysts query.  Each model reads from the models linked on its left.", fontsize=8, color=MUTED)
    ax.set_title("Model lineage, generated from dbt's manifest", loc="left", fontsize=12, color=INK, fontweight="bold")
    fig.tight_layout(); fig.savefig(ROOT / "docs/images/lineage.png"); plt.close(fig)


if __name__ == "__main__":
    main()
