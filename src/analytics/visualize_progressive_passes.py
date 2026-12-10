from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from mplsoccer import Pitch


# ============================================================
# CONFIGURAÇÕES
# ============================================================

MATCH_ID = 3895232
TEAM = "Bayer Leverkusen"

INPUT_PATH = Path(
    f"data/processed/progressive_passes_{MATCH_ID}.csv"
)

OUTPUT_PATH = Path(
    f"data/processed/progressive_pass_map_{MATCH_ID}_v2.png"
)

COLOR_FORWARD = "#3985D6"   # jogo corrido, avançou no eixo X
COLOR_LATERAL = "#F28C28"   # jogo corrido, sem avanço em X
COLOR_DEAD_BALL = "#94A3B8" # bola parada


# ============================================================
# CARREGAMENTO
# ============================================================

def load_data():

    df = pd.read_csv(INPUT_PATH)

    required_columns = [
        "player", "start_x", "start_y", "end_x", "end_y",
        "progression", "play_category"
    ]

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Colunas ausentes no CSV: {missing}. "
            "Execute novamente "
            "src/analytics/analyze_progressive_passes.py"
        )

    if "team" in df.columns:
        df = df[df["team"] == TEAM]

    df = df.dropna(subset=required_columns).copy()

    df["x_gain"] = df["end_x"] - df["start_x"]
    df["advances_x"] = df["x_gain"] > 0

    return df


# ============================================================
# DIAGNÓSTICO
# ============================================================

def print_diagnostics(df):

    open_play = df[df["play_category"] == "Open Play"]
    dead_ball = df[df["play_category"] == "Dead Ball"]

    lateral = open_play[~open_play["advances_x"]]

    print("\nDIAGNÓSTICO DO MAPA")
    print("=" * 60)
    print(f"Total de passes progressivos: {len(df)}")
    print(f"Jogo corrido: {len(open_play)}")
    print(f"  Com avanço em X (azul): {int(open_play['advances_x'].sum())}")
    print(f"  Sem avanço em X (laranja): {len(lateral)}")
    print(f"Bola parada (cinza): {len(dead_ball)}")

    if not lateral.empty:
        columns = [
            column for column in
            ["player", "minute", "second", "pass_type",
             "start_x", "start_y", "end_x", "end_y", "progression"]
            if column in lateral.columns
        ]

        print("\nJOGO CORRIDO SEM AVANÇO EM X")
        print("-" * 60)
        print(lateral[columns].round(1).to_string(index=False))


# ============================================================
# VISUALIZAÇÃO
# ============================================================

def draw_arrows(pitch, ax, data, color, alpha, zorder, max_progression):

    for _, row in data.iterrows():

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
            alpha=alpha,
            zorder=zorder
        )

        pitch.scatter(
            row["start_x"], row["start_y"],
            ax=ax,
            s=22,
            color=color,
            edgecolors="white",
            linewidths=0.8,
            alpha=alpha,
            zorder=zorder + 1
        )


def plot_map(df):

    pitch = Pitch(
        pitch_type="statsbomb",
        pitch_color="#f8fafc",
        line_color="#64748b"
    )

    fig, ax = pitch.draw(figsize=(14, 9))

    max_progression = df["progression"].max()

    dead_ball = df[df["play_category"] == "Dead Ball"]
    open_play = df[df["play_category"] == "Open Play"]

    # Bola parada ao fundo
    draw_arrows(
        pitch, ax, dead_ball,
        COLOR_DEAD_BALL, 0.7, 2, max_progression
    )

    # Jogo corrido
    draw_arrows(
        pitch, ax, open_play[open_play["advances_x"]],
        COLOR_FORWARD, 0.8, 4, max_progression
    )

    draw_arrows(
        pitch, ax, open_play[~open_play["advances_x"]],
        COLOR_LATERAL, 0.9, 4, max_progression
    )

    legend_items = [
        Line2D([0], [0], color=COLOR_FORWARD, lw=3,
               label="Jogo corrido, avanço em X"),
        Line2D([0], [0], color=COLOR_LATERAL, lw=3,
               label="Jogo corrido, sem avanço em X"),
        Line2D([0], [0], color=COLOR_DEAD_BALL, lw=3,
               label="Bola parada"),
    ]

    ax.legend(
        handles=legend_items,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.03),
        ncol=3,
        frameon=False,
        fontsize=10
    )

    ax.text(
        0.5, -0.11,
        f"{len(open_play)} passes em jogo corrido + "
        f"{len(dead_ball)} de bola parada | "
        "Espessura: progressão em direção ao gol",
        transform=ax.transAxes,
        ha="center",
        fontsize=9,
        color="#475569"
    )

    fig.suptitle(
        "TACTICAL INTELLIGENCE | PROGRESSIVE PASSES",
        fontsize=18,
        fontweight="bold",
        y=0.99
    )

    ax.set_title(
        f"{TEAM} | Bundesliga 2023/2024 | Primeiro tempo | "
        "Ataque da esquerda para a direita",
        fontsize=11,
        pad=12
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    plt.savefig(OUTPUT_PATH, dpi=300, bbox_inches="tight")

    print(f"\nMapa salvo em: {OUTPUT_PATH}")

    plt.show()


def main():

    df = load_data()

    if df.empty:
        raise ValueError("Nenhum passe progressivo encontrado.")

    print_diagnostics(df)
    plot_map(df)


if __name__ == "__main__":
    main()