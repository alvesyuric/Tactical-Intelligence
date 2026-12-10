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

### Data Source

Open data provided by [StatsBomb](https://github.com/statsbomb/open-data). The license requires attribution to StatsBomb as the data source in published work; check the current terms before distribution.

## Project Status

Sprint 1 - Data Engineering and Exploration

## Author

Yuri Alves