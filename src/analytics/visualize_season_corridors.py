from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from analyze_season_corridors import (
    MATCH_SHARES_OUTPUT_PATH,
    REFERENCE_MATCH_ID,
    SUMMARY_OUTPUT_PATH,
    bootstrap_mean_interval,
)
from progression import CORRIDORS, TEAM


# ============================================================
# CONFIGURAÇÕES
# ============================================================

OPPONENT_LABEL = "Adversários"

OUTPUT_PATH = Path("data/processed/season_corridor_figure.png")

# Cores dos corredores (as mesmas dos mapas anteriores)
COLORS = {
    "Esquerdo": "#3985D6",
    "Central": "#269B75",
    "Direito": "#7C3AED",
}

INK = "#1e293b"            # texto principal
INK_SOFT = "#64748b"       # texto secundário
GRID = "#e2e8f0"           # grade discreta
OPPONENT_COLOR = "#334155"


def fmt(value, decimals=1):
    """Formata número com vírgula decimal."""

    return f"{value:.{decimals}f}".replace(".", ",")


# ============================================================
# CARREGAMENTO
# ============================================================

def load_data():

    summary = pd.read_csv(
        SUMMARY_OUTPUT_PATH,
        index_col=[0, 1],
        encoding="utf-8-sig"
    )

    shares = pd.read_csv(
        MATCH_SHARES_OUTPUT_PATH,
        index_col=0,
        encoding="utf-8-sig"
    )[CORRIDORS]

    return summary, shares


# ============================================================
# ESTILO
# ============================================================

def style_axis(ax):

    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)

    ax.grid(axis="y", color=GRID, linewidth=1, zorder=0)
    ax.set_axisbelow(True)

    ax.tick_params(colors=INK_SOFT, length=0, labelsize=10)

    ax.set_xticks(range(len(CORRIDORS)))
    ax.set_xticklabels(CORRIDORS, color=INK, fontsize=11)


# ============================================================
# PAINÉIS DE TAXA (UM POR CRITÉRIO)
# ============================================================

def draw_rate_panel(ax, summary, column, title):

    team = summary.loc[TEAM, column].reindex(CORRIDORS)
    opponent = summary.loc[OPPONENT_LABEL, column].reindex(CORRIDORS)

    x = np.arange(len(CORRIDORS))

    ax.bar(
        x, team.to_numpy(),
        width=0.34,
        color=[COLORS[corridor] for corridor in CORRIDORS],
        zorder=3
    )

    ax.scatter(
        x, opponent.to_numpy(),
        marker="D", s=52,
        color=OPPONENT_COLOR,
        edgecolors="white", linewidths=1.5,
        zorder=4
    )

    # Valores escritos à direita de cada grupo
    for index, corridor in enumerate(CORRIDORS):

        top = max(team[corridor], opponent[corridor])

        ax.text(
            index + 0.22, top + 0.6,
            f"{fmt(team[corridor])}%",
            ha="left", va="bottom",
            fontsize=10, fontweight="bold", color=INK
        )

        ax.text(
            index + 0.22, top - 0.4,
            f"◆ {fmt(opponent[corridor])}%",
            ha="left", va="top",
            fontsize=9, color=INK_SOFT
        )

    ax.set_title(title, fontsize=11, color=INK, loc="left", pad=10)

    ax.set_ylim(0, 48)
    ax.set_xlim(-0.6, len(CORRIDORS) - 0.2)

    style_axis(ax)


# ============================================================
# PAINEL DE VARIAÇÃO ENTRE PARTIDAS
# ============================================================

