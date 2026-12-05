
import json
from pathlib import Path

import requests


COMPETITION_ID = 9
SEASON_ID = 281

URL = (
    "https://raw.githubusercontent.com/"
    "hudl/open-data/master/data/matches/"
    f"{COMPETITION_ID}/{SEASON_ID}.json"
)

OUTPUT_PATH = Path(
    f"data/raw/matches_{COMPETITION_ID}_{SEASON_ID}.json"
)


def fetch_matches():
    print("Conectando à base de dados da StatsBomb...")

    response = requests.get(URL, timeout=30)
    response.raise_for_status()

    matches = response.json()

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(
            matches,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\nDownload concluído!")
    print(f"Total de partidas: {len(matches)}")
    print(f"Arquivo salvo em: {OUTPUT_PATH}")


if __name__ == "__main__":
    fetch_matches()
