
import json
from collections import Counter
from pathlib import Path


MATCH_ID = 3895232

FILE_PATH = Path(f"data/raw/events_{MATCH_ID}.json")


def inspect_events():
    with open(FILE_PATH, "r", encoding="utf-8") as file:
        events = json.load(file)

    print("\nINSPEÇÃO DOS EVENTOS")
    print("=" * 60)

    print(f"Total de eventos: {len(events)}")

    # Conta quantas vezes cada tipo de evento aparece
    event_types = Counter(
        event.get("type", {}).get("name", "Desconhecido")
        for event in events
    )

    print("\nQUANTIDADE POR TIPO DE EVENTO")
    print("-" * 60)

    for event_type, quantity in event_types.most_common():
        print(f"{event_type}: {quantity}")

    # Identifica as equipes presentes
    teams = Counter(
        event.get("team", {}).get("name", "Desconhecido")
        for event in events
    )

    print("\nEVENTOS POR EQUIPE")
    print("-" * 60)

    for team, quantity in teams.items():
        print(f"{team}: {quantity}")

    # Exibe a estrutura de um evento
    print("\nEXEMPLO DE UM EVENTO")
    print("-" * 60)

    print(json.dumps(
        events[0],
        ensure_ascii=False,
        indent=4
    ))


if __name__ == "__main__":
    inspect_events()
