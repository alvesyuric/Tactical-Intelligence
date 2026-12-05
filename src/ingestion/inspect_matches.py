
import json
from pathlib import Path


FILE_PATH = Path("data/raw/matches_9_281.json")


def inspect_matches():
    with open(FILE_PATH, "r", encoding="utf-8") as file:
        matches = json.load(file)

    print("\nPARTIDAS — BUNDESLIGA 2023/2024")
    print("=" * 85)

    for match in matches:
        match_id = match.get("match_id")
        match_date = match.get("match_date")

        home_team = match.get("home_team", {}).get(
            "home_team_name", "Desconhecido"
        )

        away_team = match.get("away_team", {}).get(
            "away_team_name", "Desconhecido"
        )

        print(
            f"ID: {match_id} | "
            f"Data: {match_date} | "
            f"{home_team} x {away_team}"
        )

    print("=" * 85)
    print(f"Total de partidas: {len(matches)}")


if __name__ == "__main__":
    inspect_matches()
