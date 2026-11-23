"""ScoutVision AI — football recruitment intelligence dashboard.

Drop-in replacement for FootballScoutingAI/app/app.py.
Uses the repository's processed 2023/24 Premier League CSV unchanged.
"""
from pathlib import Path
import textwrap

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler

st.set_page_config(
    page_title="ScoutVision AI | Football Recruitment Intelligence",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

# The reference dashboards use warm ivory panels, chocolate-brown plots,
# champagne-gold accents, a narrow left navigation rail and a top filter row.
# This is intentionally an original football-specific interpretation.
BROWN = "#68401E"
COPPER = "#A66C34"
GOLD = "#D9A86A"
CREAM = "#F4E9D9"
IVORY = "#FFFAF2"
INK = "#34271F"
MUTED = "#806E5C"
LINE = "#E1CCB2"

st.markdown("""
<style>
.stApp {
  background: radial-gradient(circle at 90% 0%, rgba(204,160,104,.20), transparent 35%),
              linear-gradient(130deg, #f1e1ca 0%, #f8f1e6 53%, #ecdbc3 100%);
  color: #34271f;
}
.block-container {max-width: 1480px; padding-top: 1.1rem; padding-bottom: 2rem;}
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg,#ead0ad,#f8ead8 52%,#e9d2b4);
  border-right: 2px solid #c7a47a;
}
section[data-testid="stSidebar"] * {color: #382617;}
section[data-testid="stSidebar"] [role="radiogroup"] label {
  border: 1px solid #dfbf97; border-radius: 10px;
  background: rgba(255,250,244,.60); margin-bottom: .32rem;
  padding: .36rem .6rem;
}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background: #68401e; border-color: #68401e;
}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) * {color: white !important;}
h1,h2,h3,h4,p,[data-testid="stMarkdownContainer"] {color:#34271f;}
h1 {font-size: 1.65rem !important; font-weight: 800 !important;}
h2 {font-size: 1.25rem !important;}
h3 {font-size: 1.05rem !important;}
[data-testid="stVerticalBlockBorderWrapper"] {
  border: 1px solid #dfc7a8 !important; border-radius: 16px !important;
  background: rgba(255,251,245,.90);
  box-shadow: 0 6px 18px rgba(93,58,29,.06);
}
[data-testid="stMetric"] {
  border-radius: 13px; border: 1px solid #e1c9a9;
  background: #fffaf2; padding: .95rem 1.05rem;
  box-shadow: inset 0 5px 0 #a87543;
}
[data-testid="stMetricLabel"] {color:#725a44 !important; font-weight:650;}
[data-testid="stMetricValue"] {color:#593719 !important; font-weight:800;}
[data-testid="stMetricDelta"] {color:#806e5c !important;}
div[data-baseweb="select"] > div, [data-testid="stNumberInput"] input,
[data-testid="stTextInput"] input {background:#fffaf2 !important; color:#34271f !important; border-color:#d5b994 !important;}
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] button {
  background:#68401e !important; border:1px solid #68401e !important; color:#fffaf2 !important;
  border-radius:10px !important; font-weight:700 !important;
}
.stButton > button {border-color:#c69f73; border-radius:10px; color:#543719;}
[data-testid="stDataFrame"] {border:1px solid #dfc7a8; border-radius:12px; overflow:hidden;}
[data-testid="stProgress"] > div > div > div {background:#a66c34;}
.stTabs [data-baseweb="tab-list"] {gap: .45rem;}
.stTabs [data-baseweb="tab"] {background:#efdfca; border-radius:9px 9px 0 0; padding:.5rem .95rem;}
.stTabs [aria-selected="true"] {background:#dfc29e; color:#543719;}
hr {border-color: #ddc5a6;}
header[data-testid="stHeader"] {background:transparent;}
#MainMenu, footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

POSITION_METRICS = {
    "Defender": ["Tackles per 90", "Tackle Success Rate (%)", "Interceptions per 90",
                 "Clearances per 90", "Blocks per 90", "Accurate Passes per 90",
                 "Pass Success (%)", "Accurate Long Balls per 90", "Successful Long Balls (%)"],
    "Midfielder": ["Tackles per 90", "Interceptions per 90", "Possessions Won Midfield per 90",
                   "Accurate Passes per 90", "Pass Success (%)", "Accurate Long Balls per 90",
                   "Chances Created per 90", "Expected Assists per 90", "Actual Assists per 90",
                   "Successful Dribbles per 90"],
    "Forward": ["Goals per 90", "Expected Goals per 90", "Shots per 90",
                "Shots on Target per 90", "Shot Accuracy (%)", "Shot Conversion Rate (%)",
                "Expected Assists per 90", "Actual Assists per 90",
                "Chances Created per 90", "Successful Dribbles per 90"],
}
ROLE_SCORES = {
    "Defender": ["Defensive Defender Score", "Ball Playing Defender Score"],
    "Midfielder": ["Ball Winning Midfielder Score", "Creative Midfielder Score"],
    "Forward": ["Goal Scorer Score", "Creative Forward Score"],
}
NAVIGATION = {
    "Overview": "▦",
    "Performance trends": "⌁",
    "Role analysis": "◈",
    "Player intelligence": "◎",
    "Recruitment lab": "⌕",
    "Shortlist": "★",
}

@st.cache_data(show_spinner=False)
def load_data():
    path = (Path(__file__).resolve().parent.parent / "data" / "processed"
            / "premier_league_2023_24_scouting_final.csv")
    data = pd.read_csv(path)
    text_columns = {"Player", "Team", "Country", "Pos", "Position_Group"}
    numeric = [col for col in data.columns if col not in text_columns]
    data[numeric] = data[numeric].apply(pd.to_numeric, errors="coerce")
    return data

try:
    df = load_data()
except FileNotFoundError:
    st.error("Missing `data/processed/premier_league_2023_24_scouting_final.csv`. Run from your existing project and keep the data folder.")
    st.stop()
except Exception as error:
    st.error(f"Unable to load processed dataset: {error}")
    st.stop()

required = ["Player", "Team", "Position_Group", "Age", "Minutes"]
missing = [col for col in required if col not in df.columns]
if missing:
    st.error(f"The processed dataset is missing required columns: {', '.join(missing)}")
    st.stop()

if "shortlist" not in st.session_state:
    st.session_state.shortlist = []

def available(columns, frame=None):
    frame = df if frame is None else frame
    return [name for name in columns if name in frame.columns and name is not None]

def number(value, decimals=1):
    return "—" if pd.isna(value) else f"{float(value):,.{decimals}f}"

def integer(value):
    return "—" if pd.isna(value) else f"{int(float(value)):,}"

def get_player(name):
    found = df.loc[df["Player"] == name]
    return None if found.empty else found.iloc[0]

def metrics_for(position):
    return available(POSITION_METRICS.get(position, []))

def add_shortlist(name):
    if name not in st.session_state.shortlist:
        st.session_state.shortlist.append(name)

def remove_shortlist(name):
    if name in st.session_state.shortlist:
        st.session_state.shortlist.remove(name)

def plot_theme(fig, height=320):
    fig.update_layout(
        template="plotly_white", height=height,
        margin=dict(l=12, r=12, t=15, b=12),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=INK, family="Arial", size=11),
        legend=dict(title_text="", font=dict(size=10)),
        hoverlabel=dict(bgcolor=IVORY, font_color=INK),
    )
    fig.update_xaxes(gridcolor="rgba(104,64,30,.12)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(104,64,30,.12)", zeroline=False)
    return fig

def radar_chart(name_a, name_b=None):
    a = get_player(name_a)
    if a is None:
        return None
    pairs = [(m, f"{m} Percentile") for m in metrics_for(str(a["Position_Group"]))
             if f"{m} Percentile" in df.columns]
    if len(pairs) < 3:
        return None
    labels = [m.replace(" per 90", "").replace("Expected Goals", "xG")
              .replace("Expected Assists", "xA") for m, _ in pairs]
    fig = go.Figure()
    for name, color, fill in [(name_a, BROWN, "rgba(104,64,30,.20)"),
                              (name_b, "#CB863A", "rgba(203,134,58,.17)")]:
        if name is None:
            continue
        player = get_player(name)
        if player is None or player["Position_Group"] != a["Position_Group"]:
            continue
        # Genuine missing percentiles remain missing; never fabricate 50th percentile.
        values = [float(player[col]) if pd.notna(player.get(col)) else None
                  for _, col in pairs]
        fig.add_trace(go.Scatterpolar(r=values, theta=labels, name=name,
                                     fill="toself", line_color=color, fillcolor=fill,
                                     connectgaps=False))
    fig.update_layout(
        height=395, margin=dict(l=45, r=45, t=25, b=20),
        paper_bgcolor="rgba(0,0,0,0)", font=dict(color=INK, size=10),
        polar=dict(bgcolor="rgba(0,0,0,0)",
                   radialaxis=dict(range=[0, 100], tickvals=[20, 40, 60, 80, 100],
                                   gridcolor="#dfc9ab"),
                   angularaxis=dict(gridcolor="#ead9c3")),
        legend=dict(orientation="h", x=.5, xanchor="center", y=1.15),
    )
    return fig

def percentile_table(name):
    player = get_player(name)
    records = []
    if player is None:
        return pd.DataFrame(columns=["Metric", "Value", "Percentile"])
    for metric in metrics_for(player["Position_Group"]):
        col = f"{metric} Percentile"
        if col in df.columns and pd.notna(player.get(col)):
            records.append({"Metric": metric, "Value": player.get(metric),
                            "Percentile": float(player[col])})
    return pd.DataFrame(records, columns=["Metric", "Value", "Percentile"])

def similarity_pool(name):
    target = get_player(name)
    if target is None:
        return pd.DataFrame()
    pos = target["Position_Group"]
    metrics = metrics_for(pos)
    if len(metrics) < 3:
        return pd.DataFrame()
    pool = df.loc[df["Position_Group"] == pos].copy()
    eligible = pool[metrics].notna().sum(axis=1) >= int(np.ceil(len(metrics) * .70))
    pool = pool.loc[eligible].copy()
    if name not in pool["Player"].values or len(pool) < 2:
        return pd.DataFrame()
    values = pool[metrics].apply(pd.to_numeric, errors="coerce")
    values = values.fillna(values.median(numeric_only=True)).fillna(0)
    scaled = StandardScaler().fit_transform(values)
    target_index = pool["Player"].tolist().index(name)
    pool["Similarity"] = cosine_similarity(scaled[target_index].reshape(1, -1), scaled)[0] * 100
    return pool

def similar_players(name, max_age=None, min_minutes=900,
                    min_similarity=0, exclude_club=True, limit=12):
    target = get_player(name)
    pool = similarity_pool(name)
    if target is None or pool.empty:
        return pd.DataFrame()
    result = pool.loc[pool["Player"] != name].copy()
    if exclude_club:
        result = result.loc[result["Team"] != target["Team"]]
    if max_age is not None:
        result = result.loc[result["Age"] <= max_age]
    result = result.loc[(result["Minutes"] >= min_minutes)
                        & (result["Similarity"] >= min_similarity)]
    columns = available(["Player", "Team", "Position_Group", "Age", "Minutes",
                         "Scouting_Score", "Similarity"], result)
    return result.sort_values("Similarity", ascending=False)[columns].head(limit).reset_index(drop=True)

def player_table(frame, key, include_similarity=False):
    columns = available(["Player", "Team", "Position_Group", "Age", "Minutes",
                         "Scouting_Score"] + (["Similarity"] if include_similarity else []), frame)
    config = {
        "Player": st.column_config.TextColumn("Player", pinned=True),
        "Age": st.column_config.NumberColumn("Age", format="%d"),
        "Minutes": st.column_config.NumberColumn("Minutes", format="%d"),
        "Scouting_Score": st.column_config.ProgressColumn("Scout score", min_value=0, max_value=100, format="%.1f"),
        "Similarity": st.column_config.NumberColumn("Similarity index", format="%.1f"),
    }
    return st.dataframe(frame[columns], key=key, hide_index=True, width="stretch",
                        height=min(430, max(150, 40 + len(frame) * 35)),
                        column_config={k: v for k, v in config.items() if k in columns},
                        on_select="rerun", selection_mode="single-row")

def scout_note(name):
    player = get_player(name)
    stats = percentile_table(name).sort_values("Percentile", ascending=False)
    if player is None or stats.empty:
        st.info("Not enough percentile data for a statistical report.")
        return
    st.write(f"**{player['Player']}** · {player['Team']} · {player['Position_Group']}")
    st.caption("Season 2023/24 · Relative to the player's broad positional group")
    top = stats.head(3)
    bottom = stats.loc[stats["Percentile"] < 45].sort_values("Percentile").head(3)
    st.write("**Strong statistical indicators**")
    for row in top.itertuples():
        st.write(f"{row.Metric}: {row.Percentile:.0f}th percentile")
    st.write("**Areas to review on video**")
    if bottom.empty:
        st.write("No available selected metric below the 45th percentile.")
    else:
        for row in bottom.itertuples():
            st.write(f"{row.Metric}: {row.Percentile:.0f}th percentile")
    st.caption("This is a rule-based statistical summary, not a generative AI assessment. "
               "It does not measure off-ball decisions, tactical fit, salary or medical risk.")

def player_dossier(name, key):
    row = get_player(name)
    if row is None:
        return
    head, action = st.columns([4, 1], vertical_alignment="center")
    with head:
        st.subheader(str(row["Player"]))
        st.caption(f"{row['Team']}  ·  {row['Position_Group']}  ·  {row.get('Country', '—')}")
    with action:
        if name in st.session_state.shortlist:
            if st.button("Remove ★", key=f"remove_{key}"):
                remove_shortlist(name)
                st.rerun()
        elif st.button("Save ★", type="primary", key=f"save_{key}"):
            add_shortlist(name)
            st.rerun()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Scout score", number(row.get("Scouting_Score")))
    c2.metric("Age", integer(row.get("Age")))
    c3.metric("Minutes", integer(row.get("Minutes")))
    c4.metric("Matches", integer(row.get("Matches")))
    role_cols = available(ROLE_SCORES.get(str(row["Position_Group"]), []))
    if role_cols:
        roles = st.columns(len(role_cols))
        for col, metric in zip(roles, role_cols):
            col.metric(metric.replace(" Score", ""), number(row.get(metric)))
    radar_tab, metrics_tab, note_tab = st.tabs(["Performance radar", "Metric details", "Scout note"])
    with radar_tab:
        chart = radar_chart(name)
        if chart is None:
            st.info("No outfield radar profile is available for this player.")
        else:
            st.plotly_chart(chart, width="stretch", config={"displayModeBar": False})
            st.caption("Blank radar dimensions indicate unavailable data, not average performance.")
    with metrics_tab:
        stats = percentile_table(name)
        if stats.empty:
            st.info("No suitable position-relative metrics found.")
        else:
            st.dataframe(stats, hide_index=True, width="stretch",
                         column_config={"Percentile": st.column_config.ProgressColumn("Percentile", min_value=0, max_value=100)})
    with note_tab:
        scout_note(name)

# ---------- Persistent left-side navigation ----------
with st.sidebar:
    st.markdown("**⚽ SCOUTVISION AI**")
    st.caption("FOOTBALL RECRUITMENT INTELLIGENCE")
    st.divider()
    page = st.radio("Navigation", list(NAVIGATION),
                    format_func=lambda name: f"{NAVIGATION[name]}   {name}",
                    label_visibility="collapsed")
    st.divider()
    st.caption("DATA SCOPE")
    st.write("**Premier League  ·  2023/24**")
    st.caption(f"{df['Player'].nunique():,} player names · {df['Team'].nunique()} clubs")
    st.caption(f"★ {len(st.session_state.shortlist)} players on shortlist")

# ---------- Compact brand header, no indented HTML blocks ----------
st.markdown("<div style='font-size:16px;font-weight:800;color:#593719'>"
            "ScoutVision AI — Football Recruitment Intelligence</div>"
            "<div style='font-size:12px;color:#806e5c;margin:4px 0 14px'>"
            "Discover. Compare. Recruit.</div>", unsafe_allow_html=True)

# ---------- Global reference-style top filter strip ----------
with st.container(border=True):
    f1, f2, f3, f4 = st.columns([1.3, 1.4, 1.1, 1.2])
    clubs = f1.multiselect("Club", sorted(df["Team"].dropna().unique()), placeholder="All clubs")
    positions = f2.multiselect("Position", sorted(df["Position_Group"].dropna().unique()), placeholder="All positions")
    age_min = int(df["Age"].dropna().min()) if df["Age"].notna().any() else 17
    age_max = int(df["Age"].dropna().max()) if df["Age"].notna().any() else 40
    age_range = f3.slider("Season age", age_min, age_max, (age_min, age_max)) if age_min < age_max else (age_min, age_max)
    min_minutes = f4.select_slider("Min. minutes", options=[0, 450, 900, 1800, 2700], value=900)

filtered = df.loc[df["Age"].between(*age_range) & (df["Minutes"] >= min_minutes)].copy()
if clubs:
    filtered = filtered.loc[filtered["Team"].isin(clubs)]
if positions:
    filtered = filtered.loc[filtered["Position_Group"].isin(positions)]

st.title({"Overview": "Recruitment overview", "Performance trends": "Performance trends",
          "Role analysis": "Position & role analysis", "Player intelligence": "Player intelligence",
          "Recruitment lab": "Recruitment lab", "Shortlist": "Recruitment shortlist"}[page])
st.caption(f"Premier League 2023/24  •  {len(filtered)} records in current filters  •  Broad position groups")

# ======================== OVERVIEW ========================
if page == "Overview":
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Players in view", len(filtered))
    k2.metric("Clubs", filtered["Team"].nunique())
    k3.metric("Median scout score", number(filtered["Scouting_Score"].median()) if "Scouting_Score" in df else "—")
    k4.metric("Median season age", number(filtered["Age"].median()))
    k5.metric("Shortlisted", len(st.session_state.shortlist))

    left, right = st.columns([1.18, 1], gap="medium")
    with left, st.container(border=True):
        st.subheader("Highest scouting scores")
        if filtered["Scouting_Score"].notna().any():
            leaders = filtered.dropna(subset=["Scouting_Score"]).nlargest(10, "Scouting_Score").sort_values("Scouting_Score")
            fig = px.bar(leaders, x="Scouting_Score", y="Player", orientation="h",
                         color_discrete_sequence=[BROWN], hover_data=available(["Team", "Age", "Position_Group"]))
            fig.update_layout(xaxis_title="Position-relative scout score", yaxis_title="")
            st.plotly_chart(plot_theme(fig, 365), width="stretch", config={"displayModeBar": False})
        else:
            st.info("No eligible scouting scores in this filter.")
    with right, st.container(border=True):
        st.subheader("Players by position")
        counts = filtered["Position_Group"].value_counts().rename_axis("Position").reset_index(name="Players")
        if not counts.empty:
            fig = px.pie(counts, names="Position", values="Players", hole=.62,
                         color_discrete_sequence=[BROWN, COPPER, GOLD, "#C4A486"])
            fig.update_traces(textposition="outside", textinfo="percent+label")
            fig.update_layout(showlegend=False)
            st.plotly_chart(plot_theme(fig, 365), width="stretch", config={"displayModeBar": False})
        else:
            st.info("No players match the current filters.")

    lower_left, lower_right = st.columns([1.15, 1], gap="medium")
    with lower_left, st.container(border=True):
        st.subheader("Age versus scout score")
        plot_df = filtered.dropna(subset=["Age", "Scouting_Score"])
        if not plot_df.empty:
            fig = px.scatter(plot_df, x="Age", y="Scouting_Score", color="Position_Group",
                             hover_name="Player", hover_data=available(["Team", "Minutes"]),
                             color_discrete_sequence=[BROWN, COPPER, GOLD])
            fig.update_layout(xaxis_title="Age in 2023/24", yaxis_title="Position-relative scout score")
            st.plotly_chart(plot_theme(fig, 300), width="stretch", config={"displayModeBar": False})
        else:
            st.info("No scored players with age information.")
    with lower_right, st.container(border=True):
        st.subheader("Club coverage")
        teams = filtered["Team"].value_counts().head(10).rename_axis("Club").reset_index(name="Players")
        if not teams.empty:
            fig = px.bar(teams.sort_values("Players"), x="Players", y="Club", orientation="h",
                         color_discrete_sequence=[COPPER])
            fig.update_layout(yaxis_title="")
            st.plotly_chart(plot_theme(fig, 300), width="stretch", config={"displayModeBar": False})
        else:
            st.info("No clubs in view.")

# ======================== PERFORMANCE ========================
elif page == "Performance trends":
    st.caption("Historical 2023/24 cross-sectional profiles, not a time series; no monthly match data is invented.")
    left, right = st.columns([1.05, 1], gap="medium")
    with left, st.container(border=True):
        st.subheader("Goals vs assists")
        goal_col = next((c for c in ["Actual Goals", "Goals", "Total Goals"] if c in filtered), None)
        assist_col = next((c for c in ["Actual Assists", "Assists", "Total Assists"] if c in filtered), None)
        if goal_col and assist_col:
            frame = filtered.dropna(subset=[goal_col, assist_col])
            if not frame.empty:
                fig = px.scatter(frame, x=goal_col, y=assist_col, hover_name="Player",
                                 color="Position_Group", hover_data=available(["Team", "Age"]),
                                 color_discrete_sequence=[BROWN, COPPER, GOLD])
                st.plotly_chart(plot_theme(fig, 370), width="stretch", config={"displayModeBar": False})
            else:
                st.info("Goal and assist statistics are missing for this filtered group.")
        else:
            st.info("Goal and assist totals are not available in the processed dataset.")
    with right, st.container(border=True):
        st.subheader("Minutes vs scout score")
        frame = filtered.dropna(subset=["Minutes", "Scouting_Score"])
        if not frame.empty:
            fig = px.scatter(frame, x="Minutes", y="Scouting_Score", hover_name="Player",
                             color="Position_Group", color_discrete_sequence=[BROWN, COPPER, GOLD])
            st.plotly_chart(plot_theme(fig, 370), width="stretch", config={"displayModeBar": False})
        else:
            st.info("No eligible records for this view.")
    with st.container(border=True):
        st.subheader("Player database")
        if filtered.empty:
            st.info("Widen your filters to view players.")
        else:
            player_table(filtered.sort_values("Scouting_Score", ascending=False), "performance_players")

# ======================== ROLE ANALYSIS ========================
elif page == "Role analysis":
    outfield_roles = [role for role in ROLE_SCORES if any(col in df for col in ROLE_SCORES[role])]
    if not outfield_roles:
        st.info("No role-score columns are available.")
    else:
        pos = st.segmented_control("Scouting position", outfield_roles, default=outfield_roles[0])
        options = available(ROLE_SCORES[pos])
        role = st.selectbox("Tactical scoring role", options, format_func=lambda v: v.replace(" Score", ""))
        candidates = filtered.loc[filtered["Position_Group"] == pos].dropna(subset=[role])
        top = candidates.nlargest(15, role)
        left, right = st.columns([1.15, 1], gap="medium")
        with left, st.container(border=True):
            st.subheader("Role leaderboard")
            if top.empty:
                st.info("No players with this role score match the filters.")
            else:
                fig = px.bar(top.sort_values(role), x=role, y="Player", orientation="h",
                             color_discrete_sequence=[BROWN], hover_data=available(["Team", "Age", "Minutes"]))
                fig.update_layout(xaxis_title="Role percentile composite", yaxis_title="")
                st.plotly_chart(plot_theme(fig, 420), width="stretch", config={"displayModeBar": False})
        with right, st.container(border=True):
            st.subheader("Top candidates")
            if not top.empty:
                st.dataframe(top[available(["Player", "Team", "Age", "Minutes", role])],
                             hide_index=True, width="stretch", height=420)
        st.caption("These role scores are computed from available football statistics, not from verified CB/FB/winger role labels.")

# ======================== PLAYER INTELLIGENCE ========================
elif page == "Player intelligence":
    if filtered.empty:
        st.info("No players match your global filters.")
    else:
        names = sorted(filtered["Player"].dropna().unique())
        chosen = st.selectbox("Select player", names, index=names.index("Rodri") if "Rodri" in names else 0)
        with st.container(border=True):
            player_dossier(chosen, "dossier")

# ======================== RECRUITMENT LAB ========================
elif page == "Recruitment lab":
    eligible = filtered.loc[filtered["Position_Group"].isin(POSITION_METRICS)]
    names = sorted(eligible["Player"].dropna().unique())
    if not names:
        st.info("No outfield reference players match your global filters.")
    else:
        with st.container(border=True):
            col1, col2, col3, col4 = st.columns(4)
            reference = col1.selectbox("Reference player", names,
                                       index=names.index("Erling Haaland") if "Erling Haaland" in names else 0)
            max_age = col2.slider("Candidate max age", 18, 40, 25)
            candidate_minutes = col3.select_slider("Candidate min. minutes", [0, 450, 900, 1800, 2700], value=900)
            threshold = col4.slider("Min. similarity index", 0, 100, 50, 5)
            exclude_club = st.checkbox("Exclude current club", value=True)
            limit = st.select_slider("Number of alternatives", [5, 10, 15, 20], value=10)
        results = similar_players(reference, max_age=max_age, min_minutes=candidate_minutes,
                                  min_similarity=threshold, exclude_club=exclude_club, limit=limit)
        st.caption("Cosine similarity uses standardized metrics and a 70% feature-coverage rule. "
                   "The similarity index is not a transfer probability or scouting grade.")
        if results.empty:
            st.info("No alternatives match the constraints. Broaden age, minutes or similarity filters.")
        else:
            left, right = st.columns([1.1, 1], gap="medium")
            with left, st.container(border=True):
                st.subheader("Closest statistical matches")
                fig = px.bar(results.sort_values("Similarity"), x="Similarity", y="Player",
                             orientation="h", color_discrete_sequence=[BROWN],
                             hover_data=available(["Team", "Age", "Minutes"]))
                fig.update_layout(xaxis_title="Similarity index", yaxis_title="")
                st.plotly_chart(plot_theme(fig, 350), width="stretch", config={"displayModeBar": False})
            with right, st.container(border=True):
                st.subheader("Candidate shortlist")
                event = player_table(results, "recruitment_results", include_similarity=True)
                selected_index = event.selection.rows[0] if event.selection.rows else 0
                selected = str(results.iloc[selected_index]["Player"])
                st.caption(f"Selected: {selected}")
                if selected in st.session_state.shortlist:
                    st.info("Already shortlisted")
                elif st.button("★ Add candidate", type="primary"):
                    add_shortlist(selected)
                    st.rerun()
            tabs = st.tabs(["Compare profiles", "Candidate dossier"])
            with tabs[0]:
                fig = radar_chart(reference, selected)
                if fig is not None:
                    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            with tabs[1]:
                player_dossier(selected, "recruitment_dossier")

# ======================== SHORTLIST ========================
elif page == "Shortlist":
    shortlisted = df.loc[df["Player"].isin(st.session_state.shortlist)].copy()
    st.caption("This watchlist is stored for the current Streamlit session; export to keep it.")
    if shortlisted.empty:
        st.info("No players saved yet. Add one from Player intelligence or Recruitment lab.")
    else:
        shortlisted = shortlisted.sort_values("Scouting_Score", ascending=False).reset_index(drop=True)
        event = player_table(shortlisted, "watchlist")
        selected_index = event.selection.rows[0] if event.selection.rows else 0
        selected = str(shortlisted.iloc[selected_index]["Player"])
        c1, c2 = st.columns(2)
        if c1.button(f"Remove {selected}"):
            remove_shortlist(selected)
            st.rerun()
        csv = shortlisted[available(["Player", "Team", "Position_Group", "Age", "Minutes", "Scouting_Score"])].to_csv(index=False)
        c2.download_button("Download shortlist CSV", csv, "scoutvision_shortlist.csv", "text/csv")
        with st.expander("Selected player dossier", expanded=False):
            player_dossier(selected, "watchlist_dossier")

st.divider()
st.caption("ScoutVision AI  ·  Discover. Compare. Recruit.  ·  Premier League 2023/24 historical data")
st.caption("The dashboard is a statistical decision-support tool. Scores are position-relative; missing metrics are not equivalent to zero.")
