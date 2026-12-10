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

# Tipos de passe considerados bola parada.
# Recovery e Interception são jogo corrido (passe logo após
# uma recuperação ou interceptação de bola).
DEAD_BALL_TYPES = [
    "Corner",
    "Throw-in",
    "Free Kick",
    "Goal Kick",
    "Kick Off"
]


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
        "pass_type",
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
            f"Colunas ausentes no CSV: {missing}. "
            "Execute novamente src/analytics/analyze_passes.py "
            "para regenerar o CSV de passes."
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

    # Separa jogo corrido de bola parada
    df["play_category"] = np.where(
        df["pass_type"].isin(DEAD_BALL_TYPES),
        "Dead Ball",
        "Open Play"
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
        ["progressive_passes", "progressive_rate"],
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

    # Todos os passes progressivos (as duas categorias)
    progressive = df[
        df["is_progressive"]
    ].copy()

    # Divisão por categoria
    open_play = df[
        df["play_category"] == "Open Play"
    ]

    open_play_progressive = progressive[
        progressive["play_category"] == "Open Play"
    ]

    dead_ball_progressive = progressive[
        progressive["play_category"] == "Dead Ball"
    ]

    # Estatísticas individuais: somente jogo corrido
    player_statistics = calculate_player_statistics(open_play)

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

    print("\nTACTICAL INTELLIGENCE")
    print("=" * 65)
    print("PROGRESSIVE PASS ANALYZER")
    print("=" * 65)

    print(f"Equipe: {TEAM}")
    print(f"Período: {PERIOD}")

    print("\nVERIFICAÇÃO (todos os passes completos)")
    print("-" * 65)
    print(f"Passes completos: {len(df)}")
    print(f"Passes progressivos: {len(progressive)}")
    print(
        f"Percentual progressivo: "
        f"{len(progressive) / len(df) * 100:.2f}%"
    )

    print("\nRESULTADO — JOGO CORRIDO (métrica principal)")
    print("-" * 65)
    print(f"Passes completos: {len(open_play)}")
    print(f"Passes progressivos: {len(open_play_progressive)}")
    print(
        f"Percentual progressivo: "
        f"{len(open_play_progressive) / len(open_play) * 100:.2f}%"
    )

    print("\nPASSES PROGRESSIVOS DE BOLA PARADA")
    print("-" * 65)
    print(f"Quantidade: {len(dead_ball_progressive)}")

    if not dead_ball_progressive.empty:
        columns = [
            "player", "minute", "second", "pass_type",
            "start_x", "start_y", "end_x", "end_y", "progression"
        ]

        print(
            dead_ball_progressive
            .sort_values(["minute", "second"])[columns]
            .round(1)
            .to_string(index=False)
        )

    print("\nRANKING DE JOGADORES — JOGO CORRIDO")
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