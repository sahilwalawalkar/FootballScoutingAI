"""Build the Power BI star schema for ScoutVision from the FootballScoutingAI repo.
Usage (from the repo root): python powerbi-dashboard/scripts/prep_powerbi_data.py . powerbi-dashboard/data"""
import sys, pandas as pd, numpy as np
root, out = sys.argv[1], sys.argv[2]
raw = f"{root}/data/raw"

# ---- Dim_Team: one canonical name per club ----
NAME_FIX = {"Bournemouth": "AFC Bournemouth", "Brighton and Hove Albion": "Brighton & Hove Albion"}
SHORT = {"Arsenal":"ARS","Aston Villa":"AVL","AFC Bournemouth":"BOU","Brentford":"BRE","Brighton & Hove Albion":"BHA",
 "Burnley":"BUR","Chelsea":"CHE","Crystal Palace":"CRY","Everton":"EVE","Fulham":"FUL","Liverpool":"LIV","Luton Town":"LUT",
 "Manchester City":"MCI","Manchester United":"MUN","Newcastle United":"NEW","Nottingham Forest":"NFO",
 "Sheffield United":"SHU","Tottenham Hotspur":"TOT","West Ham United":"WHU","Wolverhampton Wanderers":"WOL"}
fix = lambda s: s.replace(NAME_FIX)

tbl = pd.read_csv(f"{raw}/pl_table_2023_24.csv")
tbl["name"] = fix(tbl["name"])
assert set(tbl.name) == set(SHORT), set(tbl.name) ^ set(SHORT)
dim_team = (tbl[["name"]].rename(columns={"name": "Team"}).sort_values("Team").reset_index(drop=True))
dim_team.insert(0, "TeamKey", range(1, len(dim_team) + 1))
dim_team["TeamShort"] = dim_team.Team.map(SHORT)
key = dict(zip(dim_team.Team, dim_team.TeamKey))

# ---- Fact_TeamSeason ----
gf_ga = tbl.scoresStr.str.split("-", expand=True).astype(int)
ts = pd.DataFrame({"TeamKey": tbl.name.map(key), "FinalPosition": tbl.idx, "Played": tbl.played, "Wins": tbl.wins,
    "Draws": tbl.draws, "Losses": tbl.losses, "GoalsFor": gf_ga[0], "GoalsAgainst": gf_ga[1],
    "GoalDifference": tbl.goalConDiff, "Points": tbl.pts})
def merge_team(df, file, team_col, cols):
    t = pd.read_csv(file); t[team_col] = fix(t[team_col]); t["TeamKey"] = t[team_col].map(key)
    assert t.TeamKey.notna().all(), file
    return df.merge(t[["TeamKey"] + list(cols)].rename(columns=cols), on="TeamKey", how="left")
ts = merge_team(ts, f"{raw}/pl_table_xg_2023_24.csv", "name", {"xg": "xG", "xgConceded": "xGA", "xPoints": "xPoints"})
ts = merge_team(ts, f"{raw}/pl_table_home_2023_24.csv", "name", {"pts": "HomePoints"})
ts = merge_team(ts, f"{raw}/pl_table_away_2023_24.csv", "name", {"pts": "AwayPoints"})
p = f"{raw}/Premleg_23_24"
ts = merge_team(ts, f"{p}/possession_percentage_team.csv", "Team", {"Possession (%)": "PossessionPct"})
ts = merge_team(ts, f"{p}/team_ratings.csv", "Team", {"FotMob Team Rating": "TeamRating"})
cs = pd.read_csv(f"{p}/clean_sheet_team.csv"); cs_col = [c for c in cs.columns if c not in ("Rank","Team","Matches","Country")][0]
ts = merge_team(ts, f"{p}/clean_sheet_team.csv", "Team", {cs_col: "CleanSheets"})
ts["xG"] = ts.xG.round(2); ts["xGA"] = ts.xGA.round(2); ts["xPoints"] = ts.xPoints.round(1)

# ---- Fact_TeamMatch: one row per team per match ----
m = pd.read_csv(f"{raw}/matches_23_24.csv")
m = m[m["Match Status"].eq("Full-Time")].copy()        # drops the abandoned Bournemouth v Luton game
assert len(m) == 380
sc = m.Score.str.replace(" ", "").str.split("_", expand=True).astype(int)
m["HG"], m["AG"] = sc[0], sc[1]
m["Date"] = pd.to_datetime(m["UTC Time"]).dt.date
m = m.sort_values("UTC Time").reset_index(drop=True); m["MatchID"] = range(1, len(m) + 1)
rows = []
for venue, t, o, gf, ga in [("Home", "Home Team", "Away Team", "HG", "AG"), ("Away", "Away Team", "Home Team", "AG", "HG")]:
    rows.append(pd.DataFrame({"MatchID": m.MatchID, "Round": m.Round, "Date": m.Date, "TeamKey": fix(m[t]).map(key),
        "Opponent": fix(m[o]), "Venue": venue, "GoalsFor": m[gf], "GoalsAgainst": m[ga]}))
tm = pd.concat(rows).sort_values(["MatchID", "Venue"], ascending=[True, False]).reset_index(drop=True)
assert tm.TeamKey.notna().all()
tm["Result"] = np.select([tm.GoalsFor > tm.GoalsAgainst, tm.GoalsFor == tm.GoalsAgainst], ["W", "D"], "L")
tm["Points"] = tm.Result.map({"W": 3, "D": 1, "L": 0})
tm["CleanSheet"] = (tm.GoalsAgainst == 0).astype(int)
tm["MatchLabel"] = tm.Venue.map({"Home": "vs ", "Away": "@ "}) + tm.Opponent
# Everton (-8) and Nottingham Forest (-4) had points deducted; the official table already reflects this
earned = tm.groupby("TeamKey").Points.sum().rename("PointsOnPitch")
ts = ts.merge(earned, on="TeamKey"); ts["PointsDeduction"] = ts.PointsOnPitch - ts.Points
assert (tm.groupby("TeamKey").GoalsFor.sum().reindex(ts.TeamKey).values == ts.GoalsFor.values).all()

