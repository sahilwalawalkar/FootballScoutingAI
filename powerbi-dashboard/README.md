# ScoutVision · Power BI dashboard

A four-page Power BI report on the 2023/24 Premier League, built on the same data as the ScoutVision Streamlit app in this repository. It turns 339 players and 380 matches into a league overview, a filterable scouting board, tactical-role leaderboards and a drill-through player profile.

**Live demo:** [sahilwalawalkar.github.io/FootballScoutingAI](https://sahilwalawalkar.github.io/FootballScoutingAI/), an interactive web version of the four pages with working filters.

![League overview](screenshots/01-league-overview.png)

## The four pages

| Page | What it answers |
|---|---|
| **League overview** | Final table with each club's points against expected points (xPts), the title race by matchweek, and chance quality (xG created vs conceded) |
| **Scouting board** | Who stands out against their positional peers? Filter by position, club, age and minutes; scatter of age vs scouting score with a young-talent zone |
| **Role leaders** | Best fit for six tactical roles, from ball-playing defender to creative forward, filterable by club and age |
| **Player profile** | Any player's percentile profile, role fit and per-90 output against their position's average |

| Scouting board | Role leaders | Player profile |
|---|---|---|
| ![Scouting board](screenshots/02-scouting-board.png) | ![Role leaders](screenshots/03-role-leaders.png) | ![Player profile](screenshots/04-player-profile.png) |

## Findings from the data

- **Man City won by two points** (91 to Arsenal's 89), but **Liverpool created the most chances**, with 89.4 xG, the highest in the league.
- **Manchester United over-performed most:** 60 points from chances worth about 45 (+14.8 xPts). **Nottingham Forest under-performed most** (−18.5), partly because of their 4-point deduction.
- **Cole Palmer has the league's top scouting score** (87.6): 22 goals from 18.2 xG and 11 assists from 8.7 xA.
- **29 players aged 23 or under score 55+**, the "young talent" pool a recruitment team would start from.

## Data model

Seven tables in a star schema. Role scores and percentiles are unpivoted (one row per player per role or metric), so one slicer drives every role and one chart shows any player's full profile.

```mermaid
erDiagram
    Dim_Team ||--o{ Dim_Player : TeamKey
    Dim_Team ||--o{ Fact_TeamSeason : TeamKey
    Dim_Team ||--o{ Fact_TeamMatch : TeamKey
    Dim_Player ||--o{ Fact_PlayerStats : PlayerKey
    Dim_Player ||--o{ Fact_RoleScores : PlayerKey
    Dim_Player ||--o{ Fact_PlayerPercentiles : PlayerKey
```

| Table | Rows | Grain |
|---|---|---|
| `Dim_Team` | 20 | One per club |
| `Dim_Player` | 339 | One per player (900+ minutes) |
| `Fact_PlayerStats` | 339 | Season totals and per-90 stats |
| `Fact_RoleScores` | 554 | Player × tactical role |
| `Fact_PlayerPercentiles` | 2,678 | Player × metric, percentile within position |
| `Fact_TeamSeason` | 20 | Final table, xG, xPts, possession |
| `Fact_TeamMatch` | 760 | Team × match (each match from both sides) |

## Data cleaning

`scripts/prep_powerbi_data.py` builds every table from the files in `data/raw` and `data/processed`:

- **Club names unified.** Two clubs were spelled differently across files ("Bournemouth" / "AFC Bournemouth", "Brighton and Hove Albion" / "Brighton & Hove Albion") and would not have joined.
- **Abandoned match removed.** The match file has 381 rows; one is Bournemouth v Luton from December 2023, abandoned and replayed in March.
- **Scores parsed.** Scores came in two formats (`0 _ 3` and `2_1`).
- **Points deductions recorded.** Everton (−8) and Nottingham Forest (−4) earned more points on the pitch than the table shows; a `PointsDeduction` column explains the gap.
- **Validated.** Points and goals rebuilt from the 760 team-match rows match the official table for all 20 clubs.

Rebuild the tables from the repository root:

```bash
python powerbi-dashboard/scripts/prep_powerbi_data.py . powerbi-dashboard/data
```

## Build it in Power BI

[`BUILD_GUIDE.md`](BUILD_GUIDE.md) walks through loading the data, the relationships, the theme and every visual on each page. [`powerbi/DAX_measures.md`](powerbi/DAX_measures.md) has about 40 measures ready to paste, and [`powerbi/ScoutVision_theme.json`](powerbi/ScoutVision_theme.json) sets the colours and fonts.

## Limitations

- Scores and percentiles are relative to positional peers in one season, not universal ratings.
- The scouting score does not weight by minutes, so players with 900–1,500 minutes can rank high (Emerson Royal is 5th with 1,155). The scouting board's minutes filter lets you raise the bar.
- Goalkeepers are not scored: the source has no keeper metrics, and saves data exists for only 19 of 27 keepers.
- 35 outfield players have no scouting score because too few of their metrics were available.

## Folder contents

```text
powerbi-dashboard/
├── README.md
├── BUILD_GUIDE.md
├── data/            7 cleaned CSV tables
├── powerbi/         theme and DAX measures
├── screenshots/     the four report pages
└── scripts/         data preparation script
docs/                interactive web demo (GitHub Pages)
```
