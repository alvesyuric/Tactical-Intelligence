from pathlib import Path

import numpy as np
import pandas as pd

from progression import (
    CORRIDORS,
    TEAM,
    assign_corridor,
    classify_progressive_passes,
    load_completed_passes,
)


# ============================================================
# CONFIGURAÇÕES
# ============================================================

REFERENCE_MATCH_ID = 3895232

BOOTSTRAP_SAMPLES = 10000
RANDOM_SEED = 42

OUTPUT_DIR = Path("data/processed")

SUMMARY_OUTPUT_PATH = OUTPUT_DIR / "season_corridor_summary.csv"
MATCH_SHARES_OUTPUT_PATH = OUTPUT_DIR / "match_corridor_shares.csv"


# ============================================================
# PREPARAÇÃO
# ============================================================

def prepare(df):
    """Jogo corrido, com corredor de origem e destino."""

    open_play = df[df["play_category"] == "Open Play"].copy()

    open_play["side"] = np.where(
        open_play["team"] == TEAM, "team", "opponent"
    )

    open_play["origin_corridor"] = assign_corridor(open_play["start_y"])
    open_play["destination_corridor"] = assign_corridor(open_play["end_y"])

    # Mesmos limites da regra original, aplicados ao avanço em X
    open_play["is_progressive_x"] = (
        open_play["x_gain"] >= open_play["required_progression"]
    )

    return open_play


# ============================================================
# RESUMO POR CORREDOR
# ============================================================

def summarize_corridors(passes):

    total_completed = len(passes)
    total_progressive = int(passes["is_progressive"].sum())
    total_progression = passes.loc[
        passes["is_progressive"], "progression"
    ].sum()

    rows = []

    for corridor in CORRIDORS:

        subset = passes[passes["origin_corridor"] == corridor]
        progressive = subset[subset["is_progressive"]]

        completed = len(subset)

        rows.append({
            "corridor": corridor,
            "completed_passes": completed,
            "share_of_completed": completed / total_completed * 100,
            "progressive_passes": len(progressive),
            "progressive_x_passes": int(subset["is_progressive_x"].sum()),
            "share_of_progressive": len(progressive) / total_progressive * 100,
            "share_of_progression": (
                progressive["progression"].sum() / total_progression * 100
            ),
            "progressive_rate": (
                len(progressive) / completed * 100 if completed else 0
            ),
            "progressive_x_rate": (
                subset["is_progressive_x"].sum() / completed * 100
                if completed else 0
            ),
        })

    return pd.DataFrame(rows).set_index("corridor")


def print_wide_vs_central(summary):
    """Compara a taxa do corredor central com a dos laterais."""

    wide = summary.loc[["Esquerdo", "Direito"]]
    central = summary.loc["Central"]

    for label, column in [
        ("Distância", "progressive_passes"),
        ("Avanço em X", "progressive_x_passes"),
    ]:
        wide_rate = (
            wide[column].sum() / wide["completed_passes"].sum() * 100
        )
        central_rate = central[column] / central["completed_passes"] * 100

        print(
            f"  {label}: laterais {wide_rate:.2f}% | "
            f"central {central_rate:.2f}% | "
            f"diferença {wide_rate - central_rate:.2f} p.p."
        )


# ============================================================
# VARIAÇÃO ENTRE PARTIDAS
# ============================================================

def match_shares(team_passes):
    """Parcela de cada corredor nos progressivos, partida a partida."""

    progressive = team_passes[team_passes["is_progressive"]]

    counts = (
        pd.crosstab(
            progressive["match_id"], progressive["origin_corridor"]
        )
        .reindex(columns=CORRIDORS, fill_value=0)
    )

    return counts.div(counts.sum(axis=1), axis=0) * 100


def bootstrap_mean_interval(values):
    """Intervalo de 95% da média de cada coluna, reamostrando partidas."""

    rng = np.random.default_rng(RANDOM_SEED)

    n_matches = len(values)

    indices = rng.integers(0, n_matches, size=(BOOTSTRAP_SAMPLES, n_matches))
    samples = values[indices].mean(axis=1)

    return np.percentile(samples, [2.5, 97.5], axis=0)


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    df = classify_progressive_passes(load_completed_passes())
    open_play = prepare(df)

    team = open_play[open_play["side"] == "team"]
    opponent = open_play[open_play["side"] == "opponent"]

    team_summary = summarize_corridors(team)
    opponent_summary = summarize_corridors(opponent)

    shares = match_shares(team)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    pd.concat(
        {TEAM: team_summary, "Adversários": opponent_summary},
        names=["side"]
    ).to_csv(SUMMARY_OUTPUT_PATH, encoding="utf-8-sig")

    shares.to_csv(MATCH_SHARES_OUTPUT_PATH, encoding="utf-8-sig")

    print("\nTACTICAL INTELLIGENCE")
    print("=" * 70)
    print("PROGRESSÃO POR CORREDOR — TEMPORADA (JOGO CORRIDO)")
    print("=" * 70)
    print(f"Partidas: {open_play['match_id'].nunique()}")

    columns = [
        "completed_passes", "share_of_completed",
        "progressive_passes", "share_of_progressive",
        "share_of_progression", "progressive_rate",
        "progressive_x_rate"
    ]

    for label, summary in [
        (TEAM, team_summary),
        ("ADVERSÁRIOS", opponent_summary)
    ]:
        print(f"\n{label}")
        print("-" * 70)
        print(summary[columns].round(1).to_string())

        print("\nCorredor central x laterais (taxa de progressão):")
        print_wide_vs_central(summary)

    # --------------------------------------------------------
    # MOVIMENTO ENTRE CORREDORES
    # --------------------------------------------------------

    print("\nPROGRESSÕES QUE TERMINAM NO MESMO CORREDOR")
    print("-" * 70)

    for label, passes in [(TEAM, team), ("Adversários", opponent)]:

        progressive = passes[passes["is_progressive"]]

        same = (
            progressive["origin_corridor"]
            == progressive["destination_corridor"]
        ).mean() * 100

        print(f"{label}: {same:.1f}%")

    # --------------------------------------------------------
    # VARIAÇÃO ENTRE PARTIDAS
    # --------------------------------------------------------

    print(
        f"\nPARCELA DE CADA CORREDOR NOS PROGRESSIVOS DO {TEAM.upper()}, "
        "POR PARTIDA (%)"
    )
    print("-" * 70)

    low, high = bootstrap_mean_interval(shares.to_numpy())

    variation = pd.DataFrame({
        "média": shares.mean(),
        "desvio": shares.std(),
        "mín": shares.min(),
        "máx": shares.max(),
        "IC95 inf": low,
        "IC95 sup": high,
    })

    print(variation.round(1).to_string())

    # --------------------------------------------------------
    # PARTIDA DE REFERÊNCIA
    # --------------------------------------------------------

    print(f"\nPARTIDA {REFERENCE_MATCH_ID} (PARTIDA INTEIRA) x MÉDIA DA TEMPORADA")
    print("-" * 70)

    comparison = pd.DataFrame({
        "partida": shares.loc[REFERENCE_MATCH_ID],
        "média temporada": shares.mean(),
    })

    print(comparison.round(1).to_string())

    print("\nARQUIVOS GERADOS")
    print("-" * 70)
    print(SUMMARY_OUTPUT_PATH)
    print(MATCH_SHARES_OUTPUT_PATH)


if __name__ == "__main__":
    main()