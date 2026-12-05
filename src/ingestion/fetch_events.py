
import json
from pathlib import Path

import requests


MATCH_ID = 3895232

URL = (
    "https://raw.githubusercontent.com/"
    "hudl/open-data/master/data/events/"
    f"{MATCH_ID}.json"
)

OUTPUT_PATH = Path(f"data/raw/events_{MATCH_ID}.json")


def fetch_events():
    print(f"Baixando eventos da partida {MATCH_ID}...")

    response = requests.get(URL, timeout=30)
    response.raise_for_status()

    events = response.json()

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(
            events,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\nDownload concluído!")
    print(f"Total de eventos: {len(events)}")
    print(f"Arquivo salvo em: {OUTPUT_PATH}")


if __name__ == "__main__":
    fetch_events()
