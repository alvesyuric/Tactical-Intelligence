from pathlib import Path

import numpy as np
import pandas as pd

from analyze_progression_corridors import CORRIDORS, assign_corridor
from analyze_progressive_passes import (
    MATCH_ID,
    TEAM,
    PERIOD,
    load_data,
    classify_progressive_passes,
)


# ============================================================
# CONFIGURAÇÕES
# ============================================================

OUTPUT_PATH = Path(
    f"data/processed/progression_metric_comparison_{MATCH_ID}.csv"
)

TYPE_BOTH = "Ambos"
TYPE_ONLY_DISTANCE = "Só distância"
TYPE_ONLY_X = "Só avanço em X"
TYPE_NONE = "Nenhum"


# ============================================================
# CLASSIFICAÇÃO PELOS DOIS CRITÉRIOS
# ============================================================

def classify_both_metrics(df):
    """Aplica o critério de distância e o de avanço em X."""

    df = df.copy()

    df["origin_corridor"] = assign_corridor(df["start_y"])

    # Avanço puro no eixo X (negativo = passe para trás)
    df["x_gain"] = df["end_x"] - df["start_x"]

    # Mesmos limites da regra original, aplicados ao avanço em X
    df["is_progressive_x"] = (
        df["x_gain"] >= df["required_progression"]
    )

    df["metric_type"] = np.select(
        [
            df["is_progressive"] & df["is_progressive_x"],
            df["is_progressive"] & ~df["is_progressive_x"],
            ~df["is_progressive"] & df["is_progressive_x"],
        ],
        [TYPE_BOTH, TYPE_ONLY_DISTANCE, TYPE_ONLY_X],
        default=TYPE_NONE
    )

    return df


# ============================================================
# RESUMO POR CORREDOR
# ============================================================

def build_summary(open_play):

    rows = []

    for corridor in CORRIDORS:

        subset = open_play[open_play["origin_corridor"] == corridor]

        by_distance = subset[subset["is_progressive"]]
        by_x = subset[subset["is_progressive_x"]]

        completed = len(subset)

        rows.append({
            "corridor": corridor,
            "completed_passes": completed,
            "progressive_distance": len(by_distance),
            "rate_distance": (
                len(by_distance) / completed * 100 if completed else 0
            ),
            "progressive_x": len(by_x),
            "rate_x": (
                len(by_x) / completed * 100 if completed else 0
            ),
            "both": int((subset["metric_type"] == TYPE_BOTH).sum()),
            "only_distance": int(
                (subset["metric_type"] == TYPE_ONLY_DISTANCE).sum()
            ),
            "only_x": int(
                (subset["metric_type"] == TYPE_ONLY_X).sum()
            ),
            "total_progression_distance": by_distance["progression"].sum(),
            "total_gain_x": by_x["x_gain"].sum(),
        })

    summary = pd.DataFrame(rows).set_index("corridor")

    summary["share_distance"] = (
        summary["total_progression_distance"]
        / summary["total_progression_distance"].sum() * 100
    )

    summary["share_x"] = (
        summary["total_gain_x"]
        / summary["total_gain_x"].sum() * 100
    )

    return summary


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    df = classify_progressive_passes(load_data())

    # Métrica principal: somente jogo corrido
    open_play = df[df["play_category"] == "Open Play"].copy()
    open_play = classify_both_metrics(open_play)

    summary = build_summary(open_play)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(OUTPUT_PATH, encoding="utf-8-sig")

    print("\nTACTICAL INTELLIGENCE")
    print("=" * 70)
    print("COMPARAÇÃO DE MÉTRICAS: DISTÂNCIA AO GOL x AVANÇO EM X")
    print("=" * 70)
    print(f"Equipe: {TEAM} | Período: {PERIOD}")
    print(f"Passes completos em jogo corrido: {len(open_play)}")

    print("\nCONTAGEM E TAXA POR CORREDOR DE ORIGEM")
    print("-" * 70)
    print(
        summary[[
            "completed_passes",
            "progressive_distance", "rate_distance",
            "progressive_x", "rate_x"
        ]].round(2).to_string()
    )

    totals = open_play["metric_type"].value_counts()

    print("\nCONCORDÂNCIA ENTRE OS DOIS CRITÉRIOS (todos os corredores)")
    print("-" * 70)
    for label in [TYPE_BOTH, TYPE_ONLY_DISTANCE, TYPE_ONLY_X]:
        print(f"{label}: {int(totals.get(label, 0))}")

    print("\nPOR CORREDOR")
    print("-" * 70)
    print(
        summary[["both", "only_distance", "only_x"]].to_string()
    )

    print("\nPARCELA DA PROGRESSÃO TOTAL (%)")
    print("-" * 70)
    print(
        summary[[
            "total_progression_distance", "share_distance",
            "total_gain_x", "share_x"
        ]].round(2).to_string()
    )

    print("\nTAXA DO CORREDOR CENTRAL x CORREDORES LATERAIS")
    print("-" * 70)

    wings = summary.loc[["Esquerdo", "Direito"]]
    central = summary.loc["Central"]

    for label, column in [
        ("Distância", "progressive_distance"),
        ("Avanço em X", "progressive_x"),
    ]:
        wings_rate = (
            wings[column].sum() / wings["completed_passes"].sum() * 100
        )
        central_rate = (
            central[column] / central["completed_passes"] * 100
        )

        print(
            f"{label}: laterais {wings_rate:.2f}% | "
            f"central {central_rate:.2f}%"
        )

    print("\nPASSES PROGRESSIVOS SÓ PELA DISTÂNCIA (efeito geométrico)")
    print("-" * 70)

    only_distance = open_play[
        open_play["metric_type"] == TYPE_ONLY_DISTANCE
    ].sort_values(["origin_corridor", "minute", "second"])

    columns = [
        "origin_corridor", "player", "minute", "second",
        "start_x", "start_y", "end_x", "end_y",
        "x_gain", "progression"
    ]

    print(only_distance[columns].round(1).to_string(index=False))

    print("\nARQUIVO GERADO")
    print("-" * 70)
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()