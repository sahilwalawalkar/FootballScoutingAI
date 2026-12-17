# ScoutVision – Power BI build guide

A 4-page Power BI report on the 2023/24 Premier League, built from the FootballScoutingAI repo.
Allow 3–5 hours for the first build. The page designs are in the mockup; this guide shows how to build each one.

## What's in this folder

| Path | What it is |
|---|---|
| `data/*.csv` | 7 cleaned tables in a star schema (below) |
| `scripts/prep_powerbi_data.py` | Rebuilds those tables from the repo's raw files |
| `powerbi/ScoutVision_theme.json` | Colours, fonts, card and table styling |
| `powerbi/DAX_measures.md` | Every measure and calculated column, ready to paste |
| `screenshots/` | The four report pages |

### Data cleaning already done

- **Club names unified.** The repo spells two clubs differently across files ("Bournemouth" vs "AFC Bournemouth", "Brighton and Hove Albion" vs "Brighton & Hove Albion"). Without this fix those clubs don't join.
- **Abandoned match removed.** `matches_23_24.csv` has 381 rows; one is the abandoned Bournemouth v Luton game (Dec 2023), replayed in March. 380 remain.
- **Scores parsed.** Scores came as both `0 _ 3` and `2_1`; now separate goal columns.
- **Points deductions flagged.** Everton (−8) and Nottingham Forest (−4). `PointsDeduction` explains why their match points don't add up to the table.
- **Counts filled.** Goals, assists and cards were blank for players outside the source leaderboards; those are now 0. Rate stats (per-90s, %) stay blank where unknown.
- **Checked.** Points and goals rebuilt from the 760 team-match rows match the official table for all 20 clubs.

## 1 · Load the data

1. Power BI Desktop › **Get data › Text/CSV**, load all 7 files from `powerbi-dashboard/data/`.
2. In Power Query check the types: `Date` = Date, keys = Whole number, scores and percentiles = Decimal. Close & Apply.
3. **View › Themes › Browse for themes** › `powerbi/ScoutVision_theme.json`.
4. Page size: **Format page › Canvas settings › 16:9 (1280 × 720)**.

## 2 · Data model

Model view. Delete any relationships Power BI auto-detected, then create these (all **one-to-many, single direction**):

```
Dim_Team[TeamKey]      1 ─── *  Dim_Player[TeamKey]
Dim_Team[TeamKey]      1 ─── *  Fact_TeamSeason[TeamKey]
Dim_Team[TeamKey]      1 ─── *  Fact_TeamMatch[TeamKey]
Dim_Player[PlayerKey]  1 ─── *  Fact_PlayerStats[PlayerKey]
Dim_Player[PlayerKey]  1 ─── *  Fact_RoleScores[PlayerKey]
Dim_Player[PlayerKey]  1 ─── *  Fact_PlayerPercentiles[PlayerKey]
```

Hide every key column in report view (right-click › Hide). Then add the calculated columns, sort-by-column settings and measures from `powerbi/DAX_measures.md`.

Why this shape: role scores and percentiles are **unpivoted** (one row per player per role/metric). A single `Role` slicer then drives the leaderboard, and one bar chart shows any player's whole percentile profile, instead of juggling 132 wide columns.

## 3 · Look and shared layout

**Palette (subtle, paper-and-pitch):**

| Use | Colour |
|---|---|
| Page background | `#F4F2EC` warm paper |
| Visual background | `#FBFAF6`, border `#E3DFD4`, radius 4 |
| Text | `#1F2421` ink, `#5C615A` secondary |
| Accent (positive, highlights) | `#2E5A4C` pitch green |
| Negative | `#C07A5E` muted clay (text: `#9A4F36`) |
| Defenders / Midfielders / Forwards | `#6B8299` slate · `#8AA68E` sage · `#C4A062` ochre |
| Bar tracks, faint fills | `#ECE8DF` |

**Fonts:** Georgia for titles and big numbers, DIN for everything else (both are built into Power BI; the theme sets them).

