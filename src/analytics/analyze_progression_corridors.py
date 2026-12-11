from pathlib import Path

import numpy as np
import pandas as pd

# Reaproveita a regra de classificação já validada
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

# Largura do campo StatsBomb (eixo y)
PITCH_WIDTH = 80

# Ordem de exibição. Perspectiva de quem ataca para x = 120:
# y baixo = lado esquerdo, y alto = lado direito
CORRIDORS = ["Esquerdo", "Central", "Direito"]

SUMMARY_OUTPUT_PATH = Path(
    f"data/processed/progression_corridors_{MATCH_ID}.csv"
)

PASSES_OUTPUT_PATH = Path(
    f"data/processed/progressive_passes_corridors_{MATCH_ID}.csv"
)


# ============================================================
# CLASSIFICAÇÃO DOS CORREDORES
# ============================================================

def assign_corridor(y):
    """Divide a largura do campo em três faixas iguais."""

    return np.select(
        [
            y < PITCH_WIDTH / 3,
            y < 2 * PITCH_WIDTH / 3
        ],
        [
            "Esquerdo",
            "Central"
        ],
        default="Direito"
    )


# ============================================================
# RESUMOS
# ============================================================

def summarize_by_origin(open_play, progressive):
    """Resumo por corredor de origem, com taxa de progressão."""

    completed = (
        open_play.groupby("origin_corridor")
        .size()
        .rename("completed_passes")
    )

    grouped = (
        progressive.groupby("origin_corridor")
        .agg(
            progressive_passes=("player", "size"),
            total_progression=("progression", "sum"),
            average_progression=("progression", "mean")
        )
    )

    summary = (
        pd.concat([completed, grouped], axis=1)
        .reindex(CORRIDORS)
        .fillna(0)
    )

    summary["progressive_rate"] = np.where(
        summary["completed_passes"] > 0,
        summary["progressive_passes"]
        / summary["completed_passes"] * 100,
        0
    )

    summary["share_of_progression"] = (
        summary["total_progression"]
        / summary["total_progression"].sum() * 100
    )

    return summary


def summarize_by_destination(progressive):
    """Resumo por corredor de destino."""

    grouped = (
        progressive.groupby("destination_corridor")
        .agg(
            progressive_passes=("player", "size"),
            total_progression=("progression", "sum")
        )
        .reindex(CORRIDORS)
        .fillna(0)
    )

    grouped["share_of_progression"] = (
        grouped["total_progression"]
        / grouped["total_progression"].sum() * 100
    )

    return grouped


def top_players_by_origin(progressive, limit=3):
    """Jogadores que mais iniciam progressões em cada corredor."""

    players = (
        progressive
        .groupby(["origin_corridor", "player"])
        .agg(
            progressive_passes=("player", "size"),
            total_progression=("progression", "sum")
        )
        .reset_index()
    )

    result = {}

    for corridor in CORRIDORS:
        result[corridor] = (
            players[players["origin_corridor"] == corridor]
            .sort_values(
                ["progressive_passes", "total_progression"],
                ascending=False
            )
            .head(limit)
            .drop(columns="origin_corridor")
        )

    return result


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    df = load_data()
    df = classify_progressive_passes(df)

    # Métrica principal: somente jogo corrido
    open_play = df[df["play_category"] == "Open Play"].copy()

    open_play["origin_corridor"] = assign_corridor(
        open_play["start_y"]
    )
    open_play["destination_corridor"] = assign_corridor(
        open_play["end_y"]
    )

    progressive = open_play[open_play["is_progressive"]].copy()

    if progressive.empty:
        raise ValueError("Nenhum passe progressivo em jogo corrido.")

    origin_summary = summarize_by_origin(open_play, progressive)
    destination_summary = summarize_by_destination(progressive)

    transitions = pd.crosstab(
        progressive["origin_corridor"],
        progressive["destination_corridor"]
    ).reindex(index=CORRIDORS, columns=CORRIDORS, fill_value=0)

    changed = int(
        (progressive["origin_corridor"]
         != progressive["destination_corridor"]).sum()
    )

    # Salva os arquivos
    SUMMARY_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    origin_summary.to_csv(SUMMARY_OUTPUT_PATH, encoding="utf-8-sig")

    progressive.to_csv(
        PASSES_OUTPUT_PATH,
        index=False,
        encoding="utf-8-sig"
    )

    # --------------------------------------------------------
    # RESULTADOS
    # --------------------------------------------------------

    print("\nTACTICAL INTELLIGENCE")
    print("=" * 65)
    print("PROGRESSÃO POR CORREDOR (JOGO CORRIDO)")
    print("=" * 65)
    print(f"Equipe: {TEAM} | Período: {PERIOD}")
    print(
        f"Passes completos: {len(open_play)} | "
        f"Progressivos: {len(progressive)}"
    )
    print(
        f"Largura de cada corredor: {PITCH_WIDTH / 3:.1f} unidades"
    )

    print("\nPOR CORREDOR DE ORIGEM")
    print("-" * 65)
    print(origin_summary.round(2).to_string())

    print("\nPOR CORREDOR DE DESTINO")
    print("-" * 65)
    print(destination_summary.round(2).to_string())

    print("\nORIGEM (linhas) x DESTINO (colunas)")
    print("-" * 65)
    print(transitions.to_string())
    print(
        f"\nPassagens que mudaram de corredor: {changed} de "
        f"{len(progressive)} ({changed / len(progressive) * 100:.1f}%)"
    )

    print("\nJOGADORES QUE MAIS INICIAM PROGRESSÕES POR CORREDOR")
    print("-" * 65)

    for corridor, table in top_players_by_origin(progressive).items():
        print(f"\n{corridor}")
        print(table.round(1).to_string(index=False))

    print("\nARQUIVOS GERADOS")
    print("-" * 65)
    print(SUMMARY_OUTPUT_PATH)
    print(PASSES_OUTPUT_PATH)


if __name__ == "__main__":
    main()