def draw_share_panel(ax, shares):

    values = shares.to_numpy()
    means = values.mean(axis=0)
    low, high = bootstrap_mean_interval(values)

    rng = np.random.default_rng(7)

    ax.axhline(100 / 3, color=INK_SOFT, linewidth=1, linestyle="--", zorder=2)

    for index, corridor in enumerate(CORRIDORS):

        color = COLORS[corridor]

        jitter = rng.uniform(-0.2, 0.2, size=len(values))

        ax.scatter(
            index + jitter, values[:, index],
            s=24, color=color, alpha=0.35,
            edgecolors="none", zorder=3
        )

        ax.vlines(index, low[index], high[index], color=color,
                  linewidth=5, zorder=4)

        ax.scatter(
            index, means[index],
            marker="D", s=70, color=color,
            edgecolors="white", linewidths=2, zorder=5
        )

        # Partida de referência
        if REFERENCE_MATCH_ID in shares.index:
            ax.scatter(
                index, shares.loc[REFERENCE_MATCH_ID, corridor],
                s=70, facecolors="white", edgecolors=INK,
                linewidths=1.8, zorder=6
            )

    ax.set_title(
        "Parcela de cada corredor nos passes progressivos, por partida",
        fontsize=11, color=INK, loc="left", pad=10
    )

    ax.set_ylabel(
        "% dos progressivos da partida", fontsize=10, color=INK_SOFT
    )

    ax.set_ylim(0, 65)
    ax.set_xlim(-0.6, len(CORRIDORS) - 0.4)

    style_axis(ax)


# ============================================================
# FIGURA
# ============================================================

def plot_figure(summary, shares):

    fig, axes = plt.subplots(
        1, 3,
        figsize=(17, 7),
        gridspec_kw={"width_ratios": [1, 1, 1.15], "wspace": 0.28}
    )

    draw_rate_panel(
        axes[0], summary, "progressive_rate",
        "Critério: redução da distância ao gol"
    )

    draw_rate_panel(
        axes[1], summary, "progressive_x_rate",
        "Critério: avanço no eixo X"
    )

    axes[0].set_ylabel(
        "% dos passes completos que são progressivos",
        fontsize=10, color=INK_SOFT
    )

    draw_share_panel(axes[2], shares)

    legend_items = [
        Patch(color="#94a3b8", label=f"{TEAM} (barras)"),
        Line2D([0], [0], marker="D", color="none",
               markerfacecolor=OPPONENT_COLOR, markeredgecolor="white",
               markersize=8, label="Adversários nas mesmas partidas"),
        Line2D([0], [0], marker="o", color="none",
               markerfacecolor="#94a3b8", alpha=0.6, markersize=6,
               label="Uma partida"),
        Line2D([0], [0], marker="D", color=INK_SOFT, linewidth=4,
               markerfacecolor=INK_SOFT, markeredgecolor="white",
               markersize=8, label="Média e IC de 95%"),
        Line2D([0], [0], marker="o", color="none",
               markerfacecolor="white", markeredgecolor=INK,
               markeredgewidth=1.8, markersize=8,
               label=f"Partida {REFERENCE_MATCH_ID}"),
        Line2D([0], [0], color=INK_SOFT, linewidth=1, linestyle="--",
               label="Divisão igual (33,3%)"),
    ]

    fig.legend(
        handles=legend_items,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.0),
        ncol=6,
        frameon=False,
        fontsize=9.5,
        labelcolor=INK
    )

    fig.text(
        0.5, 0.965,
        "TACTICAL INTELLIGENCE | PROGRESSÃO POR CORREDOR NA TEMPORADA",
        ha="center", fontsize=18, fontweight="bold", color=INK
    )

    fig.text(
        0.5, 0.925,
        f"{TEAM} | Bundesliga 2023/2024 | "
        f"{len(shares)} partidas | Jogo corrido | "
        "Qual corredor progride mais depende do critério adotado",
        ha="center", fontsize=11, color=INK_SOFT
    )

    fig.subplots_adjust(top=0.84, bottom=0.17, left=0.06, right=0.98)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    plt.savefig(OUTPUT_PATH, dpi=300, bbox_inches="tight", facecolor="white")

    print(f"\nFigura salva em: {OUTPUT_PATH}")

    plt.show()


def main():

    summary, shares = load_data()

    print("\nTAXA DE PROGRESSÃO POR CORREDOR (conferência)")
    print("-" * 60)
    print(
        summary[["progressive_rate", "progressive_x_rate"]]
        .round(1).to_string()
    )

    plot_figure(summary, shares)


if __name__ == "__main__":
    main()