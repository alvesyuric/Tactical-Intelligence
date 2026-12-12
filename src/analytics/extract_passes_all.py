import json
from pathlib import Path

import numpy as np
import pandas as pd

# Reaproveita a extração já validada
from analyze_passes import extract_passes


# ============================================================
# CONFIGURAÇÕES
# ============================================================

COMPETITION_ID = 9      # 1. Bundesliga
SEASON_ID = 281         # 2023/2024
TEAM = "Bayer Leverkusen"

RAW_DIR = Path("data/raw")

MATCHES_PATH = RAW_DIR / f"matches_{COMPETITION_ID}_{SEASON_ID}.json"

PASSES_OUTPUT_PATH = Path("data/processed/passes_all.csv")
MATCHES_OUTPUT_PATH = Path("data/processed/matches.csv")

# Conferência contra o resultado já validado
REFERENCE_MATCH_ID = 3895232
REFERENCE_COMPLETED_FIRST_HALF = 220

METADATA_COLUMNS = [
    "match_id", "match_date", "match_week",
    "team", "opponent", "venue",
]


# ============================================================
# CARREGAMENTO
# ============================================================

def load_matches():
    """Lê a lista de partidas e mantém as da equipe."""

    if not MATCHES_PATH.exists():
        raise FileNotFoundError(
            f"{MATCHES_PATH} não encontrado. Execute antes "
            "src/ingestion/download_statsbomb.py"
        )

    with open(MATCHES_PATH, "r", encoding="utf-8") as file:
        matches = json.load(file)

    rows = []

    for match in matches:

        home = match["home_team"]["home_team_name"]
        away = match["away_team"]["away_team_name"]

        if TEAM not in (home, away):
            continue

        rows.append({
            "match_id": match["match_id"],
            "match_date": match["match_date"],
            "match_week": match.get("match_week"),
            "home_team": home,
            "away_team": away,
            "home_score": match["home_score"],
            "away_score": match["away_score"],
        })

    return (
        pd.DataFrame(rows)
        .sort_values("match_date")
        .reset_index(drop=True)
    )


def load_events(match_id):
    """Carrega os eventos de uma partida."""

    path = RAW_DIR / f"events_{match_id}.json"

    if not path.exists():
        raise FileNotFoundError(
            f"{path} não encontrado. Execute antes "
            "src/ingestion/download_statsbomb.py"
        )

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


# ============================================================
# EXTRAÇÃO
# ============================================================

def extract_match_passes(match):
    """Extrai os passes de uma partida, das duas equipes."""

    passes = extract_passes(load_events(match.match_id))

    is_home = passes["team"] == match.home_team

    passes["match_id"] = match.match_id
    passes["match_date"] = match.match_date
    passes["match_week"] = match.match_week

    # Adversário e local em relação à equipe que realizou o passe
    passes["opponent"] = np.where(
        is_home, match.away_team, match.home_team
    )
    passes["venue"] = np.where(is_home, "Home", "Away")

    return passes


def build_passes_dataset(matches):

    frames = [
        extract_match_passes(match)
        for match in matches.itertuples(index=False)
    ]

    df = pd.concat(frames, ignore_index=True)

    other_columns = [
        column for column in df.columns
        if column not in METADATA_COLUMNS
    ]

    return df[METADATA_COLUMNS + other_columns]


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    matches = load_matches()
    df = build_passes_dataset(matches)

    PASSES_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    df.to_csv(PASSES_OUTPUT_PATH, index=False, encoding="utf-8-sig")
    matches.to_csv(MATCHES_OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\nTACTICAL INTELLIGENCE")
    print("=" * 70)
    print("EXTRAÇÃO DE PASSES — TODAS AS PARTIDAS")
    print("=" * 70)
    print(f"Partidas: {df['match_id'].nunique()}")
    print(f"Passes extraídos: {len(df)}")
    print(f"Arquivo de passes: {PASSES_OUTPUT_PATH}")
    print(f"Arquivo de partidas: {MATCHES_OUTPUT_PATH}")

    print("\nPASSES POR PERÍODO")
    print("-" * 70)
    print(df["period"].value_counts().sort_index().to_string())

    print("\nPASSES POR TIPO")
    print("-" * 70)
    print(df["pass_type"].value_counts().to_string())

    missing_coordinates = int(
        df[["start_x", "start_y", "end_x", "end_y"]]
        .isna().any(axis=1).sum()
    )
    print(f"\nPasses sem coordenadas completas: {missing_coordinates}")

    print("\nPASSES POR PARTIDA")
    print("-" * 70)

    df["side"] = np.where(df["team"] == TEAM, "team", "opponent")

    per_match = (
        df.groupby(["match_date", "match_id", "side"])
        .size()
        .unstack(fill_value=0)
        .rename(columns={
            "team": TEAM,
            "opponent": "Adversário"
        })
    )

    print(per_match.to_string())

    print("\nCONFERÊNCIA COM O RESULTADO JÁ VALIDADO")
    print("-" * 70)

    reference = df[
        (df["match_id"] == REFERENCE_MATCH_ID) &
        (df["team"] == TEAM) &
        (df["period"] == 1) &
        (df["pass_outcome"].isna())
    ].dropna(subset=["start_x", "start_y", "end_x", "end_y"])

    status = (
        "OK" if len(reference) == REFERENCE_COMPLETED_FIRST_HALF
        else "DIVERGENTE"
    )

    print(
        f"Partida {REFERENCE_MATCH_ID}, 1º tempo, passes completos: "
        f"{len(reference)} (esperado {REFERENCE_COMPLETED_FIRST_HALF}) "
        f"-> {status}"
    )


if __name__ == "__main__":
    main()