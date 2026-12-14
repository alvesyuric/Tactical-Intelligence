import json
import time
import urllib.error
import urllib.request
from pathlib import Path


# ============================================================
# CONFIGURAÇÕES
# ============================================================

COMPETITION_ID = 9      # 1. Bundesliga
SEASON_ID = 281         # 2023/2024
TEAM = "Bayer Leverkusen"

BASE_URL = (
    "https://raw.githubusercontent.com/"
    "statsbomb/open-data/master/data"
)

RAW_DIR = Path("data/raw")

MATCHES_PATH = RAW_DIR / f"matches_{COMPETITION_ID}_{SEASON_ID}.json"

MAX_ATTEMPTS = 3
PAUSE_BETWEEN_DOWNLOADS = 0.5   # segundos


# ============================================================
# DOWNLOAD
# ============================================================

def fetch_bytes(url):
    """Baixa uma URL com algumas tentativas."""

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "tactical-intelligence"}
    )

    last_error = None

    for attempt in range(1, MAX_ATTEMPTS + 1):

        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()

        except (urllib.error.URLError, TimeoutError) as error:
            last_error = error
            time.sleep(2 * attempt)

    raise RuntimeError(f"Falha ao baixar {url}: {last_error}")


def download_matches():
    """Baixa a lista de partidas da competição e temporada."""

    url = f"{BASE_URL}/matches/{COMPETITION_ID}/{SEASON_ID}.json"

    data = fetch_bytes(url)
    matches = json.loads(data)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    MATCHES_PATH.write_bytes(data)

    return matches


def select_team_matches(matches):
    """Mantém as partidas em que a equipe jogou."""

    selected = [
        match for match in matches
        if TEAM in (
            match["home_team"]["home_team_name"],
            match["away_team"]["away_team_name"],
        )
    ]

    return sorted(selected, key=lambda match: match["match_date"])


def download_events(match_id):
    """Baixa os eventos de uma partida, se ainda não existirem."""

    path = RAW_DIR / f"events_{match_id}.json"

    if path.exists() and path.stat().st_size > 0:
        return "já existia"

    data = fetch_bytes(f"{BASE_URL}/events/{match_id}.json")

    # Valida o JSON antes de gravar
    json.loads(data)

    path.write_bytes(data)

    return "baixado"


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    matches = download_matches()
    team_matches = select_team_matches(matches)

    print("\nDOWNLOAD DOS DADOS — STATSBOMB OPEN DATA")
    print("=" * 70)
    print(f"Partidas na temporada: {len(matches)}")
    print(f"Partidas do {TEAM}: {len(team_matches)}")
    print(f"Lista de partidas salva em: {MATCHES_PATH}")
    print("-" * 70)

    failures = []

    for index, match in enumerate(team_matches, start=1):

        match_id = match["match_id"]

        label = (
            f"{match['match_date']} "
            f"{match['home_team']['home_team_name']} "
            f"{match['home_score']}-{match['away_score']} "
            f"{match['away_team']['away_team_name']}"
        )

        try:
            status = download_events(match_id)

        except (RuntimeError, json.JSONDecodeError) as error:
            failures.append((match_id, str(error)))
            status = "FALHOU"

        print(f"[{index:02d}/{len(team_matches)}] {match_id} | {label} | {status}")

        if status == "baixado":
            time.sleep(PAUSE_BETWEEN_DOWNLOADS)

    print("-" * 70)

    if failures:
        print(f"Falhas: {len(failures)}")
        for match_id, message in failures:
            print(f"  {match_id}: {message}")
        print("Execute o script novamente para tentar as partidas que falharam.")

    else:
        print("Todos os arquivos de eventos estão disponíveis.")


if __name__ == "__main__":
    main()