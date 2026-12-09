
import pandas as pd
import numpy as np
from pathlib import Path


# ============================================================
# CONFIGURAÇÕES
# ============================================================

MATCH_ID = 3895232
TEAM = "Bayer Leverkusen"
PERIOD = 1

# Coordenadas do centro do gol adversário
GOAL_X = 120
GOAL_Y = 40

# Limites de progressão em unidades aproximadas
THRESHOLD_OWN_HALF = 12
THRESHOLD_CROSSING_HALF = 6
THRESHOLD_OPPONENT_HALF = 3


INPUT_PATH = Path(
    f"data/processed/passes_{MATCH_ID}.csv"
)

OUTPUT_PATH = Path(
    f"data/processed/progressive_passes_{MATCH_ID}.csv"
)

PLAYER_OUTPUT_PATH = Path(
    f"data/processed/progressive_passes_players_{MATCH_ID}.csv"
)


# ============================================================
# CARREGAMENTO DOS DADOS
# ============================================================

def load_data():

    df = pd.read_csv(INPUT_PATH)

    required_columns = [
        "team",
        "player",
        "recipient",
        "period",
        "pass_outcome",
        "start_x",
        "start_y",
        "end_x",
        "end_y"
    ]

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Colunas ausentes no CSV: {missing}"
        )

    # Filtra equipe e período
    df = df[
        (df["team"] == TEAM) &
        (df["period"] == PERIOD)
    ].copy()

    # Mantém apenas passes completos
    df = df[
        df["pass_outcome"].isna()
    ].copy()

    # Remove passes sem coordenadas
    df = df.dropna(
        subset=[
            "start_x",
            "start_y",
            "end_x",
            "end_y"
        ]
    ).copy()

    return df


# ============================================================
# CÁLCULO DA DISTÂNCIA ATÉ O GOL
# ============================================================

def calculate_goal_distance(x, y):

    return np.sqrt(
        (GOAL_X - x) ** 2 +
        (GOAL_Y - y) ** 2
    )


# ============================================================
# IDENTIFICAÇÃO DOS PASSES PROGRESSIVOS
# ============================================================

def classify_progressive_passes(df):

    df = df.copy()

    # Distância da origem até o gol
    df["start_goal_distance"] = calculate_goal_distance(
        df["start_x"],
        df["start_y"]
    )

    # Distância do destino até o gol
    df["end_goal_distance"] = calculate_goal_distance(
        df["end_x"],
        df["end_y"]
    )

    # Quanto o passe aproximou a bola do gol
    df["progression"] = (
        df["start_goal_distance"] -
        df["end_goal_distance"]
    )

    # Define o limite de progressão para cada passe
    df["required_progression"] = np.select(
        [
            (df["start_x"] < 60) &
            (df["end_x"] < 60),

            (df["start_x"] < 60) &
            (df["end_x"] >= 60),

            (df["start_x"] >= 60) &
            (df["end_x"] >= 60)
        ],
        [
            THRESHOLD_OWN_HALF,
            THRESHOLD_CROSSING_HALF,
            THRESHOLD_OPPONENT_HALF
        ],
        default=np.inf
    )

    # Classifica os passes progressivos
    df["is_progressive"] = (
        df["progression"] >= df["required_progression"]
    )

    return df


# ============================================================
# ESTATÍSTICAS POR JOGADOR
# ============================================================

def calculate_player_statistics(df):

    statistics = (
        df.groupby("player")
        .agg(
            completed_passes=("player", "size"),
            progressive_passes=("is_progressive", "sum")
        )
    )

    statistics["progressive_rate"] = (
        statistics["progressive_passes"] /
        statistics["completed_passes"] * 100
    )

    progressive_only = df[
        df["is_progressive"]
    ]

    average_progression = (
        progressive_only.groupby("player")["progression"]
        .mean()
        .rename("average_progression")
    )

    statistics = statistics.join(
        average_progression
    )

    statistics["average_progression"] = (
        statistics["average_progression"].fillna(0)
    )

    statistics = statistics.sort_values(
        "progressive_passes",
        ascending=False
    )

    return statistics


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    df = load_data()

    if df.empty:
        raise ValueError(
            "Nenhum passe completo encontrado."
        )

    # Classificação
    df = classify_progressive_passes(df)

    # Separa passes progressivos
    progressive = df[
        df["is_progressive"]
    ].copy()

    # Estatísticas individuais
    player_statistics = calculate_player_statistics(df)

    # Salva os arquivos
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    progressive.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8-sig"
    )

    player_statistics.to_csv(
        PLAYER_OUTPUT_PATH,
        encoding="utf-8-sig"
    )

    # --------------------------------------------------------
    # RESULTADOS
    # --------------------------------------------------------

    total_passes = len(df)
    total_progressive = len(progressive)

    percentage = (
        total_progressive / total_passes * 100
    )

    print("\nTACTICAL INTELLIGENCE")
    print("=" * 65)
    print("PROGRESSIVE PASS ANALYZER")
    print("=" * 65)

    print(f"Equipe: {TEAM}")
    print(f"Período: {PERIOD}")

    print("\nRESULTADO GERAL")
    print("-" * 65)

    print(f"Passes completos: {total_passes}")
    print(f"Passes progressivos: {total_progressive}")
    print(f"Percentual progressivo: {percentage:.2f}%")

    print("\nRANKING DE JOGADORES")
    print("-" * 65)

    print(
        player_statistics.round(2).to_string()
    )

    print("\nARQUIVOS GERADOS")
    print("-" * 65)

    print(OUTPUT_PATH)
    print(PLAYER_OUTPUT_PATH)


if __name__ == "__main__":
    main()