Build once on page 1, then duplicate the page for the others:

- **Top bar (44 px tall):** a full-width rectangle `#FBFAF6` with a 1 px bottom border `#E3DFD4`. Text box "ScoutVision" in Georgia 14, then **Insert › Buttons › Navigator › Page navigator**, horizontal. Style it as text tabs: no fill in any state, text `#6B7068`; *Selected* state text `#1F2421`, bold, with a 2 px bottom border in `#2E5A4C` (Border › bottom only).
- **Title block:** a small uppercase label (DIN 8, letter-spaced, `#6B7068`) above a Georgia 20 headline. Slicers sit on the right as **dropdowns with no background and only a bottom border**.
- **KPI strip:** cards with background and border turned off, separated by thin vertical lines (Insert › Shapes › Line, `#E3DFD4`), with a horizontal line above and below the strip. Card value in Georgia, label in DIN caps.
- Keep 16 px between visuals and 32 px page margins.

## 4 · Page 1 – Overview

| Visual | Fields |
|---|---|
| KPI strip | `[Matches]`, `[League Goals]` (subtitle `[Goals per Match]`), and two text cards: Champions (value colour `#2E5A4C`), Golden Boot |
| Table – *Final table* | `Fact_TeamSeason[FinalPosition]`, `Dim_Team[Team]`, a `W–D–L` measure (`= SUM(Fact_TeamSeason[Wins]) & "–" & SUM(Fact_TeamSeason[Draws]) & "–" & SUM(Fact_TeamSeason[Losses])`), `GoalDifference`, `[Points]`, `[xPoints]`, and `[Points vs xPoints]` **twice**. On the first copy: Conditional formatting › **Data bars**, show bar only, positive `#2E5A4C`, negative `#C07A5E`, axis `#B9B5AA`. On the second: font colour rules ≥0 `#2E5A4C`, <0 `#9A4F36`. Sort by FinalPosition |
| Line chart – *The title race* | X: `Fact_TeamMatch[Round]`, Y: `[Cumulative Points]`, Legend: `Dim_Team[TeamShort]`, filtered to MCI, ARS, LIV. Colours MCI `#2E5A4C` (width 3), ARS `#C4A062`, LIV `#B9B5AA`. Turn the legend off and use **Series labels** at the line ends |
| Scatter – *Chance quality* | X: `[xG For]`, Y: `[xG Against]`, Values: `Dim_Team[TeamShort]`, category labels on. **Reverse the Y axis** (Y axis › Invert range) so conceding less sits higher. Analytics pane: average lines on X and Y, dashed `#D6D2C7`. Colour dots by rules: top 4 `#2E5A4C`, bottom 3 `#C07A5E`, rest `#A9A69C` (use a `Zone Colour` measure on FinalPosition) |
| Slicers | `Dim_Team[Team]`, season (static) |

## 5 · Page 2 – Scouting board

| Visual | Fields |
|---|---|
| Slicers | `Dim_Player[PositionGroup]` as **tile** style (single row; selected fill `#1F2421`, text white, unselected fill `#FBFAF6`, border `#E3DFD4`), `Dim_Team[Team]`, `Dim_Player[AgeBand]` dropdowns, `Dim_Player[Minutes]` as *Greater than or equal to* |
| 4 × Card | `[Scored Players]`, `[Avg Scouting Score]`, `[Elite Players]`, `[Young Talents]` |
| Scatter – *Age vs scouting score* | X: `Dim_Player[Age]` (Don't summarize), Y: `Dim_Player[ScoutingScore]` (Don't summarize), Values: `Dim_Player[Player]`, Legend: `PositionGroup`. Colours: Defender `#6B8299`, Midfielder `#8AA68E`, Forward `#C4A062`, marker size small, 20% transparency. Analytics pane: add an X constant line at 23 and a Y constant line at 55 (`#2E5A4C`, shade area on) to mark the young-talent zone |
| Table – *Top players* | `Player`, `Dim_Team[TeamShort]`, `PositionGroup`, `Age`, `Minutes`, `ScoutingScore`. Filter: Top N = 14 by ScoutingScore. Conditional formatting › **Data bars** on ScoutingScore (`#2E5A4C`, min 0, max 100) |
| Page filter | `Dim_Player[PositionGroup]` is not Goalkeeper; `HasScoutingScore` = 1 |

