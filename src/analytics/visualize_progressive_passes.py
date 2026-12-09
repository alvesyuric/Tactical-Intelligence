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
    f"data/processed/progressive_pass_map_{MATCH_ID}.png"
)

COLOR_FORWARD = "#3985D6"   # avançou no eixo X
COLOR_LATERAL = "#F28C28"   # progressivo pelo critério, sem avanço em X


# ============================================================
# CARREGAMENTO
# ============================================================

def load_data():
    """Carrega os passes progressivos e calcula o avanço em X."""

    df = pd.read_csv(INPUT_PATH)

    required_columns = [
        "player", "start_x", "start_y", "end_x", "end_y"
    ]

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(f"Colunas ausentes no CSV: {missing}")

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

    total = len(df)
    forward = int(df["advances_x"].sum())
    lateral = total - forward

    print("\nDIAGNÓSTICO DOS PASSES PROGRESSIVOS")
    print("=" * 60)
    print(f"Total: {total}")
    print(f"Com avanço no eixo X (azul): {forward}")
    print(f"Sem avanço no eixo X (laranja): {lateral}")

    if total:
        print(f"Percentual laranja: {lateral / total * 100:.2f}%")

    if lateral:
        columns = [
            column for column in
            ["player", "minute", "second",
             "start_x", "start_y", "end_x", "end_y", "x_gain"]
            if column in df.columns
        ]

        print("\nPASSES SEM AVANÇO NO EIXO X")
        print("-" * 60)
        print(
            df.loc[~df["advances_x"], columns]
            .round(1)
            .to_string(index=False)
        )

    print("\nAVANÇO MÉDIO EM X (apenas passes azuis)")
    print("-" * 60)
    print(round(df.loc[df["advances_x"], "x_gain"].mean(), 2))


# ============================================================
# VISUALIZAÇÃO
# ============================================================

def plot_map(df):

    pitch = Pitch(
        pitch_type="statsbomb",
        pitch_color="#f8fafc",
        line_color="#64748b"
    )

    fig, ax = pitch.draw(figsize=(14, 9))

    for advances_x, color in [
        (True, COLOR_FORWARD),
        (False, COLOR_LATERAL)
    ]:
        subset = df[df["advances_x"] == advances_x]

        if subset.empty:
            continue

        pitch.arrows(
            subset["start_x"], subset["start_y"],
            subset["end_x"], subset["end_y"],
            ax=ax,
            color=color,
            width=2,
            headwidth=4,
            headlength=4,
            alpha=0.8,
            zorder=3
        )

        pitch.scatter(
            subset["start_x"], subset["start_y"],
            ax=ax,
            s=25,
            color=color,
            edgecolors="white",
            linewidths=0.8,
            zorder=4
        )

    legend_items = [
        Line2D([0], [0], color=COLOR_FORWARD, lw=3,
               label="Progressivo com avanço em X"),
        Line2D([0], [0], color=COLOR_LATERAL, lw=3,
               label="Progressivo sem avanço em X"),
    ]

    ax.legend(
        handles=legend_items,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.06),
        ncol=2,
        frameon=False,
        fontsize=10
    )

    fig.suptitle(
        f"{TEAM} | Passes Progressivos",
        fontsize=18,
        fontweight="bold",
        y=0.98
    )

    ax.set_title(
        f"Primeiro tempo | {len(df)} passes | "
        "Ataque da esquerda para a direita",
        fontsize=11,
        pad=12
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    plt.savefig(OUTPUT_PATH, dpi=300, bbox_inches="tight")

    print(f"\nVisualização salva em: {OUTPUT_PATH}")

    plt.show()


def main():

    df = load_data()

    if df.empty:
        raise ValueError("Nenhum passe progressivo encontrado.")

    print_diagnostics(df)
    plot_map(df)


if __name__ == "__main__":
    main()