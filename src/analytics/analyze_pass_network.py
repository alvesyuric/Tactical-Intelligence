
from pathlib import Path

import pandas as pd


MATCH_ID = 3895232

INPUT_PATH = Path(
    f"data/processed/passes_{MATCH_ID}.csv"
)

OUTPUT_EDGES = Path(
    f"data/processed/pass_network_edges_{MATCH_ID}.csv"
)

OUTPUT_PLAYERS = Path(
    f"data/processed/pass_network_players_{MATCH_ID}.csv"
)


def load_passes():
    return pd.read_csv(INPUT_PATH)


def build_network(df, team_name):

    # Seleciona somente a equipe desejada
    team_passes = df[
        df["team"] == team_name
    ].copy()

    # Identifica passes completados
    team_passes["completed"] = (
    team_passes["pass_outcome"].isna()
    )

    # Mantém somente passes completados
    completed = team_passes[
    team_passes["completed"]
    ].copy()

    # Remove registros sem jogador de origem ou destino
    completed = completed.dropna(
        subset=["player", "recipient"]
    )

    # Agrupa as conexões entre jogadores
    edges = (
        completed
        .groupby(["player", "recipient"])
        .size()
        .reset_index(name="passes")
        .sort_values("passes", ascending=False)
    )

    # Calcula passes realizados por jogador
    outgoing = (
        completed
        .groupby("player")
        .size()
        .rename("passes_made")
    )

    # Calcula passes recebidos por jogador
    incoming = (
        completed
        .groupby("recipient")
        .size()
        .rename("passes_received")
    )

    # Junta os indicadores
    players = pd.concat(
        [outgoing, incoming],
        axis=1
    ).fillna(0)

    players["total_involvements"] = (
        players["passes_made"]
        + players["passes_received"]
    )

    players = (
        players
        .sort_values(
            "total_involvements",
            ascending=False
        )
        .reset_index(names="player")
    )

    return edges, players


def main():

    df = load_passes()

    team_name = "Bayer Leverkusen"

    edges, players = build_network(
        df,
        team_name
    )

    OUTPUT_EDGES.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    edges.to_csv(
        OUTPUT_EDGES,
        index=False,
        encoding="utf-8-sig"
    )

    players.to_csv(
        OUTPUT_PLAYERS,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nREDE DE PASSES — BAYER LEVERKUSEN")
    print("=" * 65)

    print("\nJOGADORES COM MAIOR PARTICIPAÇÃO")
    print(players.head(10).to_string(index=False))

    print("\nCONEXÕES MAIS UTILIZADAS")
    print(edges.head(15).to_string(index=False))

    print("\nARQUIVOS GERADOS:")
    print(OUTPUT_EDGES)
    print(OUTPUT_PLAYERS)


if __name__ == "__main__":
    main()
