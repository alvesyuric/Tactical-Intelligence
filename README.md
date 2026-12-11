# Tactical Intelligence

## About

Tactical Intelligence is a football analytics project focused on tactical behavior analysis using data science and software engineering.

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
- Matplotlib
- mplsoccer
- SQL
- PostgreSQL
- Scikit-learn
- FastAPI
- Git

## Getting Started

Create and activate a virtual environment, then install the dependencies.

```bash
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

Event data is expected at `data/raw/events_<match_id>.json` (StatsBomb Open Data). Generated files are written to `data/processed/`. Both folders are ignored by Git because they can be reproduced by the scripts.

Run the scripts from the project root, for example `python src/analytics/analyze_passes.py`. The commands for each module are listed in its section below.

## Conventions

- **Coordinates:** StatsBomb's 120 × 80 system. Event coordinates are normalized so that the team performing the action always attacks toward x = 120, so no flipping is needed between halves.
- **Left and right:** for the team attacking toward x = 120, lower y is the left side and higher y is the right side. In plots, y = 0 is at the top.
- **Completed pass:** a pass with no recorded outcome.

## Project Structure

Scripts in `src/analytics/`:

| Script | Purpose |
|---|---|
| `analyze_passes.py` | Extracts passes from the raw events and saves them as a CSV, including the pass type |
| `visualize_pass_network.py` | Pass network with direction arrows, nodes sized by involvement and a minimum-passes filter |
| `analyze_progressive_passes.py` | Classifies progressive passes and ranks players |
| `visualize_progressive_passes.py` | Map of progressive passes, open play and set pieces |
| `analyze_progression_corridors.py` | Progression by pitch corridor (left, central, right) |
| `visualize_progression_corridors.py` | Corridor map with a summary panel |
| `compare_progression_metrics.py` | Sensitivity check: distance to goal vs. advance along the x-axis |
| `inspect_pass_columns.py`, `inspect_pass_types.py`, `inspect_attack_direction.py` | Data inspection helpers |

## Progressive Pass Analysis

A module that identifies passes that significantly advance the ball toward the opponent's goal. Example: Bayer Leverkusen, first half against Bayern Munich (Bundesliga 2023/2024, match 3895232).

![Progressive Pass Map](docs/images/progressive_pass_map_3895232.png)

### Adopted Definition

A completed pass is considered **progressive** when it reduces the distance to the center of the opponent's goal, located at point (120, 40), by at least the following amount:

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
- Short passes near the goal line or the edge of the area can be classified as progressive because of the 3-unit threshold; this criterion will be reviewed.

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

- **Corridors:** the pitch width (80 units, y-axis) is divided into three equal zones of 26.7 units each: left, central and right.
- **Origin and destination:** each progressive pass is assigned to the corridor where it started and the corridor where it ended.
- **Scope:** only progressive passes from open play are included. Set pieces are excluded.
- The progressive pass rule is the same as the one described in the previous section.

### Results of the Analyzed Match

By origin corridor:

| Corridor | Completed passes | Progressive passes | Rate | Share of total progression |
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

### Metric Comparison: Distance vs. Advance Along the X-Axis

The progression rule measures distance to the center of the goal. A pass that starts wide and moves inward therefore gets credit for its lateral component, while a central pass only gets credit for moving forward. To test how much this affects the corridor comparison, the same thresholds (12, 6 and 3 units) were applied to the pure advance along the x-axis (`end_x - start_x`) for all 201 open-play completed passes.

| Corridor | Completed passes | Distance-based progressive | Rate | X-advance progressive | Rate |
|---|---:|---:|---:|---:|---:|
| Left | 90 | 19 | 21.1% | 22 | 24.4% |
| Central | 53 | 7 | 13.2% | 9 | 17.0% |
| Right | 58 | 15 | 25.9% | 16 | 27.6% |

- **Agreement:** 35 passes are progressive under both criteria, 6 only by distance and 12 only by x-advance.
- **Central vs. wide corridors:** the central corridor stays below the wide corridors under both criteria. Combined wide corridors reach 23.0% (distance) and 25.7% (x-advance), against 13.2% and 17.0% for the central corridor. The gap shrinks from 9.8 to 8.7 percentage points, so the geometric effect exists but is small.
- **Where the disagreement is:** 5 of the 6 distance-only passes start in the left corridor, 1 in the central corridor and none in the right corridor. The right corridor is the most consistent: 15 of its 16 x-advance passes are also distance-based progressive passes.
- **Distance-only passes:** several are borderline cases (for example, an advance of 11.7 units against a 12-unit threshold) and one is a low pass into the penalty area that a pure x-advance rule would miss. The distance-based rule remains the main metric; the x-advance version is used only as a sensitivity check.

The central corridor produced 9 x-advance progressive passes from 53 completed passes, against roughly 13.6 expected at the wide-corridor rate. With this sample size the difference is not conclusive.

### Limitations

- **Single match and single half:** with 41 passes distributed across three corridors, the percentages are unstable and describe this particular match rather than an established team pattern.
- **Progression measurement:** the distance-based metric favors wide passes that move diagonally inward. The comparison above suggests this effect is small in this match, but it is not zero.
- **Rigid corridor boundaries:** the boundaries are fixed at 26.7 and 53.3 units. Passes ending near them can be classified differently with small positional variations, which affects the count of passes that change corridor.

### How to Run

```bash
python src/analytics/analyze_progression_corridors.py
python src/analytics/visualize_progression_corridors.py
python src/analytics/compare_progression_metrics.py
```

## Roadmap

- Review the 3-unit threshold in the attacking half.
- Analyze the passes that advance along the x-axis but move away from the center of the goal.
- Extend the analysis to more matches and to the second half.
- Study progression links between players.

## Data Source

Open data provided by [StatsBomb](https://github.com/statsbomb/open-data). The license requires attribution to StatsBomb as the data source in published work; check the current terms before distribution.

## Project Status

Sprint 1 - Data Engineering and Exploration

## Author

Yuri Alves