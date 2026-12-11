from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from mplsoccer import Pitch

# Reaproveita as definições dos corredores
from analyze_progression_corridors import (
    CORRIDORS,
    MATCH_ID,
    PITCH_WIDTH,
    TEAM,
)


# ============================================================
# CONFIGURAÇÕES
# ============================================================

PASSES_PATH = Path(
    f"data/processed/progressive_passes_corridors_{MATCH_ID}.csv"
)

SUMMARY_PATH = Path(
    f"data/processed/progression_corridors_{MATCH_ID}.csv"
)

OUTPUT_PATH = Path(
    f"data/processed/progression_corridor_map_{MATCH_ID}.png"
)

COLORS = {
    "Esquerdo": "#3985D6",
    "Central": "#269B75",
    "Direito": "#7C3AED",
}


# ============================================================
# CARREGAMENTO
# ============================================================

def load_data():

    passes = pd.read_csv(PASSES_PATH, encoding="utf-8-sig")

    summary = pd.read_csv(
        SUMMARY_PATH,
        index_col=0,
        encoding="utf-8-sig"
    ).reindex(CORRIDORS)

    required_columns = [
        "player", "start_x", "start_y", "end_x", "end_y",
        "progression", "origin_corridor", "destination_corridor"
    ]

    missing = [
        column for column in required_columns
        if column not in passes.columns
    ]

    if missing:
        raise ValueError(
            f"Colunas ausentes no CSV: {missing}. Execute novamente "
            "src/analytics/analyze_progression_corridors.py"
        )

    return passes, summary


def fmt(value, decimals=1):
    """Formata número com vírgula decimal."""

    return f"{value:.{decimals}f}".replace(".", ",")


# ============================================================
# DESENHO DO CAMPO
# ============================================================

def draw_bands(ax):
    """Sombreia os três corredores e identifica cada um."""

    band = PITCH_WIDTH / 3

    for index, corridor in enumerate(CORRIDORS):

        y_start = index * band
        y_end = (index + 1) * band

        ax.axhspan(
            y_start, y_end,
            color=COLORS[corridor],
            alpha=0.07,
            zorder=0.7
        )

        ax.text(
            -3, (y_start + y_end) / 2,
            corridor.upper(),
            rotation=90,
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color=COLORS[corridor],
            clip_on=False
        )

    for index in (1, 2):
        ax.axhline(
            index * band,
            color="#94a3b8",
            linewidth=1,
            linestyle="--",
            zorder=0.9
        )


def draw_arrows(pitch, ax, passes):

    max_progression = passes["progression"].max()

    for _, row in passes.iterrows():

        color = COLORS[row["origin_corridor"]]

        # Espessura proporcional à progressão do passe
        width = 1.2 + (row["progression"] / max_progression) * 2.5

        pitch.arrows(
            row["start_x"], row["start_y"],
            row["end_x"], row["end_y"],
            ax=ax,
            color=color,
            width=width,
            headwidth=4,
            headlength=4,
            alpha=0.85,
            zorder=3
        )

        pitch.scatter(
            row["start_x"], row["start_y"],
            ax=ax,
            s=22,
            color=color,
            edgecolors="white",
            linewidths=0.8,
            zorder=4
        )


# ============================================================
# PAINEL DE NÚMEROS
# ============================================================

def draw_panel(ax_panel, summary):

    ax_panel.set_xlim(0, 1)
    ax_panel.set_ylim(0, 1)
    ax_panel.axis("off")

    ax_panel.text(
        0, 0.97,
        "RESUMO POR CORREDOR DE ORIGEM",
        fontsize=11,
        fontweight="bold",
        color="#1e293b",
        va="top"
    )

    # Mesma ordem vertical do campo: esquerdo no topo
    positions = [0.86, 0.57, 0.28]

    for corridor, y in zip(CORRIDORS, positions):

        row = summary.loc[corridor]
        color = COLORS[corridor]

        ax_panel.add_patch(
            Rectangle((0, y - 0.22), 0.02, 0.22, color=color)
        )

        ax_panel.text(
            0.06, y,
            corridor.upper(),
            fontsize=12,
            fontweight="bold",
            color=color,
            va="top"
        )

        lines = [
            f"{int(row['progressive_passes'])} passes progressivos",
            f"{fmt(row['share_of_progression'])}% da progressão total",
            f"Taxa: {fmt(row['progressive_rate'])}% "
            f"de {int(row['completed_passes'])} passes",
            f"Média: {fmt(row['average_progression'])} un. por passe",
        ]

        ax_panel.text(
            0.06, y - 0.05,
            "\n".join(lines),
            fontsize=10,
            color="#334155",
            va="top",
            linespacing=1.6
        )


# ============================================================
# FIGURA
# ============================================================

def plot_map(passes, summary):

    pitch = Pitch(
        pitch_type="statsbomb",
        pitch_color="#f8fafc",
        line_color="#64748b"
    )

    fig, (ax, ax_panel) = plt.subplots(
        1, 2,
        figsize=(17, 9),
        gridspec_kw={"width_ratios": [3.4, 1]}
    )

    pitch.draw(ax=ax)

    draw_bands(ax)
    draw_arrows(pitch, ax, passes)
    draw_panel(ax_panel, summary)

    legend_items = [
        Line2D([0], [0], color=COLORS[corridor], lw=3,
               label=f"Origem: {corridor}")
        for corridor in CORRIDORS
    ]

    ax.legend(
        handles=legend_items,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.02),
        ncol=3,
        frameon=False,
        fontsize=10
    )

    stayed = int(
        (passes["origin_corridor"]
         == passes["destination_corridor"]).sum()
    )

    fig.text(
        0.5, 0.97,
        "TACTICAL INTELLIGENCE | PROGRESSÃO POR CORREDOR",
        ha="center",
        fontsize=18,
        fontweight="bold"
    )

    fig.text(
        0.5, 0.925,
        f"{TEAM} | Bundesliga 2023/2024 | Primeiro tempo | "
        "Ataque da esquerda para a direita",
        ha="center",
        fontsize=11
    )

    fig.text(
        0.5, 0.02,
        f"{len(passes)} passes progressivos em jogo corrido "
        f"(bola parada excluída) | {stayed} de {len(passes)} "
        f"({fmt(stayed / len(passes) * 100)}%) terminaram no mesmo "
        "corredor | Espessura: progressão em direção ao gol",
        ha="center",
        fontsize=9,
        color="#475569"
    )

    fig.subplots_adjust(
        top=0.88, bottom=0.14, left=0.05, right=0.98, wspace=0.05
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    plt.savefig(OUTPUT_PATH, dpi=300, bbox_inches="tight")

    print(f"\nMapa salvo em: {OUTPUT_PATH}")

    plt.show()


def main():

    passes, summary = load_data()

    if passes.empty:
        raise ValueError("Nenhum passe progressivo encontrado.")

    print("\nPASSES POR CORREDOR DE ORIGEM (conferência)")
    print("-" * 60)
    print(passes["origin_corridor"].value_counts().to_string())

    plot_map(passes, summary)


if __name__ == "__main__":
    main()