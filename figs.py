"""논문 그림 만들기. 실행: PYTHONPATH=. .venv/Scripts/python -X utf8 reports/paper_20261230/figs.py
읽기만 한다(비행 기록 CSV, 코스 JSON). 결과는 figs/*.svg (ko, en)."""
import csv
import json
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "figs")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "font.family": "Malgun Gothic",
    "font.size": 7.5,
    "axes.unicode_minus": False,
    "svg.fonttype": "path",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#9c9c9c",
    "axes.linewidth": 0.6,
    "xtick.color": "#666666",
    "ytick.color": "#666666",
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "axes.labelcolor": "#444444",
    "text.color": "#191919",
})
BLUE = "#257de0"
ORANGE = "#f47230"
GRID = "#e6e6e6"
SEQ = LinearSegmentedColormap.from_list(
    "seq", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".svg"), bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


# ---------------------------------------------------------------- 궤적
def fig_traj(lang):
    f = [x for x in os.listdir(os.path.join(ROOT, "data"))
         if "결승전_1_5_burst" in x and x.endswith(".csv")][0]
    xs, zs, sp, volt, tt = [], [], [], [], []
    with open(os.path.join(ROOT, "data", f), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["armed"] != "1":
                continue
            xs.append(float(r["px"])); zs.append(float(r["pz"]))
            sp.append(math.sqrt(float(r["vx"])**2 + float(r["vy"])**2 + float(r["vz"])**2))
            volt.append(float(r["volt"])); tt.append(float(r["t"]))
    course = json.load(open(os.path.join(ROOT, "courses", "04_-_Know_It_All.json"), encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(2.36, 2.72))
    segs = [[(xs[i], zs[i]), (xs[i + 1], zs[i + 1])] for i in range(len(xs) - 1)]
    lc = LineCollection(segs, cmap=SEQ, linewidths=1.1, capstyle="round")
    lc.set_array([s * 3.6 for s in sp[:-1]])
    ax.add_collection(lc)
    for gi, g in enumerate(course["gates"]):
        ax.plot(g["pos"][0], g["pos"][2], marker="s", ms=3.2, mfc="white",
                mec="#444444", mew=0.7, zorder=5)
        ax.annotate(str(gi), (g["pos"][0], g["pos"][2]), xytext=(3, 3),
                    textcoords="offset points", fontsize=5.5, color="#444444")
    ax.plot(xs[0], zs[0], marker="*", ms=8, mfc=ORANGE, mec="white", mew=0.6, zorder=6)
    ax.set_aspect("equal")
    ax.autoscale()
    ax.margins(0.06)
    ax.set_xlabel("x (m)"); ax.set_ylabel("z (m)")
    ax.grid(color=GRID, lw=0.5)
    cb = fig.colorbar(lc, ax=ax, orientation="horizontal", fraction=0.05, pad=0.2, aspect=28)
    cb.set_label("속도 (km/h)" if lang == "ko" else "speed (km/h)")
    cb.outline.set_visible(False)
    save(fig, f"traj_{lang}")
    return dict(n=len(xs), vmax=max(sp) * 3.6, vmean=sum(sp) / len(sp) * 3.6,
                v0=volt[0], v1=volt[-1], dur=tt[-1] - tt[0])


# ---------------------------------------------------------------- 사람 대 AI
ROWS = [  # (맵, 사람 1위, AI, 조건)
    ("Know It All (배터리 끔)", "Know It All (battery off)", 26.973, None),
    ("Know It All (배터리 켬)", "Know It All (battery on)", 41.842, 31.87),
    ("A Roof Over Your Head", None, 27.871, 24.845),
    ("Diskart", None, 30.177, 29.272),
    ("Rock And Roll", None, 47.629, 35.769),
    ("The Red Baron", None, 49.495, 48.525),
    ("The Underground Scene", None, 22.202, 19.727),
    ("Factoryline", None, 23.940, 15.778),
    ("Against The Grain", None, 39.849, 37.019),
    ("City Of Lights", None, 63.197, 52.360),
    ("Iceberg, Right Ahead!", None, 34.593, 33.668),
    ("Cone Off", None, 59.572, 49.759),
]


def fig_vs(lang, kia_off):
    rows = [list(r) for r in ROWS]
    rows[0][3] = kia_off
    fig, ax = plt.subplots(figsize=(4.7, 2.72))
    n = len(rows)
    for i, (ko, en, human, ai) in enumerate(rows):
        y = n - 1 - i
        ax.plot([ai, human], [y, y], color="#c9c9c9", lw=1.4, zorder=1, solid_capstyle="round")
        ax.plot(human, y, "o", ms=6.2, mfc=ORANGE, mec="white", mew=1.0, zorder=3)
        ax.plot(ai, y, "o", ms=6.2, mfc=BLUE, mec="white", mew=1.0, zorder=3)
        gain = (human - ai) / human * 100
        ax.text(human + 1.5, y, f"-{gain:.0f}%", va="center", fontsize=6.6, color="#444444")
    ax.set_yticks(range(n))
    ax.set_yticklabels([(r[0] if lang == "ko" or r[1] is None else r[1]) for r in rows][::-1])
    ax.tick_params(axis="y", length=0, colors="#191919")
    ax.spines["left"].set_visible(False)
    ax.set_xlim(10, 70)
    ax.set_ylim(-0.7, n - 0.3)
    ax.grid(axis="x", color=GRID, lw=0.5)
    ax.set_axisbelow(True)
    ax.set_xlabel("게임이 잰 3바퀴 기록 (초)" if lang == "ko" else "race time measured by the game (s)")
    h1, = ax.plot([], [], "o", ms=6, mfc=BLUE, mec="white", label="신경망" if lang == "ko" else "neural policy")
    h2, = ax.plot([], [], "o", ms=6, mfc=ORANGE, mec="white",
                  label="사람 순위표 1위" if lang == "ko" else "best human on leaderboard")
    ax.legend(handles=[h1, h2], loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2, frameon=False, fontsize=7,
              handletextpad=0.2, columnspacing=1.2, borderaxespad=0.1)
    save(fig, f"vs_{lang}")


# ---------------------------------------------------------------- 기록의 진행 (새 최고 기록이 나온 차례)
REC = [
    ("Vortex Pro 250 · 배터리 켬", "Vortex Pro 250 · battery on", 41.842, "퓨어 1위 41.84", "Purist best 41.84",
     [49.825, 46.89, 45.464, 44.572, 44.187, 43.92, 43.894, 43.668, 43.652, 43.602, 43.556, 43.50, 43.44, 43.412], None),
    ("Dquad Fixation · 배터리 끔", "Dquad Fixation · battery off", 26.973, "일반 1위 26.97", "overall best 26.97",
     [28.79, 25.98, 25.25, 25.22, 25.18, 24.49, 23.42, 23.38, 22.56, 22.27, 22.18, 22.07, 21.95, 21.85, 21.44,
      21.38, 21.27, 21.12, 21.05, 21.00, 20.97, 20.968], None),
    ("Rotor Riot CL1 · 배터리 켬", "Rotor Riot CL1 · battery on", 41.842, "퓨어 1위 41.84", "Purist best 41.84",
     [37.12, 37.04, 34.98, 34.83, 34.38, 34.24, 34.19, 34.00, 33.97, 33.80, 33.34, 33.04, 32.99, 32.67, 32.49,
      32.25, 32.07, 31.97, 31.95, 31.89, 31.87], 9),
]


def fig_rec(lang):
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 1.72), gridspec_kw={"wspace": 0.3})
    for ax, (ko, en, human, hko, hen, ts, es) in zip(axes, REC):
        xs = list(range(1, len(ts) + 1))
        ax.axhline(human, color="#666666", lw=1.1, ls=(0, (5, 3)), zorder=1)
        ax.text(len(ts) + 0.4, human, hko if lang == "ko" else hen, ha="right", va="bottom",
                fontsize=6.6, color="#444444")
        ax.plot(xs, ts, color=BLUE, lw=1.5, zorder=3, solid_joinstyle="round")
        ax.plot(xs[-1], ts[-1], "o", ms=5.5, mfc=BLUE, mec="white", mew=1.0, zorder=4)
        ax.annotate(f"{ts[-1]:.2f}", (xs[-1], ts[-1]), xytext=(-2, 6), textcoords="offset points",
                    ha="right", fontsize=7.2, fontweight="bold")
        if es is not None:
            ax.axvline(es + 0.5, color="#bdbdbd", lw=0.8, zorder=0)
            ax.text(es + 0.8, max(ts) - 0.1, "진화 탐색 →" if lang == "ko" else "ES search →",
                    fontsize=6.4, color="#444444", va="top")
        ax.set_title(ko if lang == "ko" else en, fontsize=7.6, loc="left", pad=4)
        lo, hi = min(ts + [human]), max(ts + [human])
        ax.set_ylim(lo - (hi - lo) * 0.1, hi + (hi - lo) * 0.12)
        ax.set_xlim(0.5, len(ts) + 0.8)
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.set_axisbelow(True)
        ax.set_xlabel("새 최고 기록의 차례" if lang == "ko" else "successive new bests")
    axes[0].set_ylabel("3바퀴 기록 (초)" if lang == "ko" else "3-lap time (s)")
    save(fig, f"rec_{lang}")


