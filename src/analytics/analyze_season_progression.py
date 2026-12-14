from pathlib import Path

import numpy as np
import pandas as pd

from progression import (
    MATCHES_PATH,
    TEAM,
    classify_progressive_passes,
    load_completed_passes,
)


# ============================================================
# CONFIGURAÇÕES
# ============================================================

# Conferência contra o resultado já validado de uma partida
REFERENCE_MATCH_ID = 3895232
REFERENCE_EXPECTED = {
    "completed_all": 220,
    "progressive_all": 51,
    "completed_open_play": 201,
    "progressive_open_play": 41,
}

# Mínimo de passes completos em jogo corrido para entrar no ranking
MIN_COMPLETED_PASSES = 200

BOOTSTRAP_SAMPLES = 10000
RANDOM_SEED = 42

OUTPUT_DIR = Path("data/processed")

PROGRESSIVE_OUTPUT_PATH = OUTPUT_DIR / "progressive_passes_all.csv"
MATCH_SUMMARY_OUTPUT_PATH = OUTPUT_DIR / "match_progression_summary.csv"
PLAYER_OUTPUT_PATH = OUTPUT_DIR / "player_progression_summary.csv"


# ============================================================
# CONFERÊNCIA COM O RESULTADO VALIDADO
# ============================================================

def check_reference(df):

    reference = df[
        (df["match_id"] == REFERENCE_MATCH_ID) &
        (df["team"] == TEAM) &
        (df["period"] == 1)
    ]

    open_play = reference[reference["play_category"] == "Open Play"]

    observed = {
        "completed_all": len(reference),
        "progressive_all": int(reference["is_progressive"].sum()),
        "completed_open_play": len(open_play),
        "progressive_open_play": int(open_play["is_progressive"].sum()),
    }

    print("\nCONFERÊNCIA COM O RESULTADO JÁ VALIDADO")
    print("-" * 70)
    print(f"Partida {REFERENCE_MATCH_ID}, 1º tempo, {TEAM}")

    all_ok = True

    for key, expected in REFERENCE_EXPECTED.items():

        status = "OK" if observed[key] == expected else "DIVERGENTE"
        all_ok = all_ok and observed[key] == expected

        print(
            f"  {key}: {observed[key]} (esperado {expected}) -> {status}"
        )

    return all_ok


# ============================================================
# RESUMO POR PARTIDA
# ============================================================

def load_match_info():
    """Dados da partida do ponto de vista da equipe."""

    matches = pd.read_csv(MATCHES_PATH, encoding="utf-8-sig")

    is_home = matches["home_team"] == TEAM

    matches["opponent"] = np.where(
        is_home, matches["away_team"], matches["home_team"]
    )
    matches["venue"] = np.where(is_home, "Home", "Away")

    goals_for = np.where(
        is_home, matches["home_score"], matches["away_score"]
    )
    goals_against = np.where(
        is_home, matches["away_score"], matches["home_score"]
    )

    matches["result"] = [
        f"{gf}-{ga}" for gf, ga in zip(goals_for, goals_against)
    ]

    return matches[
        ["match_id", "match_date", "opponent", "venue", "result"]
    ]


def summarize_matches(open_play):
    """Uma linha por partida: equipe x adversário, só jogo corrido."""

    stats = (
        open_play
        .assign(side=np.where(open_play["team"] == TEAM, "team", "opponent"))
        .groupby(["match_id", "side"])
        .agg(
            completed_passes=("player", "size"),
            progressive_passes=("is_progressive", "sum")
        )
        .reset_index()
    )

    stats["progressive_rate"] = (
        stats["progressive_passes"] / stats["completed_passes"] * 100
    )

    wide = stats.pivot(
        index="match_id",
        columns="side",
        values=["completed_passes", "progressive_passes", "progressive_rate"]
    )

    wide.columns = [f"{side}_{metric}" for metric, side in wide.columns]
    wide = wide.reset_index()

    summary = load_match_info().merge(wide, on="match_id")

    summary["rate_difference"] = (
        summary["team_progressive_rate"]
        - summary["opponent_progressive_rate"]
    )

    return summary.sort_values("match_date").reset_index(drop=True)


def bootstrap_mean_interval(values):
    """Intervalo de 95% da média, reamostrando as partidas."""

    rng = np.random.default_rng(RANDOM_SEED)

    samples = rng.choice(
        values,
        size=(BOOTSTRAP_SAMPLES, len(values)),
        replace=True
    ).mean(axis=1)

    return np.percentile(samples, [2.5, 97.5])


# ============================================================
# RANKING DE JOGADORES
# ============================================================

