
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from mplsoccer import Pitch


# Configurações
MATCH_ID = 3895232
TEAM = "Bayer Leverkusen"
PERIOD = 1

INPUT_PATH = Path(
    f"data/processed/passes_{MATCH_ID}.csv"
)

OUTPUT_PATH = Path(
    f"data/processed/pass_network_{MATCH_ID}_first_half.png"
)


def load_data():
    """Carrega os passes e prepara os dados."""

    df = pd.read_csv(INPUT_PATH)

    required_columns = [
        "team", "player", "recipient", "period",
        "pass_outcome", "start_x", "start_y"
    ]

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Colunas ausentes no CSV: {missing}"
        )

    # Seleciona equipe e primeiro tempo
    df = df[
        (df["team"] == TEAM) &
        (df["period"] == PERIOD)
    ].copy()

    # Um passe sem outcome registrado é considerado completo
    df["completed"] = df["pass_outcome"].isna()

    return df


def prepare_network(df):

    # Posições médias aproximadas dos jogadores:
    # média das coordenadas de origem dos passes
    positions = (
        df.dropna(subset=["player", "start_x", "start_y"])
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

    # Agrupa as conexões
    edges = (
        completed
        .groupby(["player", "recipient"])
        .size()
        .reset_index(name="passes")
    )

    # Remove conexões caso não exista posição calculada
    edges = edges[
        edges["player"].isin(positions.index) &
        edges["recipient"].isin(positions.index)
    ].copy()

    # Participação dos jogadores na rede
    outgoing = (
        completed.groupby("player")
        .size()
        .rename("passes_made")
    )

    incoming = (
        completed.groupby("recipient")
        .size()
        .rename("passes_received")
    )

    involvement = pd.concat(
        [outgoing, incoming],
        axis=1
    ).fillna(0)

    involvement["total"] = (
        involvement["passes_made"] +
        involvement["passes_received"]
    )

    return positions, edges, involvement


def plot_network(positions, edges, involvement):

    pitch = Pitch(
        pitch_type="statsbomb",
        pitch_color="#f8fafc",
        line_color="#64748b"
    )

    fig, ax = pitch.draw(figsize=(15, 10))

    # Desenha as conexões entre os jogadores
    max_passes = edges["passes"].max()

    for _, edge in edges.iterrows():

        origin = positions.loc[edge["player"]]
        destination = positions.loc[edge["recipient"]]

        # Espessura proporcional à quantidade de passes
        line_width = 0.7 + (
            edge["passes"] / max_passes
        ) * 4.5

        ax.plot(
            [origin["x"], destination["x"]],
            [origin["y"], destination["y"]],
            linewidth=line_width,
            color="#3985D6",
            alpha=0.45,
            zorder=2
        )

    # Desenha os jogadores
    node_data = involvement.reindex(
        positions.index
    ).fillna(0)

    max_involvement = node_data["total"].max()

    node_sizes = (
        250 +
        node_data["total"] / max_involvement * 900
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

    # Identificação dos jogadores
    for player, position in positions.iterrows():

        # Utiliza o último sobrenome para facilitar a leitura
        label = player.split()[-1]

        ax.annotate(
            label,
            (position["x"], position["y"]),
            xytext=(0, 12),
            textcoords="offset points",
            ha="center",
            fontsize=9,
            fontweight="bold",
            color="#172554",
            zorder=4
        )

    fig.suptitle(
        "Bayer Leverkusen | Rede de Passes",
        fontsize=18,
        fontweight="bold",
        y=0.96
    )

    ax.set_title(
        "Bundesliga 2023/2024 | "
        "Bayer Leverkusen x Bayern Munich | "
        "Primeiro tempo",
        fontsize=11,
        pad=15
    )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    plt.savefig(
        OUTPUT_PATH,
        dpi=300,
        bbox_inches="tight"
    )

    print(f"\nVisualização salva em: {OUTPUT_PATH}")

    plt.show()


def main():

    df = load_data()

    if df.empty:
        raise ValueError(
            "Nenhum passe encontrado para a equipe e período."
        )

    positions, edges, involvement = prepare_network(df)

    if edges.empty:
        raise ValueError(
            "Não existem conexões suficientes para desenhar a rede."
        )

    print("\nRESUMO DA REDE")
    print("=" * 50)
    print(f"Equipe: {TEAM}")
    print(f"Período: {PERIOD}")
    print(f"Passes registrados: {len(df)}")
    print(f"Conexões entre jogadores: {len(edges)}")
    print(f"Jogadores posicionados: {len(positions)}")

    print("\nCONEXÕES MAIS FREQUENTES")
    print(
        edges.sort_values(
            "passes",
            ascending=False
        ).head(10).to_string(index=False)
    )

    plot_network(
        positions,
        edges,
        involvement
    )


if __name__ == "__main__":
    main()