# ---------------------------------------------------------------- 눈이냐 손이냐
DIAG = [  # 코스, 관문 수, 화면만(eh26), 정확한 값을 준 손
    ("Railline", 39, [14, 15], [39, 39]),
    ("Race Around The Rafters", 39, [7, 5], [39, 23]),
    ("Under Pressure", 31, [2, 2], [31, 31]),
    ("Front Porch Frenzy", 46, [9, 3], [8, 8]),
]


def fig_diag(lang):
    fig, ax = plt.subplots(figsize=(3.45, 1.85))
    n = len(DIAG)
    for i, (name, g, eye, true) in enumerate(DIAG):
        y = n - 1 - i
        ax.plot([0, 100], [y, y], color="#eeeeee", lw=5, solid_capstyle="round", zorder=0)
        for k, v in enumerate(true):
            ax.plot(v / g * 100, y + 0.24 - 0.17 * k, "o", ms=5.6, mfc=ORANGE, mec="white", mew=0.9, zorder=3, alpha=0.95)
        for k, v in enumerate(eye):
            ax.plot(v / g * 100, y - 0.10 - 0.17 * k, "o", ms=5.6, mfc=BLUE, mec="white", mew=0.9, zorder=3, alpha=0.95)
    ax.set_yticks(range(n))
    ax.set_yticklabels([d[0] for d in DIAG][::-1])
    ax.tick_params(axis="y", length=0, colors="#191919")
    ax.spines["left"].set_visible(False)
    ax.set_xlim(-3, 103); ax.set_ylim(-0.62, n - 0.38)
    ax.set_xlabel("지난 게이트 (%)" if lang == "ko" else "gates passed (%)")
    h1, = ax.plot([], [], "o", ms=5.5, mfc=BLUE, mec="white", label="화면만" if lang == "ko" else "screen only")
    h2, = ax.plot([], [], "o", ms=5.5, mfc=ORANGE, mec="white",
                  label="조종망에 정확한 값" if lang == "ko" else "true state to controller")
    ax.legend(handles=[h1, h2], loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False,
              fontsize=7, handletextpad=0.2, columnspacing=1.2)
    save(fig, f"diag_{lang}")


if __name__ == "__main__":
    import sys
    kia_off = float(sys.argv[1]) if len(sys.argv) > 1 else 20.97
    for lang in ("ko", "en"):
        print(lang, fig_traj(lang))
        fig_vs(lang, kia_off); fig_rec(lang); fig_diag(lang)