def summarize_players(open_play):

    team_passes = open_play[open_play["team"] == TEAM]

    players = (
        team_passes.groupby("player")
        .agg(
            completed_passes=("player", "size"),
            progressive_passes=("is_progressive", "sum"),
            matches_with_passes=("match_id", "nunique")
        )
    )

    players["progressive_rate"] = (
        players["progressive_passes"] / players["completed_passes"] * 100
    )

    players["progressive_per_match"] = (
        players["progressive_passes"] / players["matches_with_passes"]
    )

    average_progression = (
        team_passes[team_passes["is_progressive"]]
        .groupby("player")["progression"]
        .mean()
        .rename("average_progression")
    )

    players = players.join(average_progression)
    players["average_progression"] = players["average_progression"].fillna(0)

    return players.sort_values("progressive_passes", ascending=False)


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    df = classify_progressive_passes(load_completed_passes())

    print("\nTACTICAL INTELLIGENCE")
    print("=" * 70)
    print("PROGRESSÃO — TEMPORADA COMPLETA")
    print("=" * 70)
    print(f"Equipe: {TEAM}")
    print(f"Partidas: {df['match_id'].nunique()}")
    print(f"Passes completos (ambas as equipes): {len(df)}")

    if not check_reference(df):
        raise SystemExit(
            "\nA conferência divergiu do resultado validado. "
            "Interrompendo antes de gerar resultados."
        )

    open_play = df[df["play_category"] == "Open Play"]

    summary = summarize_matches(open_play)
    players = summarize_players(open_play)

    # Salva os arquivos
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df[df["is_progressive"]].to_csv(
        PROGRESSIVE_OUTPUT_PATH, index=False, encoding="utf-8-sig"
    )
    summary.to_csv(
        MATCH_SUMMARY_OUTPUT_PATH, index=False, encoding="utf-8-sig"
    )
    players.to_csv(PLAYER_OUTPUT_PATH, encoding="utf-8-sig")

    # --------------------------------------------------------
    # RESULTADOS POR PARTIDA
    # --------------------------------------------------------

    print("\nPOR PARTIDA (JOGO CORRIDO)")
    print("-" * 70)

    columns = [
        "match_date", "opponent", "venue", "result",
        "team_completed_passes", "team_progressive_passes",
        "team_progressive_rate", "opponent_progressive_rate",
        "rate_difference"
    ]

    print(summary[columns].round(1).to_string(index=False))

    # --------------------------------------------------------
    # TEMPORADA: EQUIPE x ADVERSÁRIOS
    # --------------------------------------------------------

    print("\nTEMPORADA: EQUIPE x ADVERSÁRIOS (JOGO CORRIDO)")
    print("-" * 70)

    for label, prefix in [(TEAM, "team"), ("Adversários", "opponent")]:

        completed = summary[f"{prefix}_completed_passes"].sum()
        progressive = summary[f"{prefix}_progressive_passes"].sum()

        print(
            f"{label}: {int(completed)} passes completos | "
            f"{int(progressive)} progressivos | "
            f"{progressive / completed * 100:.2f}%"
        )

    differences = summary["rate_difference"].to_numpy()
    low, high = bootstrap_mean_interval(differences)

    print(
        f"\nDiferença média de taxa por partida "
        f"({TEAM} - adversário): {differences.mean():.2f} p.p."
    )
    print(f"Intervalo de 95% (bootstrap das partidas): {low:.2f} a {high:.2f}")
    print(
        f"Partidas com taxa maior que a do adversário: "
        f"{int((differences > 0).sum())} de {len(differences)}"
    )

    print(
        f"\nTaxa do {TEAM} por partida: "
        f"mín {summary['team_progressive_rate'].min():.1f}% | "
        f"média {summary['team_progressive_rate'].mean():.1f}% | "
        f"máx {summary['team_progressive_rate'].max():.1f}%"
    )

    # --------------------------------------------------------
    # BOLA PARADA
    # --------------------------------------------------------

    team_progressive = df[(df["team"] == TEAM) & df["is_progressive"]]
    dead_ball = int((team_progressive["play_category"] == "Dead Ball").sum())

    print("\nBOLA PARADA ENTRE OS PASSES PROGRESSIVOS DO TIME")
    print("-" * 70)
    print(
        f"Total: {len(team_progressive)} | bola parada: {dead_ball} "
        f"({dead_ball / len(team_progressive) * 100:.1f}%)"
    )

    # --------------------------------------------------------
    # JOGADORES
    # --------------------------------------------------------

    qualified = players[
        players["completed_passes"] >= MIN_COMPLETED_PASSES
    ]

    print(
        f"\nJOGADORES (JOGO CORRIDO, mínimo de {MIN_COMPLETED_PASSES} "
        "passes completos)"
    )
    print("-" * 70)
    print(qualified.head(15).round(2).to_string())

    print("\nARQUIVOS GERADOS")
    print("-" * 70)
    print(PROGRESSIVE_OUTPUT_PATH)
    print(MATCH_SUMMARY_OUTPUT_PATH)
    print(PLAYER_OUTPUT_PATH)


if __name__ == "__main__":
    main()