## 6 · Page 3 – Role leaderboards

| Visual | Fields |
|---|---|
| Slicers | Three tile slicers on `Fact_RoleScores[Role]`, one per position (filter each to its two roles), with a small caps label above (Defenders / Midfielders / Forwards). **Single select**, sync them (View › Sync slicers) so picking in one clears the others. Selected fill `#1F2421`, text white |
| Bar chart – *Top 10* | Y: `Dim_Player[Player]`, X: `[Role Score]`. Filter: Top N 10 by Role Score. Data labels on. Bar colour by position: slate `#4F6478`, sage `#5E7F64`, ochre `#A9843F`; Bars › Space between categories ~70% for slim bars. Dynamic title: create measure `Role Title = "Top 10 · " & SELECTEDVALUE(Fact_RoleScores[Role])` and set Title › fx to it |
| Card / multi-row card – *About this role* | `Fact_RoleScores[RolePositionGroup]`, count of players, `[Role Score]` average |
| Table – *Leaders by role* | `Fact_RoleScores[Role]`, `Dim_Player[Player]`, `[Role Score]`. Filter: Top N 1 by Role Score **per role** is awkward in a table, so instead use a measure: `Role Leader = MAXX(TOPN(1, VALUES(Dim_Player[Player]), [Role Score]), Dim_Player[Player])` with rows = Role. Edit interactions so the role slicer does **not** filter this table |

## 7 · Page 4 – Player profile (drillthrough)

1. In the page's **Drillthrough** well add `Dim_Player[Player]`. Turn "Keep all filters" off.
2. Header (no background box): Georgia 28 name, DIN subtitle in `#5C615A`, the score on the right in Georgia 40 `#2E5A4C`, an outlined “Elite” label. Cards for `[Profile Title]`, `[Profile Subtitle]` and `[Scouting Score Display]`, plus `[Score Rank in Position]`. Add a **Back** button (Insert › Buttons › Back).
3. 4 × Card: `[Goals]`, `[Assists]`, `[G+A per 90]`, `Fact_PlayerStats[PlayerOfMatchAwards]`. Use `[Goals minus xG]` in a card subtitle.
4. **Percentile profile**: clustered bar, Y: `Fact_PlayerPercentiles[Metric]`, X: `[Percentile]`, X-axis fixed 0–100. Colour › fx › Field value › `[Percentile Colour]`. Make the bars slim (inner padding ~75%). Analytics › constant line at 50 (`#9C9F97`). Small multiples or a `Category` filter if you want Creating/Shooting split.
5. **Role fit**: bar chart, Y: `Fact_RoleScores[Role]`, X: `[Role Score]`; tooltip `[Role Rank]`.
6. **Per-90 vs position average**: table with `Metric`, `[Metric Value]`, `[Position Avg Value]` and a diff measure `[Metric Value] - [Position Avg Value]` with colour rules.

Test: on page 2 right-click a scatter dot › Drill through › Player profile.

## 8 · Polish checklist

- Turn off visual headers on cards (Format › Visual header).
- Every chart title says what it shows; every axis with units is labelled.
- Tooltips: add `Age`, `Minutes`, `ScoutingScore` to the scatter tooltip.
- Rename all measures/columns to plain English; hide keys and sort-order columns.
- **View › Performance analyzer** – everything should refresh in well under a second.
- **File › Export › PDF** for a quick share, and screenshots of each page for the README.

## 9 · Notes for the README / portfolio

- Percentiles and scores are relative to positional peers in this one season, not universal ratings.
- Goalkeepers are excluded from scoring: the repo builds no keeper metrics, and saves data exists for only 19 of the 27 keepers.
- 35 outfield players have no scouting score because too few of their metrics were available.
