import json
from pathlib import Path


FILE_PATH = Path("data/raw/competitions.json")


def inspect_competitions():

    with open(FILE_PATH, "r", encoding="utf-8") as file:
        competitions = json.load(file)

    print("\nCOMPETIÇÕES EUROPEIAS DISPONÍVEIS")
    print("=" * 65)

    for item in competitions:

        country = item.get("country_name", "")
        competition = item.get("competition_name", "")
        season = item.get("season_name", "")

        # Exibe competições nacionais europeias
        # e competições cujo nome indica torneio europeu
        is_european = (
            country in [
                "England",
                "Spain",
                "Germany",
                "France",
                "Italy",
                "Portugal",
                "Netherlands"
            ]
            or "UEFA" in competition
        )

        if is_european:

            print(
                f"Competição: {competition} | "
                f"País: {country} | "
                f"Temporada: {season} | "
                f"Competition ID: {item['competition_id']} | "
                f"Season ID: {item['season_id']}"
            )


if __name__ == "__main__":
    inspect_competitions()