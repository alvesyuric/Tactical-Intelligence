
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
PERIOD = 1

# Oculta conexões com menos passes que este valor
MIN_PASSES = 5

INPUT_PATH = Path(
    f"data/processed/passes_{MATCH_ID}.csv"
)

OUTPUT_PATH = Path(
    f"data/processed/pass_network_{MATCH_ID}_first_half_v2.png"
)


# ============================================================
# CARREGAMENTO DOS DADOS
# ============================================================

def load_data():
    """Carrega os passes e prepara os dados."""

    df = pd.read_csv(INPUT_PATH)

    required_columns = [
        "team",
        "player",
        "recipient",
        "period",
        "pass_outcome",
        "start_x",
        "start_y"
    ]

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Colunas ausentes no CSV: {missing}"
        )

    # Filtra equipe e período
    df = df[
        (df["team"] == TEAM) &
        (df["period"] == PERIOD)
    ].copy()

    # Identifica passes completos
    df["completed"] = df["pass_outcome"].isna()

    return df


# ============================================================
# PREPARAÇÃO DA REDE
# ============================================================

def prepare_network(df):

    # Posição média aproximada:
    # média das coordenadas de origem dos passes
    positions = (
        df.dropna(
            subset=["player", "start_x", "start_y"]
        )
        .groupby("player")
        .agg(
            x=("start_x", "mean"),
            y=("start_y", "mean")
        )
    )

    # Somente passes completos com destinatário identificado
    completed = df[
        (df["completed"]) &
        (df["recipient"].notna())
    ].copy()

    # Agrupa as conexões entre jogadores
    edges = (
        completed
        .groupby(["player", "recipient"])
        .size()
        .reset_index(name="passes")
    )

    # Remove conexões sem posição calculada
    edges = edges[
        edges["player"].isin(positions.index) &
        edges["recipient"].isin(positions.index)
    ].copy()

    # Passes realizados
    outgoing = (
        completed
        .groupby("player")
        .size()
        .rename("passes_made")
    )

    # Passes recebidos
    incoming = (
        completed
        .groupby("recipient")
        .size()
        .rename("passes_received")
    )

    # Junta os indicadores
    involvement = pd.concat(
        [outgoing, incoming],
        axis=1
    ).fillna(0)

    involvement["total"] = (
        involvement["passes_made"] +
        involvement["passes_received"]
    )

    return positions, edges, involvement


# ============================================================
# IDENTIFICAÇÃO DOS JOGADORES
# ============================================================

def get_player_label(player):

    # Evita sobrenomes incorretos ou pouco informativos
    labels = {
        "Alejandro Grimaldo García": "Grimaldo",
        "Piero Martín Hincapié Reyna": "Hincapié",
        "Edmond Fayçal Tapsoba": "Tapsoba"
    }

    if player in labels:
        return labels[player]

    return player.split()[-1]


# ============================================================
# VISUALIZAÇÃO
# ============================================================