# ---- Players ----
d = pd.read_csv(f"{root}/data/processed/premier_league_2023_24_scouting_final.csv").copy()
d["Team"] = fix(d.Team); assert d.Team.map(key).notna().all()
d = d.sort_values(["Team", "Player"]).reset_index(drop=True)
d = d.copy(); d["PlayerKey"] = range(1, len(d) + 1)
def band(a):
    return "U21" if a <= 21 else "22-25" if a <= 25 else "26-29" if a <= 29 else "30+"
dim_player = pd.DataFrame({"PlayerKey": d.PlayerKey, "Player": d.Player, "TeamKey": d.Team.map(key),
    "Country": d.Country, "Position": d.Pos, "PositionGroup": d.Position_Group, "PositionOrder": d.Position_Group.map(
    {"Goalkeeper": 1, "Defender": 2, "Midfielder": 3, "Forward": 4}), "Age": d.Age.astype(int),
    "AgeBand": d.Age.map(band), "AgeBandOrder": d.Age.map(band).map({"U21": 1, "22-25": 2, "26-29": 3, "30+": 4}),
    "Minutes": d.Minutes, "Matches": d.Matches, "ScoutingScore": d.Scouting_Score.round(1),
    "HasScoutingScore": d.Scouting_Score.notna().astype(int), "MetricCoveragePct": d.Metric_Coverage_Pct,
    "FotMobRating": d["FotMob Rating"]})

STAT = {"Goals": "Goals", "Assists": "Assists", "Expected Goals (xG)": "xG", "Expected Assists (xA)": "xA",
    "Goals per 90": "GoalsP90", "Expected Goals per 90": "xGP90", "Expected Assists per 90": "xAP90",
    "Chances Created per 90": "ChancesCreatedP90", "Shots per 90": "ShotsP90", "Shots on Target per 90": "ShotsOnTargetP90",
    "Successful Dribbles per 90": "DribblesP90", "Accurate Passes per 90": "AccuratePassesP90", "Pass Success (%)": "PassSuccessPct",
    "Tackles per 90": "TacklesP90", "Interceptions per 90": "InterceptionsP90", "Clearances per 90": "ClearancesP90",
    "Blocks per 90": "BlocksP90", "Yellow Cards": "YellowCards", "Red Cards": "RedCards",
    "Player of the Match Awards": "PlayerOfMatchAwards"}
fact_ps = pd.concat([d[["PlayerKey"]], d[list(STAT)].rename(columns=STAT)], axis=1)
# Count stats come from top-N leaderboards, so a blank means the player recorded none
for c in ["Goals", "Assists", "YellowCards", "RedCards", "PlayerOfMatchAwards"]:
    fact_ps[c] = fact_ps[c].fillna(0).astype(int)

ROLES = {"Defensive Defender": "Defender", "Ball Playing Defender": "Defender", "Ball Winning Midfielder": "Midfielder",
         "Creative Midfielder": "Midfielder", "Goal Scorer": "Forward", "Creative Forward": "Forward"}
rs = []
for i, (r, g) in enumerate(ROLES.items(), 1):
    x = d[(d.Position_Group == g) & d[f"{r} Score"].notna()]
    rs.append(pd.DataFrame({"PlayerKey": x.PlayerKey, "Role": r, "RoleOrder": i, "RolePositionGroup": g,
                            "RoleScore": x[f"{r} Score"].round(1)}))
fact_role = pd.concat(rs, ignore_index=True)

CAT = {"Tackles per 90": "Defending", "Tackle Success Rate (%)": "Defending", "Interceptions per 90": "Defending",
 "Clearances per 90": "Defending", "Blocks per 90": "Defending", "Possessions Won Midfield per 90": "Defending",
 "Accurate Passes per 90": "Passing", "Pass Success (%)": "Passing", "Accurate Long Balls per 90": "Passing",
 "Successful Long Balls (%)": "Passing", "Chances Created per 90": "Creating", "Expected Assists per 90": "Creating",
 "Actual Assists per 90": "Creating", "Successful Dribbles per 90": "Creating", "Goals per 90": "Shooting",
 "Expected Goals per 90": "Shooting", "Shots per 90": "Shooting", "Shots on Target per 90": "Shooting",
 "Shot Accuracy (%)": "Shooting", "Shot Conversion Rate (%)": "Shooting"}
pr = []
for i, (metric, cat) in enumerate(CAT.items(), 1):
    x = d[d[f"{metric} Percentile"].notna()]
    pr.append(pd.DataFrame({"PlayerKey": x.PlayerKey, "Metric": metric, "MetricOrder": i, "Category": cat,
                            "Value": x[metric].round(2), "Percentile": x[f"{metric} Percentile"].round(1)}))
fact_pct = pd.concat(pr, ignore_index=True)

for name, df in {"Dim_Team": dim_team, "Dim_Player": dim_player, "Fact_PlayerStats": fact_ps, "Fact_RoleScores": fact_role,
                 "Fact_PlayerPercentiles": fact_pct, "Fact_TeamSeason": ts, "Fact_TeamMatch": tm}.items():
    df.to_csv(f"{out}/{name}.csv", index=False); print(f"{name:24s}{df.shape}")
