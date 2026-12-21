from pathlib import Path

import numpy as np
import pandas as pd

from progression import TEAM


# ============================================================
# CONFIGURAÇÕES
# ============================================================

MATCH_SUMMARY_PATH = Path("data/processed/match_progression_summary.csv")
OUTPUT_PATH = Path("data/processed/home_away_summary.csv")

BOOTSTRAP_SAMPLES = 10000
RANDOM_SEED = 42

# Métricas por partida comparadas entre mandante e visitante
METRICS = {
    "rate_difference": "Diferença de taxa (equipe - adversário), p.p.",
    "team_progressive_rate": "Taxa de progressão da equipe, %",
    "opponent_progressive_rate": "Taxa de progressão do adversário, %",
    "team_completed_passes": "Passes completos da equipe (jogo corrido)",
    "opponent_completed_passes": "Passes completos do adversário (jogo corrido)",
}


# ============================================================
# COMPARAÇÃO ENTRE GRUPOS
# ============================================================

def compare_groups(home, away, rng):
    """Diferença de médias com IC de 95% (bootstrap) e teste de permutação."""

    home = np.asarray(home, dtype=float)
    away = np.asarray(away, dtype=float)

    observed = home.mean() - away.mean()

    # Intervalo de 95%: reamostra cada grupo separadamente
    boot_home = rng.choice(
        home, size=(BOOTSTRAP_SAMPLES, len(home)), replace=True
    ).mean(axis=1)

    boot_away = rng.choice(
        away, size=(BOOTSTRAP_SAMPLES, len(away)), replace=True
    ).mean(axis=1)

    low, high = np.percentile(boot_home - boot_away, [2.5, 97.5])

    # Teste de permutação: embaralha os rótulos mandante/visitante
    pooled = np.concatenate([home, away])
    permuted = np.empty(BOOTSTRAP_SAMPLES)

    for index in range(BOOTSTRAP_SAMPLES):
        shuffled = rng.permutation(pooled)
        permuted[index] = (
            shuffled[:len(home)].mean() - shuffled[len(home):].mean()
        )

    p_value = float((np.abs(permuted) >= abs(observed)).mean())

    return {
        "home_mean": home.mean(),
        "away_mean": away.mean(),
        "difference": observed,
        "ci_low": low,
        "ci_high": high,
        "p_value": p_value,
    }


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    if not MATCH_SUMMARY_PATH.exists():
        raise FileNotFoundError(
            f"{MATCH_SUMMARY_PATH} não encontrado. Execute antes "
            "src/analytics/analyze_season_progression.py"
        )

    summary = pd.read_csv(MATCH_SUMMARY_PATH, encoding="utf-8-sig")

    home = summary[summary["venue"] == "Home"]
    away = summary[summary["venue"] == "Away"]

    rng = np.random.default_rng(RANDOM_SEED)

    rows = []

    for column in METRICS:
        result = compare_groups(home[column], away[column], rng)
        result["metric"] = column
        rows.append(result)

    comparison = pd.DataFrame(rows).set_index("metric")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    comparison.to_csv(OUTPUT_PATH, encoding="utf-8-sig")

    print("\nTACTICAL INTELLIGENCE")
    print("=" * 70)
    print("MANDANTE x VISITANTE (JOGO CORRIDO)")
    print("=" * 70)
    print(f"Equipe: {TEAM}")
    print(f"Partidas em casa: {len(home)} | fora: {len(away)}")

    print("\nMÉTRICAS")
    print("-" * 70)

    for column, description in METRICS.items():
        print(f"{column}: {description}")

    print("\nCOMPARAÇÃO (diferença = casa - fora)")
    print("-" * 70)
    print(comparison.round(2).to_string())

    print("\nRELAÇÃO ENTRE VOLUME DE PASSES E TAXA (34 partidas)")
    print("-" * 70)

    correlation = np.corrcoef(
        summary["team_completed_passes"],
        summary["team_progressive_rate"]
    )[0, 1]

    print(
        "Correlação entre passes completos da equipe e sua taxa "
        f"de progressão: {correlation:.2f}"
    )

    print("\nNOTAS")
    print("-" * 70)
    print("- p-valor: teste de permutação bilateral, exploratório.")
    print("- São 5 comparações; sem correção para múltiplos testes.")
    print("- Não há ajuste pela força do adversário nem pelo placar.")

    print("\nARQUIVO GERADO")
    print("-" * 70)
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()