def plot_network(positions, edges, involvement):

    # Filtra conexões pouco frequentes
    visible_edges = edges[
        edges["passes"] >= MIN_PASSES
    ].copy()

    if visible_edges.empty:
        raise ValueError(
            "Nenhuma conexão atende ao filtro MIN_PASSES."
        )

    # Cria o campo
    pitch = Pitch(
        pitch_type="statsbomb",
        pitch_color="#f8fafc",
        line_color="#64748b"
    )

    fig, ax = pitch.draw(figsize=(16, 11))

    # --------------------------------------------------------
    # CONEXÕES DIRECIONAIS
    # --------------------------------------------------------

    max_passes = visible_edges["passes"].max()

    for _, edge in visible_edges.iterrows():

        origin = positions.loc[edge["player"]]
        destination = positions.loc[edge["recipient"]]

        # Espessura proporcional à quantidade de passes
        line_width = (
            0.8 +
            (edge["passes"] / max_passes) * 3.5
        )

        ax.annotate(
            "",
            xy=(destination["x"], destination["y"]),
            xytext=(origin["x"], origin["y"]),
            arrowprops={
                "arrowstyle": "-|>",
                "color": "#3985D6",
                "linewidth": line_width,
                "alpha": 0.55,
                "shrinkA": 12,
                "shrinkB": 12,
                "mutation_scale": 13,
                "connectionstyle": "arc3,rad=0.05"
            },
            zorder=2
        )

    # --------------------------------------------------------
    # JOGADORES
    # --------------------------------------------------------

    node_data = involvement.reindex(
        positions.index
    ).fillna(0)

    max_involvement = node_data["total"].max()

    node_sizes = (
        250 +
        node_data["total"] / max_involvement * 850
    )

    ax.scatter(
        positions["x"],
        positions["y"],
        s=node_sizes,
        color="#269B75",
        edgecolors="white",
        linewidths=2,
        zorder=3
    )

    # --------------------------------------------------------
    # RÓTULOS
    # --------------------------------------------------------

    for player, position in positions.iterrows():

        label = get_player_label(player)

        ax.annotate(
            label,
            (position["x"], position["y"]),
            xytext=(0, 13),
            textcoords="offset points",
            ha="center",
            fontsize=9,
            fontweight="bold",
            color="#172554",
            zorder=4
        )

    # --------------------------------------------------------
    # LEGENDA
    # --------------------------------------------------------

    legend_elements = [
        Line2D(
            [0], [0],
            color="#3985D6",
            linewidth=2.5,
            label="Passe entre jogadores"
        ),
        Line2D(
            [0], [0],
            marker="o",
            color="w",
            markerfacecolor="#269B75",
            markeredgecolor="white",
            markersize=12,
            label="Jogador"
        )
    ]

    ax.legend(
        handles=legend_elements,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.035),
        ncol=2,
        frameon=False,
        fontsize=10
    )

    # --------------------------------------------------------
    # TÍTULOS
    # --------------------------------------------------------

    fig.suptitle(
        "TACTICAL INTELLIGENCE | PASS NETWORK",
        fontsize=17,
        fontweight="bold",
        y=0.98
    )

    ax.set_title(
        "Bayer Leverkusen x Bayern Munich | "
        "Bundesliga 2023/2024 | Primeiro tempo",
        fontsize=11,
        pad=18
    )

    fig.text(
        0.5,
        0.035,
        f"Tamanho dos nós: participação na rede | "
        f"Espessura das setas: quantidade de passes | "
        f"Filtro: mínimo de {MIN_PASSES} passes",
        ha="center",
        fontsize=9,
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
        f"\nVisualização salva em: {OUTPUT_PATH}"
    )

    plt.show()


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    df = load_data()

    if df.empty:
        raise ValueError(
            "Nenhum passe encontrado para equipe e período."
        )

    positions, edges, involvement = prepare_network(df)

    if edges.empty:
        raise ValueError(
            "Não existem conexões suficientes para desenhar a rede."
        )

    visible_edges = edges[
        edges["passes"] >= MIN_PASSES
    ]

    print("\nTACTICAL INTELLIGENCE")
    print("=" * 60)
    print("ANÁLISE DA REDE DE PASSES")
    print("=" * 60)

    print(f"Equipe: {TEAM}")
    print(f"Período: {PERIOD}")
    print(f"Passes registrados: {len(df)}")
    print(f"Conexões totais: {len(edges)}")
    print(f"Conexões exibidas: {len(visible_edges)}")
    print(f"Jogadores posicionados: {len(positions)}")

    print("\nCONEXÕES MAIS FREQUENTES")

    print(
        edges.sort_values(
            "passes",
            ascending=False
        ).head(10).to_string(index=False)
    )

    print("\nJOGADORES MAIS PARTICIPATIVOS")

    print(
        involvement.sort_values(
            "total",
            ascending=False
        ).head(10).to_string()
    )

    plot_network(
        positions,
        edges,
        involvement
    )


if __name__ == "__main__":
    main()
