# ScoutVision – DAX

Create an empty table to hold the measures (Home › Enter data, name it `_Measures`, delete the blank column once a measure is in it).
Paste each measure via **New measure**. The display folder is shown in each heading – set it in the Properties pane to keep the field list tidy.

---

## Calculated columns

Add these to `Dim_Player` (Table tools › New column).

```dax
Score Tier =
SWITCH (
    TRUE (),
    ISBLANK ( Dim_Player[ScoutingScore] ), "Not scored",
    Dim_Player[ScoutingScore] >= 70, "Elite",
    Dim_Player[ScoutingScore] >= 55, "Strong",
    Dim_Player[ScoutingScore] >= 40, "Solid",
    "Developing"
)
```

```dax
Score Tier Order =
SWITCH ( Dim_Player[Score Tier], "Elite", 1, "Strong", 2, "Solid", 3, "Developing", 4, 5 )
```

```dax
Team = RELATED ( Dim_Team[Team] )
```

Sort `Score Tier` by `Score Tier Order`, `AgeBand` by `AgeBandOrder`, `PositionGroup` by `PositionOrder`, and in `Fact_PlayerPercentiles` sort `Metric` by `MetricOrder`; in `Fact_RoleScores` sort `Role` by `RoleOrder` (Column tools › Sort by column).

---

## 1 · League

```dax
Players = COUNTROWS ( Dim_Player )
```

```dax
Scored Players =
CALCULATE ( COUNTROWS ( Dim_Player ), Dim_Player[HasScoutingScore] = 1 )
```

```dax
Clubs = DISTINCTCOUNT ( Dim_Player[TeamKey] )
```

```dax
Matches = DISTINCTCOUNT ( Fact_TeamMatch[MatchID] )
```

```dax
League Goals =
CALCULATE ( SUM ( Fact_TeamMatch[GoalsFor] ), REMOVEFILTERS ( Dim_Team ) )
```

```dax
Goals per Match = DIVIDE ( [League Goals], CALCULATE ( [Matches], REMOVEFILTERS ( Dim_Team ) ) )
```

---

## 2 · Team

```dax
Points = SUM ( Fact_TeamSeason[Points] )
```

```dax
xPoints = SUM ( Fact_TeamSeason[xPoints] )
```

```dax
Points vs xPoints = [Points] - [xPoints]
```
Use this on a bar chart sorted descending: positive = over-performed the chances they created and conceded.

```dax
xG For = SUM ( Fact_TeamSeason[xG] )
```

```dax
xG Against = SUM ( Fact_TeamSeason[xGA] )
```

```dax
xG Difference = [xG For] - [xG Against]
```

```dax
Goals For = SUM ( Fact_TeamMatch[GoalsFor] )
```

```dax
Goals Against = SUM ( Fact_TeamMatch[GoalsAgainst] )
```

```dax
Points per Game =
DIVIDE ( SUM ( Fact_TeamMatch[Points] ), COUNTROWS ( Fact_TeamMatch ) )
```

```dax
Home PPG = CALCULATE ( [Points per Game], Fact_TeamMatch[Venue] = "Home" )
```

```dax
Away PPG = CALCULATE ( [Points per Game], Fact_TeamMatch[Venue] = "Away" )
```

```dax
Win Rate =
DIVIDE (
    CALCULATE ( COUNTROWS ( Fact_TeamMatch ), Fact_TeamMatch[Result] = "W" ),
    COUNTROWS ( Fact_TeamMatch )
)
```
Format as percentage.

```dax
Cumulative Points =
VAR CurrentRound = MAX ( Fact_TeamMatch[Round] )
RETURN
    CALCULATE (
        SUM ( Fact_TeamMatch[Points] ),
        Fact_TeamMatch[Round] <= CurrentRound
    )
```
Line chart: X = `Fact_TeamMatch[Round]`, Y = this measure, Legend = `Dim_Team[TeamShort]`. Note it counts points won on the pitch, so Everton and Forest finish above their official totals (see `PointsDeduction`).

```dax
Last 5 Form =
VAR Last5 =
    TOPN ( 5, Fact_TeamMatch, Fact_TeamMatch[Date], DESC )
RETURN
    IF (
        HASONEVALUE ( Dim_Team[Team] ),
        CONCATENATEX ( Last5, Fact_TeamMatch[Result], " ", Fact_TeamMatch[Date], ASC )
    )
```

```dax
Clean Sheets = SUM ( Fact_TeamMatch[CleanSheet] )
```

---

## 3 · Scouting

```dax
Avg Scouting Score = AVERAGE ( Dim_Player[ScoutingScore] )
```

```dax
Avg Age = AVERAGE ( Dim_Player[Age] )
```

```dax
Elite Players =
CALCULATE ( COUNTROWS ( Dim_Player ), Dim_Player[Score Tier] = "Elite" )
```

