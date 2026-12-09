import json
from pathlib import Path

import pandas as pd


MATCH_ID = 3895232
TEAM = "Bayer Leverkusen"
PERIOD = 1

EVENTS_PATH = Path(f"data/raw/events_{MATCH_ID}.json")
PROGRESSIVE_PATH = Path(
    f"data/processed/progressive_passes_{MATCH_ID}.csv"
)


def load_pass_types():
    """Extrai todos os passes da equipe com o tipo do passe."""

    with open(EVENTS_PATH, "r", encoding="utf-8") as file:
        events = json.load(file)

    rows = []

    for event in events:

        if event.get("type", {}).get("name") != "Pass":
            continue

        if event.get("team", {}).get("name") != TEAM:
            continue

        if event.get("period") != PERIOD:
            continue

        pass_data = event.get("pass", {})

        rows.append({
            "player": event.get("player", {}).get("name"),
            "minute": event.get("minute"),
            "second": event.get("second"),
            # Passe sem "type" é jogo corrido (open play)
            "pass_type": pass_data.get("type", {}).get(
                "name", "Open Play"
            ),
            "start_x": round(event["location"][0], 1),
            "start_y": round(event["location"][1], 1),
            "end_x": round(pass_data["end_location"][0], 1),
            "end_y": round(pass_data["end_location"][1], 1),
        })

    return pd.DataFrame(rows)


def main():

    passes = load_pass_types()

    print("\nTIPOS DE PASSE — TODOS OS PASSES DO PRIMEIRO TEMPO")
    print("=" * 60)
    print(passes["pass_type"].value_counts().to_string())

    progressive = pd.read_csv(PROGRESSIVE_PATH)

    # Evita colunas duplicadas (minute_x / minute_y) no cruzamento
    progressive = progressive.drop(
        columns=["minute", "second"],
        errors="ignore"
    )

    for column in ["start_x", "start_y", "end_x", "end_y"]:
        progressive[column] = progressive[column].round(1)

    merged = progressive.merge(
        passes,
        on=["player", "start_x", "start_y", "end_x", "end_y"],
        how="left"
    )

    print("\nTIPOS DE PASSE — 51 PASSES PROGRESSIVOS")
    print("=" * 60)
    print(
        merged["pass_type"]
        .fillna("NÃO ENCONTRADO")
        .value_counts()
        .to_string()
    )

    # Recovery e Interception são jogo corrido
    dead_ball_types = [
        "Corner", "Throw-in", "Free Kick", "Goal Kick", "Kick Off"
    ]

    set_pieces = merged[merged["pass_type"].isin(dead_ball_types)]

    print("\nPASSES PROGRESSIVOS DE BOLA PARADA")
    print("-" * 60)
    print(
        set_pieces[[
            "player", "minute", "second", "pass_type",
            "start_x", "start_y", "end_x", "end_y"
        ]].to_string(index=False)
    )

    print("\nOS 4 PASSES LARANJA")
    print("-" * 60)
    orange = merged[merged["end_x"] <= merged["start_x"]]
    print(
        orange[[
            "player", "minute", "second", "pass_type",
            "start_x", "start_y", "end_x", "end_y"
        ]].to_string(index=False)
    )


if __name__ == "__main__":
    main()