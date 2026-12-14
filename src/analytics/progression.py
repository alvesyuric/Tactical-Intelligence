from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURAÇÕES COMPARTILHADAS
# ============================================================

TEAM = "Bayer Leverkusen"

PASSES_PATH = Path("data/processed/passes_all.csv")
MATCHES_PATH = Path("data/processed/matches.csv")

# Coordenadas do centro do gol adversário (StatsBomb, 120 x 80).
# Cada equipe tem as coordenadas normalizadas para atacar em
# direção a x = 120, então o mesmo ponto vale para os dois times.
GOAL_X = 120
GOAL_Y = 40

# Limites de progressão em unidades aproximadas
THRESHOLD_OWN_HALF = 12
THRESHOLD_CROSSING_HALF = 6
THRESHOLD_OPPONENT_HALF = 3

# Tipos de passe considerados bola parada.
# Recovery e Interception são jogo corrido.
DEAD_BALL_TYPES = [
    "Corner",
    "Throw-in",
    "Free Kick",
    "Goal Kick",
    "Kick Off"
]

REQUIRED_COLUMNS = [
    "match_id", "match_date", "team", "opponent", "venue",
    "player", "recipient", "period", "minute", "second",
    "pass_outcome", "pass_type",
    "start_x", "start_y", "end_x", "end_y"
]


# ============================================================
# CARREGAMENTO
# ============================================================

def load_completed_passes(path=PASSES_PATH):
    """Carrega os passes completos, com coordenadas, de todas as partidas."""

    df = pd.read_csv(path, encoding="utf-8-sig")

    missing = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Colunas ausentes no CSV: {missing}. Execute "
            "src/analytics/extract_passes_all.py"
        )

    # Passe sem outcome registrado é considerado completo
    df = df[df["pass_outcome"].isna()].copy()

    df = df.dropna(
        subset=["start_x", "start_y", "end_x", "end_y"]
    ).copy()

    return df


# ============================================================
# CLASSIFICAÇÃO
# ============================================================

def calculate_goal_distance(x, y):

    return np.sqrt(
        (GOAL_X - x) ** 2 +
        (GOAL_Y - y) ** 2
    )


def classify_progressive_passes(df):
    """Marca os passes progressivos e a categoria (jogo corrido ou bola parada)."""

    df = df.copy()

    df["start_goal_distance"] = calculate_goal_distance(
        df["start_x"], df["start_y"]
    )

    df["end_goal_distance"] = calculate_goal_distance(
        df["end_x"], df["end_y"]
    )

    # Quanto o passe aproximou a bola do gol
    df["progression"] = (
        df["start_goal_distance"] - df["end_goal_distance"]
    )

    # Avanço puro no eixo X (usado em comparações de métrica)
    df["x_gain"] = df["end_x"] - df["start_x"]

    df["required_progression"] = np.select(
        [
            (df["start_x"] < 60) & (df["end_x"] < 60),
            (df["start_x"] < 60) & (df["end_x"] >= 60),
            (df["start_x"] >= 60) & (df["end_x"] >= 60)
        ],
        [
            THRESHOLD_OWN_HALF,
            THRESHOLD_CROSSING_HALF,
            THRESHOLD_OPPONENT_HALF
        ],
        default=np.inf
    )

    df["is_progressive"] = (
        df["progression"] >= df["required_progression"]
    )

    df["play_category"] = np.where(
        df["pass_type"].isin(DEAD_BALL_TYPES),
        "Dead Ball",
        "Open Play"
    )

    return df

# ============================================================
# CORREDORES
# ============================================================

# Largura do campo StatsBomb (eixo y)
PITCH_WIDTH = 80

# Perspectiva de quem ataca para x = 120:
# y baixo = lado esquerdo, y alto = lado direito
CORRIDORS = ["Esquerdo", "Central", "Direito"]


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