from pathlib import Path
from html import escape
import math
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
SCARLET, DARK, GRAY, LIGHT, GOLD = "#BA0C2F", "#151515", "#666666", "#F4F4F4", "#D6A11D"

st.set_page_config(page_title="Ohio State Football Intelligence Lab", page_icon="🌰", layout="wide")

st.markdown("""
<style>
:root { --scarlet:#BA0C2F; --ink:#171717; --gray:#666; }
.stApp { background:linear-gradient(180deg,#f6f6f6 0,#fff 35%); color:#171717; }
[data-testid="stSidebar"] { background:#171717; border-right:6px solid #BA0C2F; }
[data-testid="stSidebar"] * { color:#fff !important; }
[data-testid="stSidebar"] input,[data-testid="stSidebar"] select,[data-testid="stSidebar"] [role="combobox"] { background:#fff !important; color:#171717 !important; }
[data-testid="stSidebar"] svg { fill:#fff !important; }
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div { background:#fff !important; color:#171717 !important; }
div[data-baseweb="select"] span, div[data-baseweb="input"] input { color:#171717 !important; -webkit-text-fill-color:#171717 !important; }
/* Keep every value inside white Streamlit controls dark.  The sidebar's
   white-text rule is intentionally broad, so these more-specific rules must
   follow it to cover Streamlit's nested BaseWeb markup in all UI states. */
[data-testid="stSidebar"] div[data-baseweb="select"],
[data-testid="stSidebar"] div[data-baseweb="select"] *,
[data-testid="stSidebar"] div[data-baseweb="input"],
[data-testid="stSidebar"] div[data-baseweb="input"] *,
[data-testid="stSidebar"] [role="combobox"],
[data-testid="stSidebar"] [role="combobox"] * {
    color:#171717 !important;
    -webkit-text-fill-color:#171717 !important;
}
[data-testid="stSidebar"] div[data-baseweb="select"] svg,
[data-testid="stSidebar"] [role="combobox"] svg { fill:#171717 !important; }
[data-baseweb="popover"] [role="option"],
[data-baseweb="popover"] [role="option"] * {
    color:#171717 !important;
    -webkit-text-fill-color:#171717 !important;
}
.hero { background:linear-gradient(120deg,#121212 0%,#343434 62%,#BA0C2F 100%); color:#fff; padding:28px 32px; border-radius:22px; box-shadow:0 12px 35px #0002; }
.hero h1 { margin:0; font-size:2.6rem; letter-spacing:-1px; color:#fff; }
.hero p { font-size:1.05rem; color:#eee; margin:6px 0 0; }
.metric-card { background:#fff; border:1px solid #ddd; border-top:5px solid #BA0C2F; padding:18px; border-radius:15px; min-height:130px; box-shadow:0 7px 22px #00000010; text-align:center; display:flex; flex-direction:column; justify-content:center; }
.metric-card .label { color:#555; font-weight:700; font-size:.9rem; text-transform:uppercase; letter-spacing:.04em; }
.metric-card .value { color:#BA0C2F; font-size:2rem; font-weight:900; margin-top:7px; }
.metric-card .note { color:#555; font-size:.85rem; }
.callout { background:#fff; color:#222; border-left:7px solid #BA0C2F; border-radius:12px; padding:16px 20px; margin:12px 0 20px; text-align:left; }
.guardrail { background:#fff6dc; border-left:6px solid #D6A11D; color:#302500; padding:14px 18px; border-radius:10px; text-align:left; }
.lineup { background:#fff; border:1px solid #ddd; border-radius:14px; padding:16px; text-align:center; min-height:76px; display:flex; flex-direction:column; justify-content:center; }
.lineup b { color:#BA0C2F; }
.aligned-table-wrap { width:100%; max-height:560px; overflow:auto; background:#fff; border:1px solid #ddd; border-radius:14px; }
.aligned-table { width:100%; min-width:max-content; border-collapse:separate; border-spacing:0; color:#171717; }
.aligned-table th { position:sticky; top:0; z-index:2; padding:12px 14px; background:#f7f7f7; color:#666; font-weight:600; text-align:center; white-space:nowrap; border-right:1px solid #ddd; border-bottom:1px solid #ddd; }
.aligned-table td { padding:12px 14px; text-align:center; vertical-align:middle; white-space:nowrap; border-right:1px solid #e1e1e1; border-bottom:1px solid #e1e1e1; }
.aligned-table td.text-left { text-align:left; }
.aligned-table th:last-child,.aligned-table td:last-child { border-right:0; }
.aligned-table tr:last-child td { border-bottom:0; }
.small { font-size:.84rem; color:#555; }
h1,h2,h3 { color:#222; }
[data-testid="stMetricValue"] { color:#BA0C2F; }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    seasons = pd.read_csv(ROOT / "data/season_summary.csv")
    schedule = pd.read_csv(ROOT / "data/schedule_2026.csv", parse_dates=["Date"])
    roster = pd.read_csv(ROOT / "data/roster_core_2026.csv")
    personnel = pd.read_csv(ROOT / "data/personnel_candidates.csv")
    seasons["Win_Pct"] = seasons.Wins / (seasons.Wins + seasons.Losses)
    seasons["Point_Margin"] = seasons.Points_For - seasons.Points_Against
    for c in ["Points_For", "Off_YPG", "Third_Down_Off", "Win_Pct"]:
        seasons[c + "_pct"] = seasons[c].rank(pct=True) * 100
    for c in ["Points_Against", "Def_YPG", "Third_Down_Def"]:
        seasons[c + "_pct"] = (1 - seasons[c].rank(pct=True)) * 100 + 100 / len(seasons)
    seasons["Overall_Index"] = (.28*seasons.Win_Pct_pct + .18*seasons.Points_For_pct + .18*seasons.Points_Against_pct + .13*seasons.Off_YPG_pct + .13*seasons.Def_YPG_pct + .05*seasons.Third_Down_Off_pct + .05*seasons.Third_Down_Def_pct)
    seasons["Offense_Index"] = .55*seasons.Points_For_pct + .3*seasons.Off_YPG_pct + .15*seasons.Third_Down_Off_pct
    seasons["Defense_Index"] = .55*seasons.Points_Against_pct + .3*seasons.Def_YPG_pct + .15*seasons.Third_Down_Def_pct
    seasons["Man_Fit_Model"] = (.45*seasons.Points_Against_pct + .35*seasons.Def_YPG_pct + .20*seasons.Third_Down_Def_pct).round(1)
    seasons["Zone_Fit_Model"] = (.35*seasons.Points_Against_pct + .25*seasons.Def_YPG_pct + .40*seasons.Third_Down_Def_pct).round(1)
    return seasons, schedule, roster, personnel

seasons, schedule, roster, personnel = load_data()

def metric_card(label, value, note=""):
    st.markdown(f'<div class="metric-card"><div class="label">{label}</div><div class="value">{value}</div><div class="note">{note}</div></div>', unsafe_allow_html=True)

def explain(title, text):
    st.markdown(f'<div class="callout"><b>{title}</b><br>{text}</div>', unsafe_allow_html=True)

def style_fig(fig, height=450):
    fig.update_layout(height=height, paper_bgcolor="white", plot_bgcolor="white", font=dict(color="#222", size=14), margin=dict(l=30,r=25,t=60,b=45), legend_title_text="")
    fig.update_xaxes(gridcolor="#ececec", linecolor="#aaa")
    fig.update_yaxes(gridcolor="#ececec", linecolor="#aaa")
    return fig

def display_aligned_table(df, left_columns=None):
    """Render deterministic alignment instead of the data grid's type defaults."""
    left_columns = set(left_columns or [])

    def format_value(value):
        if pd.isna(value):
            return ""
        if isinstance(value, (int, np.integer)):
            return str(int(value))
        if isinstance(value, (float, np.floating)):
            return f"{float(value):.2f}".rstrip("0").rstrip(".")
        return str(value)

    headers = "".join(f"<th>{escape(str(column))}</th>" for column in df.columns)
    rows = []
    for _, row in df.iterrows():
        cells = []
        for column in df.columns:
            css_class = ' class="text-left"' if column in left_columns else ""
            cells.append(f"<td{css_class}>{escape(format_value(row[column]))}</td>")
        rows.append(f"<tr>{''.join(cells)}</tr>")
    table = (
        '<div class="aligned-table-wrap"><table class="aligned-table">'
        f"<thead><tr>{headers}</tr></thead><tbody>{''.join(rows)}</tbody>"
        "</table></div>"
    )
    st.markdown(table, unsafe_allow_html=True)

def personnel_score(season_row, situation):
    """Transparent team-context score used to compare candidate personnel groups."""
    weights = {
        "Third-and-Long Offense": ("Offense_Index", .45, "Third_Down_Off_pct", .35, "Overall_Index", .20),
        "Third-and-Short Offense": ("Points_For_pct", .35, "Offense_Index", .35, "Overall_Index", .30),
        "Goal Line / Opponent's 10": ("Points_For_pct", .45, "Offense_Index", .30, "Overall_Index", .25),
        "Backed Up Inside Own 10": ("Overall_Index", .45, "Offense_Index", .30, "Win_Pct_pct", .25),
        "Two-Minute Offense": ("Offense_Index", .45, "Third_Down_Off_pct", .30, "Points_For_pct", .25),
        "Man-Coverage Defense": ("Man_Fit_Model", .55, "Defense_Index", .30, "Third_Down_Def_pct", .15),
        "Zone-Coverage Defense": ("Zone_Fit_Model", .55, "Defense_Index", .25, "Third_Down_Def_pct", .20),
        "Third-and-Long Defense": ("Third_Down_Def_pct", .50, "Defense_Index", .35, "Man_Fit_Model", .15),
        "Short-Yardage / Goal-Line Defense": ("Defense_Index", .55, "Overall_Index", .25, "Third_Down_Def_pct", .20),
    }
    a,wa,b,wb,c,wc = weights[situation]
    return round(float(season_row[a]*wa + season_row[b]*wb + season_row[c]*wc),1)

def situation_roles(situation):
    offense = {
        "Third-and-Long Offense":["QB","RB","WR1","WR2","WR3","TE","OL_Core"],
        "Third-and-Short Offense":["QB","RB","WR1","TE","OL_Core"],
        "Goal Line / Opponent's 10":["QB","RB","WR1","WR2","TE","OL_Core"],
        "Backed Up Inside Own 10":["QB","RB","WR1","WR2","TE","OL_Core"],
        "Two-Minute Offense":["QB","RB","WR1","WR2","WR3","TE","OL_Core"],
    }
    defense = {
        "Man-Coverage Defense":["EDGE","DT","LB","CB1","CB2","Nickel","Safety1"],
        "Zone-Coverage Defense":["EDGE","DT","LB","CB1","CB2","Nickel","Safety1","Safety2"],
        "Third-and-Long Defense":["EDGE","DT","LB","CB1","CB2","Nickel","Safety1","Safety2"],
        "Short-Yardage / Goal-Line Defense":["EDGE","DT","LB","CB1","CB2","Safety1"],
    }
    return offense.get(situation,defense.get(situation,[]))

with st.sidebar:
    st.image(str(ROOT / "assets/block_o.svg"), width=90)
    st.header("Analysis Controls")
    page = st.selectbox("Choose Analysis Page", [
        "Executive War Room", "Era & Unit Rankings", "Coverage & Third Down",
        "2026 Roster Lab", "Situational Lineups", "Draft Pipeline", "Season Simulator", "Methods & Sources"
    ])
    season_options = seasons.Season.astype(int).tolist()
    selected_seasons = st.multiselect(
        "Comparison Seasons",
        season_options,
        default=season_options[-3:],
        help="Select two, three, or more complete seasons. Checked seasons update every historical comparison visual.",
    )
    if len(selected_seasons) < 2:
        st.warning("Select at least two seasons for a meaningful comparison.")
    comparison_seasons = sorted(selected_seasons) if selected_seasons else season_options[-3:]
    st.caption("All white input fields use dark text for accessibility. Model outputs are labeled explicitly.")

st.markdown(f"""
<div class="hero"><div style="display:flex;gap:22px;align-items:center">
<img src="data:image/svg+xml;base64,{__import__('base64').b64encode((ROOT/'assets/block_o.svg').read_bytes()).decode()}" width="84"/>
<div><h1>Ohio State Football Intelligence Lab</h1><p>Historical dominance • roster-year comparison • situational personnel • draft pipeline • 2026 postseason outlook</p></div>
</div></div>
""", unsafe_allow_html=True)
st.caption("Independent analytical portfolio project. Ohio State marks belong to The Ohio State University. Updated for the 2026 preseason; projections are not official team decisions.")

historical_pages = {"Executive War Room", "Era & Unit Rankings", "Coverage & Third Down", "Situational Lineups", "Draft Pipeline"}
if page in historical_pages:
    st.markdown(
        f'<div class="callout"><b>Active comparison:</b> {", ".join(map(str, comparison_seasons))}. '
        'Historical rankings use complete-season results; the 2026 profile is shown separately as a preseason model.</div>',
        unsafe_allow_html=True,
    )
elif page in {"2026 Roster Lab", "Season Simulator"}:
    st.markdown(
        '<div class="callout"><b>Active season:</b> 2026 preseason. These pages use the current roster, schedule, and scenario assumptions—not a historical date filter.</div>',
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        f'<div class="callout"><b>Source coverage:</b> Complete seasons 2015–2025. Selected comparison seasons: {", ".join(map(str, comparison_seasons))}.</div>',
        unsafe_allow_html=True,
    )

comparison = seasons[seasons.Season.isin(comparison_seasons)].sort_values("Season")

if page == "Executive War Room":
    best = seasons.loc[seasons.Overall_Index.idxmax()]
    best_off = seasons.loc[seasons.Offense_Index.idxmax()]
    best_def = seasons.loc[seasons.Defense_Index.idxmax()]
    c1,c2,c3,c4 = st.columns(4)
    with c1: metric_card("Best Complete Team", int(best.Season), f"{best.Wins}-{best.Losses} • {best.Postseason}")
    with c2: metric_card("Best Offense", int(best_off.Season), f"{best_off.Points_For:.1f} PPG • {best_off.Off_YPG:.0f} YPG")
    with c3: metric_card("Best Defense", int(best_def.Season), f"{best_def.Points_Against:.1f} PPG allowed")
    with c4: metric_card("2026 Returning Starters", "11", "8 offense • 3 defense • plus returning punter")
    explain("What the decision-maker should know", "The 2024 championship roster is the strongest balanced benchmark in this window, while 2021 sets the offensive ceiling and 2025 sets the defensive ceiling. The 2026 team returns an unusually established offensive core but must replace eight defensive starters. The strategic question is therefore not whether the offense can contend—it is how quickly the rebuilt defense can become playoff-stable.")
    radar_cols = ["Overall_Index","Offense_Index","Defense_Index","Third_Down_Off_pct","Third_Down_Def_pct"]
    current_proxy = seasons[seasons.Season==2025].iloc[0].copy()
    current_proxy["Offense_Index"] = min(100,current_proxy.Offense_Index+7)
    current_proxy["Defense_Index"] = max(38,current_proxy.Defense_Index-27)
    fig = go.Figure()
    labels=["Overall","Offense","Defense","3rd-Down Offense","3rd-Down Defense"]
    palette=[GRAY,GOLD,"#7A0019","#4B4B4B","#E5B53A","#9B5570"]
    for i,season in enumerate(comparison_seasons):
        hist_row=seasons[seasons.Season==season].iloc[0]
        fig.add_trace(go.Scatterpolar(r=[hist_row[x] for x in radar_cols],theta=labels,fill="toself",name=str(season),line_color=palette[i%len(palette)],opacity=.64))
    fig.add_trace(go.Scatterpolar(r=[current_proxy[x] for x in radar_cols],theta=labels,fill="toself",name="2026 preseason profile",line_color=SCARLET))
    fig.update_layout(polar=dict(radialaxis=dict(visible=True,range=[0,100])),height=500,paper_bgcolor="white",font_color="#222")
    st.plotly_chart(fig,use_container_width=True)
    st.markdown('<div class="guardrail"><b>2026 profile note:</b> The 2026 polygon is a transparent preseason proxy anchored to 2025 results, returning starters, and documented experience—not observed 2026 game performance.</div>',unsafe_allow_html=True)

elif page == "Era & Unit Rankings":
    st.subheader("Which roster-year was actually the best?")
    metric = st.radio("Rank seasons by", ["Overall_Index","Offense_Index","Defense_Index"], format_func=lambda x:{"Overall_Index":"Complete Team","Offense_Index":"Offense","Defense_Index":"Defense"}[x], horizontal=True)
    d=seasons.sort_values(metric)
    fig=px.bar(d,x=metric,y=d.Season.astype(str),orientation="h",color=metric,color_continuous_scale=["#c8c8c8",SCARLET],text=d[metric].round(1),labels={metric:"Model Index", "y":"Season"})
    st.plotly_chart(style_fig(fig,510),use_container_width=True)
    top=d.iloc[-1]
    explain("Plain-English call", f"{int(top.Season)} ranks first for this view. The index combines results and underlying unit performance; it is designed to avoid declaring a high-scoring team 'best' when its defense or postseason result was materially weaker.")
    selected_rows=seasons[seasons.Season.isin(comparison_seasons)].sort_values(metric,ascending=False)
    card_cols=st.columns(min(4,max(1,len(selected_rows))))
    for i,(_,row) in enumerate(selected_rows.iterrows()):
        with card_cols[i%len(card_cols)]:
            metric_card(f"{int(row.Season)} {metric.replace('_Index','')} Index",f"{row[metric]:.1f}",f"{int(row.Wins)}-{int(row.Losses)} • {row.Postseason}")
    if len(selected_rows) >= 2:
        strongest=selected_rows.iloc[0]
        weakest=selected_rows.iloc[-1]
        st.caption(f"Within the selected seasons, {int(strongest.Season)} leads {int(weakest.Season)} by {strongest[metric]-weakest[metric]:.1f} index points.")
    table=seasons[["Season","Wins","Losses","Points_For","Points_Against","Off_YPG","Def_YPG","Third_Down_Off","Third_Down_Def","Postseason"]].copy()
    table.columns=["Season","Wins","Losses","Points / Game","Points Allowed / Game","Offense Yards / Game","Defense Yards Allowed / Game","3rd Down Offense %","3rd Down Defense %","Postseason"]
    table=table.sort_values("Season",ascending=False)
    table["Season"]=table["Season"].astype(int).astype(str)
    display_aligned_table(table,left_columns=["Postseason"])

elif page == "Coverage & Third Down":
    st.subheader("Coverage Suitability and Money-Down Performance")
    st.markdown('<div class="guardrail"><b>Critical limitation:</b> Public season statistics do not reliably record whether every snap was man or zone. The charts below measure <i>scheme suitability</i> from scoring defense, yards allowed, and third-down stops. They are not verified coverage frequencies or PFF grades.</div>',unsafe_allow_html=True)
    c1,c2=st.columns(2)
    with c1:
        coverage_compare=comparison.melt(id_vars="Season",value_vars=["Man_Fit_Model","Zone_Fit_Model"],var_name="Profile",value_name="Modeled Fit")
        coverage_compare["Season"]=coverage_compare["Season"].astype(int).astype(str)
        coverage_compare["Profile"]=coverage_compare.Profile.map({"Man_Fit_Model":"Man Suitability","Zone_Fit_Model":"Zone Suitability"})
        fig=px.bar(coverage_compare,x="Season",y="Modeled Fit",color="Profile",barmode="group",text=coverage_compare["Modeled Fit"].round(1),color_discrete_sequence=[SCARLET,GRAY],labels={"Modeled Fit":"Modeled Fit (0–100)"})
        st.plotly_chart(style_fig(fig),use_container_width=True)
    with c2:
        td=comparison.melt(id_vars="Season",value_vars=["Third_Down_Off","Third_Down_Def"],var_name="Metric",value_name="Rate")
        td["Season"]=td["Season"].astype(int).astype(str)
        td["Metric"]=td.Metric.map({"Third_Down_Off":"Offensive Conversion %","Third_Down_Def":"Opponent Conversion %"})
        fig=px.bar(td,x="Season",y="Rate",color="Metric",barmode="group",text=td.Rate.map(lambda x:f"{x:.1f}%"),color_discrete_map={"Offensive Conversion %":SCARLET,"Opponent Conversion %":GRAY})
        st.plotly_chart(style_fig(fig),use_container_width=True)
    best_td=seasons.loc[(seasons.Third_Down_Off-seasons.Third_Down_Def).idxmax()]
    explain("Plain-English call", f"The {int(best_td.Season)} team owns the strongest combined third-down advantage in this window: {best_td.Third_Down_Off:.1f}% on offense versus {best_td.Third_Down_Def:.1f}% allowed. For 2026, the most defensible early-season coverage plan is mixed and communication-first until the new defensive starters establish evidence.")

elif page == "2026 Roster Lab":
    st.subheader("2026 Experience, Production, and Depth Architecture")
    unit=st.radio("Unit",["All","Offense","Defense"],index=0,horizontal=True)
    r=roster if unit=="All" else roster[roster.Unit==unit]
    fig=px.scatter(r,x="Experience_Score",y="Production_Score",size="Situation_Fit",color="Unit",text="Player",hover_data=["Position","Returning_Starter"],color_discrete_map={"Offense":SCARLET,"Defense":GRAY,"Special Teams":GOLD})
    fig.update_traces(textposition="top center")
    st.plotly_chart(style_fig(fig,600),use_container_width=True)
    explain("Plain-English call", "The offense has proven anchors at quarterback, running back, receiver, and four line positions. The defense has three returning starters but adds experienced transfers. That creates a high-ceiling roster with asymmetric uncertainty: offensive roles can be optimized immediately; defensive combinations should be treated as an early-season learning portfolio.")
    display_aligned_table(r.sort_values(["Unit","Situation_Fit"],ascending=[True,False]),left_columns=["Player"])

elif page == "Situational Lineups":
    st.subheader("Data-Recommended Personnel by Season and Situation")
    st.markdown('<div class="guardrail"><b>Interpretation:</b> These are the players the model says <i>should</i> form the strongest personnel group from each roster—not a reconstruction of who coaches actually deployed. Public statistics do not contain complete snap-level blocking, route, or coverage grades, so the model combines verified production, roster role, team efficiency, and position-specific fit.</div>',unsafe_allow_html=True)
    situation=st.selectbox("Game Situation",[
        "Third-and-Long Offense","Third-and-Short Offense","Goal Line / Opponent's 10",
        "Backed Up Inside Own 10","Two-Minute Offense","Man-Coverage Defense",
        "Zone-Coverage Defense","Third-and-Long Defense","Short-Yardage / Goal-Line Defense"
    ])
    include_2026=st.checkbox("Include the 2026 preseason roster model",value=True)
    lineup_years=comparison_seasons.copy()
    if include_2026 and 2026 not in lineup_years:
        lineup_years.append(2026)
    role_labels={"OL_Core":"Offensive Line Core","WR1":"WR 1","WR2":"WR 2","WR3":"WR 3","CB1":"CB 1","CB2":"CB 2","Safety1":"Safety 1","Safety2":"Safety 2"}
    results=[]
    display_cols=st.columns(min(3,max(1,len(lineup_years))))
    for i,season in enumerate(lineup_years):
        candidate=personnel[personnel.Season==season].iloc[0]
        if season == 2026:
            season_row=seasons[seasons.Season==2025].iloc[0].copy()
            season_row["Offense_Index"]=min(100,season_row.Offense_Index+7)
            season_row["Defense_Index"]=max(38,season_row.Defense_Index-27)
            season_row["Man_Fit_Model"]=max(40,season_row.Man_Fit_Model-24)
            season_row["Zone_Fit_Model"]=max(42,season_row.Zone_Fit_Model-20)
        else:
            season_row=seasons[seasons.Season==season].iloc[0]
        score=personnel_score(season_row,situation)
        confidence=int(candidate.Data_Confidence)
        roles=situation_roles(situation)
        with display_cols[i%len(display_cols)]:
            st.markdown(f'<div class="metric-card"><div class="label">{season} Recommended Group</div><div class="value">{score:.1f}</div><div class="note">Personnel fit index • Evidence confidence {confidence}/100</div></div>',unsafe_allow_html=True)
            for role in roles:
                st.markdown(f'<div class="lineup"><b>{role_labels.get(role,role)}</b><br>{candidate[role]}</div>',unsafe_allow_html=True)
        anchor=candidate.WR1 if "QB" in roles else candidate.CB1
        results.append({"Season":season,"Personnel Fit Index":score,"Evidence Confidence":confidence,"Top Skill / Coverage Anchor":anchor})
    compare_table=pd.DataFrame(results).sort_values("Personnel Fit Index",ascending=False)
    leader=compare_table.iloc[0]
    explain("What the comparison says",f"For {situation.lower()}, the {int(leader.Season)} candidate group ranks highest among the selected rosters with a {leader['Personnel Fit Index']:.1f} fit index. The index compares the surrounding team environment; the named players are the highest-priority candidate pool by position and public production evidence.")
    compare_display=compare_table.copy()
    compare_display["Season"]=compare_display["Season"].astype(int).astype(str)
    display_aligned_table(compare_display,left_columns=["Top Skill / Coverage Anchor"])
    st.caption("Confidence is highest for recent seasons with complete official statistics and established roles. The 2026 score is a preseason scenario and will become more reliable after game-level evidence is available.")

elif page == "Draft Pipeline":
    st.subheader("NFL Draft Class Strength and Development Yield")
    d=seasons[["Season","Draft_Picks","First_Rounders","Wins","Postseason"]].copy()
    projection=pd.DataFrame([{"Season":2026,"Draft_Picks":9,"First_Rounders":3,"Wins":np.nan,"Postseason":"Pre-draft projection"}])
    dd=pd.concat([d,projection],ignore_index=True)
    dd["Season Label"]=dd["Season"].astype(int).astype(str)
    fig=go.Figure()
    fig.add_bar(x=dd["Season Label"],y=dd.Draft_Picks,name="Total Picks",marker_color=GRAY,text=dd.Draft_Picks)
    fig.add_bar(x=dd["Season Label"],y=dd.First_Rounders,name="First Round",marker_color=SCARLET,text=dd.First_Rounders)
    st.plotly_chart(style_fig(fig,500),use_container_width=True)
    draft_compare=dd[dd.Season.isin(comparison_seasons+[2026])][["Season","Draft_Picks","First_Rounders","Postseason"]].copy()
    draft_compare.columns=["Draft Year","Total Picks","First-Round Picks","Season Context"]
    draft_compare["Draft Year"]=draft_compare["Draft Year"].astype(int).astype(str)
    display_aligned_table(draft_compare,left_columns=["Season Context"])
    explain("Plain-English call", "The 2016 and 2024 championship-cycle classes are the strongest recent draft-output benchmarks. The 2026 class has first-round star power, but its total size remains a projection. A strong 2026 season can increase the middle-round population by creating more evaluated snaps for the rebuilt defense.")
    st.markdown('<div class="guardrail"><b>Draft guardrail:</b> 2026 values are scenario assumptions, not declarations or final draft grades. Eligibility decisions, injuries, and player returns can materially change the class.</div>',unsafe_allow_html=True)

elif page == "Season Simulator":
    st.subheader("2026 Monte Carlo Season & Postseason Outlook")
    c1,c2,c3=st.columns(3)
    with c1: offense_adj=st.slider("Offense versus preseason baseline",-10,10,3,help="Percentage-point adjustment to every game win probability.")
    with c2: defense_adj=st.slider("Defense readiness",-10,10,-2,help="Captures how quickly the rebuilt defense stabilizes.")
    with c3: volatility=st.slider("Game-to-game volatility",1,10,5,help="Higher values widen uncertainty around every matchup.")
    probs=np.clip(schedule.Base_Win_Probability+(offense_adj+defense_adj)/100,0.05,0.98)
    rng=np.random.default_rng(42)
    n=30000
    noise=rng.normal(0,volatility/100,(n,len(probs)))
    wins=(rng.random((n,len(probs))) < np.clip(probs.to_numpy()+noise,.02,.99)).sum(axis=1)
    playoff=np.mean(wins>=10)
    quarter=np.mean(wins>=11)*.82
    semi=np.mean(wins>=11)*.55
    title=np.mean(wins>=11)*.27
    expected=wins.mean()
    conf=int(np.clip(72-volatility*2-8,45,75))
    m1,m2,m3,m4=st.columns(4)
    with m1: metric_card("Expected Regular-Season Wins",f"{expected:.1f}","12-game schedule")
    with m2: metric_card("Playoff Probability",f"{playoff:.0%}","10+ win planning threshold")
    with m3: metric_card("National Title Probability",f"{title:.0%}","Conditional path model")
    with m4: metric_card("Forecast Confidence",f"{conf}/100","Moderate preseason evidence")
    hist=pd.Series(wins).value_counts(normalize=True).sort_index()
    fig=px.bar(x=hist.index,y=hist.values,text=(hist.values*100).round(1),labels={"x":"Regular-Season Wins","y":"Simulation Probability"},color=hist.index,color_continuous_scale=["#bbb",SCARLET])
    st.plotly_chart(style_fig(fig,430),use_container_width=True)
    sched=schedule.copy(); sched["Adjusted Win Probability"]=probs
    fig=px.bar(sched,x="Opponent",y="Adjusted Win Probability",color="Tier",text=sched["Adjusted Win Probability"].map(lambda x:f"{x:.0%}"),color_discrete_map={"Elite":SCARLET,"Competitive":GRAY,"Development":"#999"})
    fig.update_yaxes(tickformat=".0%")
    st.plotly_chart(style_fig(fig,430),use_container_width=True)
    likely="College Football Playoff berth" if playoff>=.65 else "playoff bubble"
    explain("Plain-English call", f"Under the selected assumptions, the most defensible expectation is {expected:.1f} regular-season wins and a {likely}. The road games at Texas, Indiana, and USC plus home games against Oregon and Michigan create the largest probability swings. Confidence is moderate because 2026 has no observed games and eight defensive starters must be replaced.")

else:
    st.subheader("Methods, Sources, and Model Boundaries")
    st.markdown("""
**Verified sources**

- Ohio State Athletics official cumulative statistics archive (2015–2025)
- Ohio State Athletics 2026 spring game notes, published schedule, returning starters, and roster experience
- Official roster listings and player career-start context

**Model definitions**

- **Overall Index:** weighted percentile blend of winning percentage, scoring margin components, yards, and third-down performance.
- **Coverage Suitability:** defensive outcome proxy; it does not identify actual man/zone calls.
- **Roster scores:** transparent planning scores using experience, prior production, and situational fit.
- **Recommended personnel:** the strongest position-appropriate candidate group based on public roster roles, production evidence, and the selected season's team-context efficiency. It is an optimization recommendation, not the observed historical lineup.
- **Season simulation:** 30,000 seeded simulations using opponent-tier probabilities and adjustable offense, defense, and volatility assumptions.

**Known limitations**

- No licensed PFF or tracking feed is included.
- No practice, injury, availability, or internal depth-chart information is available.
- Recruiting, portal, and draft outcomes can change after publication.
- Historical archive formatting varies; recent official seasons have the strongest metric completeness.
""")
    st.markdown("**Source links:** [Ohio State 2026 roster](https://ohiostatebuckeyes.com/sports/football/roster) • [Official statistics](https://ohiostatebuckeyes.com/sports/football/stats/2025-26) • [Official 2026 spring notes](https://ohiostatebuckeyes.com/documents/download/2026/4/17/2026_Ohio_State_Football_-_Spring_Game_Notes.pdf)")
    st.caption("The source table intentionally shows every complete season; it is a data dictionary and audit surface rather than a filtered performance visual.")
    source_table=seasons.copy()
    source_table["Season"]=source_table["Season"].astype(int).astype(str)
    display_aligned_table(source_table,left_columns=["Postseason"])
