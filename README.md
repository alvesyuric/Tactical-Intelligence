# Tactical Intelligence

## About

Tactical Intelligence is a football analytics
project focused on tactical behavior analysis
using data science and software engineering.

## Main Objectives

- Analyze offensive patterns
- Study ball progression
- Analyze passing networks
- Identify tactical behaviors
- Develop statistical models
- Explore machine learning applications

## Technologies

- Python
- Pandas
- NumPy
- SQL
- PostgreSQL
- Scikit-learn
- FastAPI
- Git

## Progressive Pass Analysis

A module that identifies passes that significantly advance the ball toward the opponent's goal. Example: Bayer Leverkusen, first half against Bayern Munich (Bundesliga 2023/2024, match 3895232).

![Progressive Pass Map](docs/images/progressive_pass_map_3895232.png)

### Adopted Definition

A completed pass is considered **progressive** when it reduces the distance to the center of the opponent's goal, located at point (120, 40) in StatsBomb's 120 × 80 coordinate system, by at least the following amount:

| Pass origin and destination | Minimum distance reduction |
|---|---|
| Both in the defensive half (x < 60) | 12 units |
| Origin in the defensive half, destination in the attacking half | 6 units |
| Both in the attacking half (x ≥ 60) | 3 units |

These thresholds are a project-specific adaptation and do not represent an official StatsBomb classification. Only completed passes are included in the calculation.

### Open Play and Set Pieces

Corners, throw-ins, free kicks, goal kicks, and kick-offs are classified as **set pieces** and analyzed separately. Passes following ball recoveries or interceptions are considered open play. This separation prevents a corner kick, which "progresses" approximately 30 units simply because it starts from the corner flag, from distorting the player rankings.

### Results of the Analyzed Match

| Category | Completed passes | Progressive passes | Rate |
|---|---:|---:|---:|
| Open play (main metric) | 201 | 41 | 20.40% |
| All passes | 220 | 51 | 23.18% |

Of the 51 progressive passes, 10 came from set pieces.

### Limitations

- Only one match and one half have been analyzed: differences between players are small and do not support conclusions about playing style.
- Distance is measured to the center of the goal and does not account for opposing defensive lines.
- Short passes near the goal line may be classified as progressive due to the 3-unit threshold; this criterion will be reviewed.

### How to Run

```bash
python src/analytics/analyze_passes.py
python src/analytics/analyze_progressive_passes.py
python src/analytics/visualize_progressive_passes.py
```
## Progression by Corridor

Shows where the team advanced the ball and where it went. Example: Bayer Leverkusen, first half against Bayern Munich (match 3895232).

![Progression by Corridor Map](docs/images/progression_corridor_map_3895232.png)

### Adopted Definition

- **Corridors:** The pitch width (80 units, y-axis) is divided into three equal zones of 26.7 units each. For the team attacking toward x = 120, lower y represents the left side and higher y represents the right side.
- **Origin and destination:** Each progressive pass is assigned to the corridor where it started and the corridor where it ended.
- **Scope:** Only progressive passes from open play are included. Set pieces are excluded.
- The progressive pass rule is the same as the one described in the previous section.

### Results of the Analyzed Match

By origin corridor:

| Corridor | Completed Passes | Progressive Passes | Rate | Share of Total Progression |
|---|---:|---:|---:|---:|
| Left | 90 | 19 | 21.1% | 48.2% |
| Central | 53 | 7 | 13.2% | 14.2% |
| Right | 58 | 15 | 25.9% | 37.7% |

Origin (rows) × destination (columns):

| | Left | Central | Right |
|---|---:|---:|---:|
| Left | 17 | 2 | 0 |
| Central | 0 | 6 | 1 |
| Right | 0 | 1 | 14 |

37 of the 41 progressive passes (90.2%) ended in the same corridor where they started.

### Limitations

- **Single match and single half:** With 41 passes distributed across three corridors, the percentages are unstable and describe this particular match rather than an established team pattern.
- **Progression measurement:** Progression is measured as a reduction in distance to the center of the goal. Passes originating in wide corridors and moving diagonally inward receive credit for their lateral component, whereas central passes benefit only from forward advancement. Some of the apparent advantage of the wide corridors may therefore be an artifact of the metric.
- **Rigid corridor boundaries:** The boundaries between corridors are fixed at 26.7 and 53.3. Passes ending near these boundaries may be classified differently with small positional variations.

### How to Run

```bash
python src/analytics/analyze_progression_corridors.py
python src/analytics/visualize_progression_corridors.py
```

### Data Source

Open data provided by [StatsBomb](https://github.com/statsbomb/open-data). The license requires attribution to StatsBomb as the data source in published work; check the current terms before distribution.

## Project Status

Sprint 1 - Data Engineering and Exploration

## Author

Yuri Alves