```dax
Young Talents =
CALCULATE (
    COUNTROWS ( Dim_Player ),
    Dim_Player[Age] <= 23,
    Dim_Player[ScoutingScore] >= 55
)
```

Ranks ignore slicers, so a player's rank is always league-wide within their position.

```dax
Score Rank in Position =
VAR ThisGroup = SELECTEDVALUE ( Dim_Player[PositionGroup] )
VAR ThisScore = [Avg Scouting Score]
RETURN
    IF (
        HASONEVALUE ( Dim_Player[PlayerKey] ) && NOT ISBLANK ( ThisScore ),
        COUNTROWS (
            FILTER (
                ALL ( Dim_Player ),
                Dim_Player[PositionGroup] = ThisGroup
                    && Dim_Player[ScoutingScore] > ThisScore
            )
        ) + 1
    )
```

```dax
Goals = SUM ( Fact_PlayerStats[Goals] )
```

```dax
Assists = SUM ( Fact_PlayerStats[Assists] )
```

```dax
G+A per 90 =
DIVIDE ( [Goals] + [Assists], SUM ( Dim_Player[Minutes] ) ) * 90
```

```dax
Goals minus xG = [Goals] - SUM ( Fact_PlayerStats[xG] )
```
Positive = finishing above expectation.

---

## 4 · Roles

```dax
Role Score = AVERAGE ( Fact_RoleScores[RoleScore] )
```

```dax
Role Rank =
VAR ThisRole = SELECTEDVALUE ( Fact_RoleScores[Role] )
VAR ThisScore = [Role Score]
RETURN
    IF (
        HASONEVALUE ( Dim_Player[PlayerKey] ) && NOT ISBLANK ( ThisRole ) && NOT ISBLANK ( ThisScore ),
        COUNTROWS (
            FILTER (
                ALL ( Fact_RoleScores ),
                Fact_RoleScores[Role] = ThisRole
                    && Fact_RoleScores[RoleScore] > ThisScore
            )
        ) + 1
    )
```

```dax
Best Role =
VAR p = SELECTEDVALUE ( Dim_Player[PlayerKey] )
RETURN
    MAXX (
        TOPN ( 1, FILTER ( ALL ( Fact_RoleScores ), Fact_RoleScores[PlayerKey] = p ), Fact_RoleScores[RoleScore], DESC ),
        Fact_RoleScores[Role]
    )
```

---

## 4b · Overview helpers

```dax
W-D-L =
SUM ( Fact_TeamSeason[Wins] ) & "–" & SUM ( Fact_TeamSeason[Draws] ) & "–" & SUM ( Fact_TeamSeason[Losses] )
```

```dax
Zone Colour =
VAR pos = MIN ( Fact_TeamSeason[FinalPosition] )
RETURN SWITCH ( TRUE (), pos <= 4, "#2E5A4C", pos >= 18, "#C07A5E", "#A9A69C" )
```
Scatter › Markers › Colour › fx › Field value › this measure.

## 5 · Player profile (drillthrough page)

```dax
Percentile = AVERAGE ( Fact_PlayerPercentiles[Percentile] )
```

```dax
Metric Value = AVERAGE ( Fact_PlayerPercentiles[Value] )
```

```dax
Position Avg Value =
VAR ThisGroup = SELECTEDVALUE ( Dim_Player[PositionGroup] )
RETURN
    CALCULATE (
        AVERAGE ( Fact_PlayerPercentiles[Value] ),
        REMOVEFILTERS ( Dim_Player ),
        REMOVEFILTERS ( Dim_Team ),
        Dim_Player[PositionGroup] = ThisGroup
    )
```

```dax
Percentile Colour =
VAR p = [Percentile]
RETURN
    SWITCH ( TRUE (), p >= 80, "#2E5A4C", p >= 50, "#7E9A8C", "#C07A5E" )
```
Bar chart › Bars › Colour › fx › Format style *Field value* › this measure.

```dax
Profile Title =
SELECTEDVALUE ( Dim_Player[Player], "Select a player" )
```

```dax
Profile Subtitle =
IF (
    HASONEVALUE ( Dim_Player[PlayerKey] ),
    SELECTEDVALUE ( Dim_Player[Team] ) & "  ·  "
        & SELECTEDVALUE ( Dim_Player[PositionGroup] ) & "  ·  Age "
        & SELECTEDVALUE ( Dim_Player[Age] ) & "  ·  "
        & FORMAT ( SUM ( Dim_Player[Minutes] ), "#,0" ) & " mins"
)
```

```dax
Scouting Score Display =
IF ( ISBLANK ( [Avg Scouting Score] ), "n/a", FORMAT ( [Avg Scouting Score], "0.0" ) )
```
