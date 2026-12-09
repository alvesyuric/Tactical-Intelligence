
import json
from pathlib import Path

import pandas as pd


MATCH_ID = 3895232

INPUT_PATH = Path(
    f"data/raw/events_{MATCH_ID}.json"
)


def main():

    with open(INPUT_PATH, "r", encoding="utf-8") as file:
        events = json.load(file)

    shots = []

    for event in events:

        if event.get("type", {}).get("name") != "Shot":
            continue

        location = event.get("location", [None, None])

        if location[0] is None:
            continue

        shots.append({
            "team": event.get("team", {}).get("name"),
            "period": event.get("period"),
            "minute": event.get("minute"),
            "x": location[0],
            "y": location[1]
        })

    df = pd.DataFrame(shots)

    first_half = df[df["period"] == 1]

    print("\nFINALIZAÇÕES — PRIMEIRO TEMPO")
    print("=" * 65)

    if first_half.empty:
        print("Nenhuma finalização encontrada.")
        return

    print(
        first_half.groupby("team")
        .agg(
            shots=("x", "count"),
            average_x=("x", "mean"),
            min_x=("x", "min"),
            max_x=("x", "max")
        )
        .round(2)
        .to_string()
    )

    print("\nDETALHAMENTO DAS FINALIZAÇÕES")
    print("-" * 65)

    print(
        first_half[
            ["team", "minute", "x", "y"]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
