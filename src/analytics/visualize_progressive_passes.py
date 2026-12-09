
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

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


# ============================================================
# CARREGAMENTO
# ============================================================

def load_data():

    df = pd.read_csv(INPUT_PATH)

    required_columns = [
        "player",
        "recipient",
        "start_x",
        "start_y",
        "end_x",
        "end_y",
        "progression"
    ]

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Colunas ausentes: {missing}"
        )

    return df


# ============================================================
# VISUALIZAÇÃO
# ============================================================

def plot_progressive_passes(df):

    pitch = Pitch(
        pitch_type="statsbomb",
        pitch_color="#f8fafc",
        line_color="#64748b"
    )

    fig, ax = pitch.draw(figsize=(16, 10))

    max_progression = df["progression"].max()

    for _, row in df.iterrows():

        start_x = row["start_x"]
        start_y = row["start_y"]

        end_x = row["end_x"]
        end_y = row["end_y"]

        progression = row["progression"]

        # Identifica se houve avanço no eixo X
        moved_forward = end_x > start_x

        # Azul: avanço no eixo X
        # Laranja: aproximação do gol sem avanço no eixo X
        color = (
            "#2563eb"
            if moved_forward
            else "#f59e0b"
        )

        # Espessura proporcional à progressão
        linewidth = (
            1.0 +
            (progression / max_progression) * 2.5
        )

        ax.annotate(
            "",
            xy=(end_x, end_y),
            xytext=(start_x, start_y),
            arrowprops={
                "arrowstyle": "-|>",
                "color": color,
                "linewidth": linewidth,
                "alpha": 0.55,
                "shrinkA": 0,
                "shrinkB": 0,
                "mutation_scale": 12
            },
            zorder=2
        )

    # --------------------------------------------------------
    # LEGENDA
    # --------------------------------------------------------

    legend_elements = [
        Line2D(
            [0], [0],
            color="#2563eb",
            linewidth=2.5,
            label="Passe com avanço no eixo X"
        ),
        Line2D(
            [0], [0],
            color="#f59e0b",
            linewidth=2.5,
            label="Progressão sem avanço no eixo X"
        )
    ]

    ax.legend(
        handles=legend_elements,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.035),
        ncol=2,
        frameon=False
    )

    # --------------------------------------------------------
    # TÍTULOS
    # --------------------------------------------------------

    fig.suptitle(
        "TACTICAL INTELLIGENCE | PROGRESSIVE PASSES",
        fontsize=17,
        fontweight="bold",
        y=0.97
    )

    ax.set_title(
        "Bayer Leverkusen | Bundesliga 2023/2024 | "
        "Primeiro tempo",
        fontsize=11,
        pad=15
    )

    fig.text(
        0.5,
        0.035,
        f"Total de passes progressivos: {len(df)} | "
        "Espessura: intensidade da progressão",
        ha="center",
        fontsize=10,
        color="#475569"
    )

    fig.subplots_adjust(
        top=0.88,
        bottom=0.12
    )

    # --------------------------------------------------------
    # EXPORTAÇÃO
    # --------------------------------------------------------

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    plt.savefig(
        OUTPUT_PATH,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    print(
        f"\nMapa salvo em: {OUTPUT_PATH}"
    )

    plt.show()


# ============================================================
# DIAGNÓSTICO
# ============================================================

def print_diagnostics(df):

    # Diferença entre X final e X inicial
    df = df.copy()

    df["delta_x"] = (
        df["end_x"] - df["start_x"]
    )

    forward = df[df["delta_x"] > 0]
    no_forward = df[df["delta_x"] <= 0]

    print("\nDIAGNÓSTICO DA PROGRESSÃO")
    print("=" * 60)

    print(f"Total de passes: {len(df)}")

    print(
        f"Com avanço no eixo X: {len(forward)}"
    )

    print(
        f"Sem avanço no eixo X: {len(no_forward)}"
    )

    print("\nPASSES COM PROGRESSÃO E SEM AVANÇO EM X")

    if not no_forward.empty:

        print(
            no_forward[
                [
                    "player",
                    "recipient",
                    "start_x",
                    "end_x",
                    "start_y",
                    "end_y",
                    "progression"
                ]
            ].round(2).to_string(index=False)
        )


# ============================================================
# EXECUÇÃO
# ============================================================

def main():

    df = load_data()

    if df.empty:
        raise ValueError(
            "Nenhum passe progressivo encontrado."
        )

    print_diagnostics(df)

    plot_progressive_passes(df)


if __name__ == "__main__":
    main()
