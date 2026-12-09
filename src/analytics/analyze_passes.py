
import json
from pathlib import Path

import pandas as pd


MATCH_ID = 3895232

INPUT_PATH = Path(f"data/raw/events_{MATCH_ID}.json")
OUTPUT_PATH = Path(f"data/processed/passes_{MATCH_ID}.csv")


def load_events():
    """Carrega os eventos da partida."""
    with open(INPUT_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def extract_passes(events):
    """Extrai os passes e transforma os campos em colunas."""

    passes = []

    for event in events:

        # Mantém somente eventos do tipo Pass
        if event.get("type", {}).get("name") != "Pass":
            continue

        pass_data = event.get("pass", {})

        # Coordenadas de origem e destino
        start_location = event.get("location", [None, None])
        end_location = pass_data.get(
            "end_location", [None, None]
        )

        passes.append({
            "team": event.get("team", {}).get("name"),
            "player": event.get("player", {}).get("name"),
            "period": event.get("period"),
            "recipient": pass_data.get(
                "recipient", {}
            ).get("name"),
            "minute": event.get("minute"),
            "second": event.get("second"),
            "pass_length": pass_data.get("length"),
            "pass_outcome": pass_data.get(
                "outcome", {}
            ).get("name"),
            "start_x": start_location[0],
            "start_y": start_location[1],
            "end_x": end_location[0],
            "end_y": end_location[1],
            "play_pattern": event.get(
                "play_pattern", {}
            ).get("name"),
            # Tipo do passe: Corner, Throw-in, Goal Kick, Free Kick...
            # Passe sem tipo registrado é jogo corrido
            "pass_type": pass_data.get(
                "type", {}
            ).get("name", "Open Play")
        })

    return pd.DataFrame(passes)


def analyze_passes(df):

    # Um passe sem outcome registrado é considerado completo
    df["completed"] = df["pass_outcome"].isna()

    print("\nANÁLISE GERAL DE PASSES")
    print("=" * 60)

    team_analysis = (
        df.groupby("team")
        .agg(
            total_passes=("player", "count"),
            completed_passes=("completed", "sum")
        )
    )

    team_analysis["incomplete_passes"] = (
        team_analysis["total_passes"]
        - team_analysis["completed_passes"]
    )

    team_analysis["completion_percentage"] = (
        team_analysis["completed_passes"]
        / team_analysis["total_passes"]
        * 100
    ).round(2)

    print("\nDESEMPENHO POR EQUIPE")
    print(team_analysis.to_string())

    print("\nJOGADORES COM MAIS PASSES")
    print("-" * 60)

    player_analysis = (
        df.groupby(["team", "player"])
        .size()
        .reset_index(name="total_passes")
        .sort_values(
            ["team", "total_passes"],
            ascending=[True, False]
        )
    )

    for team in player_analysis["team"].unique():
        print(f"\n{team}")

        print(
            player_analysis[
                player_analysis["team"] == team
            ].head(10).to_string(index=False)
        )

    print("\nJOGADORES QUE MAIS RECEBERAM PASSES")
    print("-" * 60)

    recipient_analysis = (
        df.dropna(subset=["recipient"])
        .groupby(["team", "recipient"])
        .size()
        .reset_index(name="passes_received")
        .sort_values(
            ["team", "passes_received"],
            ascending=[True, False]
        )
    )

    for team in recipient_analysis["team"].unique():
        print(f"\n{team}")

        print(
            recipient_analysis[
                recipient_analysis["team"] == team
            ].head(10).to_string(index=False)
        )


def main():

    events = load_events()

    df = extract_passes(events)

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"Total de passes extraídos: {len(df)}")
    print(f"Arquivo CSV salvo em: {OUTPUT_PATH}")

    analyze_passes(df)


if __name__ == "__main__":
    main()
