from pathlib import Path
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
.metric-card { background:#fff; border:1px solid #ddd; border-top:5px solid #BA0C2F; padding:18px; border-radius:15px; min-height:130px; box-shadow:0 7px 22px #00000010; }
.metric-card .label { color:#555; font-weight:700; font-size:.9rem; text-transform:uppercase; letter-spacing:.04em; }
.metric-card .value { color:#BA0C2F; font-size:2rem; font-weight:900; margin-top:7px; }
.metric-card .note { color:#555; font-size:.85rem; }
.callout { background:#fff; color:#222; border-left:7px solid #BA0C2F; border-radius:12px; padding:16px 20px; margin:12px 0 20px; }
.guardrail { background:#fff6dc; border-left:6px solid #D6A11D; color:#302500; padding:14px 18px; border-radius:10px; }
.lineup { background:#fff; border:1px solid #ddd; border-radius:14px; padding:16px; }
.lineup b { color:#BA0C2F; }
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
    return seasons, schedule, roster

seasons, schedule, roster = load_data()

def metric_card(label, value, note=""):
    st.markdown(f'<div class="metric-card"><div class="label">{label}</div><div class="value">{value}</div><div class="note">{note}</div></div>', unsafe_allow_html=True)

def explain(title, text):
    st.markdown(f'<div class="callout"><b>{title}</b><br>{text}</div>', unsafe_allow_html=True)

def style_fig(fig, height=450):
    fig.update_layout(height=height, paper_bgcolor="white", plot_bgcolor="white", font=dict(color="#222", size=14), margin=dict(l=30,r=25,t=60,b=45), legend_title_text="")
    fig.update_xaxes(gridcolor="#ececec", linecolor="#aaa")
    fig.update_yaxes(gridcolor="#ececec", linecolor="#aaa")
    return fig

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

historical_pages = {"Executive War Room", "Era & Unit Rankings", "Coverage & Third Down", "Draft Pipeline"}
if page in historical_pages:
    st.markdown(
        f'<div class="callout"><b>Active comparison:</b> {", ".join(map(str, comparison_seasons))}. '
        'Historical rankings use complete-season results; the 2026 profile is shown separately as a preseason model.</div>',
        unsafe_allow_html=True,
    )
elif page in {"2026 Roster Lab", "Situational Lineups", "Season Simulator"}:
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
    st.dataframe(table.sort_values("Season",ascending=False),use_container_width=True,hide_index=True)

elif page == "Coverage & Third Down":
    st.subheader("Coverage Suitability and Money-Down Performance")
    st.markdown('<div class="guardrail"><b>Critical limitation:</b> Public season statistics do not reliably record whether every snap was man or zone. The charts below measure <i>scheme suitability</i> from scoring defense, yards allowed, and third-down stops. They are not verified coverage frequencies or PFF grades.</div>',unsafe_allow_html=True)
    c1,c2=st.columns(2)
    with c1:
        coverage_compare=comparison.melt(id_vars="Season",value_vars=["Man_Fit_Model","Zone_Fit_Model"],var_name="Profile",value_name="Modeled Fit")
        coverage_compare["Profile"]=coverage_compare.Profile.map({"Man_Fit_Model":"Man Suitability","Zone_Fit_Model":"Zone Suitability"})
        fig=px.bar(coverage_compare,x="Season",y="Modeled Fit",color="Profile",barmode="group",text=coverage_compare["Modeled Fit"].round(1),color_discrete_sequence=[SCARLET,GRAY],labels={"Modeled Fit":"Modeled Fit (0–100)"})
        st.plotly_chart(style_fig(fig),use_container_width=True)
    with c2:
        td=comparison.melt(id_vars="Season",value_vars=["Third_Down_Off","Third_Down_Def"],var_name="Metric",value_name="Rate")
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
    st.dataframe(r.sort_values(["Unit","Situation_Fit"],ascending=[True,False]),use_container_width=True,hide_index=True)

elif page == "Situational Lineups":
    st.subheader("Recommended Situational Personnel — Provisional Model")
    situation=st.selectbox("Game Situation",["Base Offense (11 personnel)","Short Yardage / Goal Line","Third-and-Long Offense","Base Defense (4-2-5)","Nickel / Passing Down","Dime / Two-Minute"])
    lineups={
      "Base Offense (11 personnel)":{"QB":"Julian Sayin","RB":"Bo Jackson","WR":"Jeremiah Smith • Brandon Inniss • Devin McCuin","TE":"Mason Williams","OL":"Phillip Daniels • Luke Montgomery • Carson Hinzman • Austin Siereveld • competition at RT"},
      "Short Yardage / Goal Line":{"QB":"Julian Sayin","RB":"Bo Jackson","WR":"Jeremiah Smith • Brandon Inniss","TE":"Mason Williams • Hunter Welcing","OL":"Daniels • Montgomery • Hinzman • Siereveld • best power-grade RT"},
      "Third-and-Long Offense":{"QB":"Julian Sayin","RB":"Bo Jackson","WR":"Jeremiah Smith • Brandon Inniss • Kyle Parker","TE / Flex":"Mason Williams","Protection":"Five best pass protectors; release RB only after pressure check"},
      "Base Defense (4-2-5)":{"EDGE":"Kenyatta Jackson Jr. • Qua Russaw","DT":"James Smith • John Walker","LB":"Christian Alliegro • Riley Pettijohn","CB":"Jermaine Mathews Jr. • Earl Little Jr.","SAF / Nickel":"Jaylen McClain • Terry Moore • Devin Sanchez"},
      "Nickel / Passing Down":{"Rush":"Kenyatta Jackson Jr. • Qua Russaw • Beau Atkinson • James Smith","LB":"Christian Alliegro","CB":"Jermaine Mathews Jr. • Earl Little Jr. • Devin Sanchez","SAF":"Jaylen McClain • Terry Moore"},
      "Dime / Two-Minute":{"Rush":"Jackson Jr. • Russaw • Atkinson","Spy / Hook":"Alliegro","Coverage":"Mathews Jr. • Little Jr. • Sanchez • McClain • Moore • best camp dime DB"}
    }
    selected=lineups[situation]
    cols=st.columns(min(3,len(selected)))
    for i,(role,names) in enumerate(selected.items()):
        with cols[i%len(cols)]: st.markdown(f'<div class="lineup"><b>{role}</b><br>{names}</div>',unsafe_allow_html=True)
    explain("How this was determined", "The model prioritizes returning-start experience, documented production, positional fit, and the specific stress created by the situation. It does not have camp practice grades, injuries, availability, or the coaches’ current installation. Use it as a question generator and personnel comparison—not as an official depth chart.")
    st.markdown("**Highest-leverage unresolved competitions:** right tackle, second linebacker, interior defensive rotation, third corner/nickel, and the final pass-rush package.")

elif page == "Draft Pipeline":
    st.subheader("NFL Draft Class Strength and Development Yield")
    d=seasons[["Season","Draft_Picks","First_Rounders","Wins","Postseason"]].copy()
    projection=pd.DataFrame([{"Season":2026,"Draft_Picks":9,"First_Rounders":3,"Wins":np.nan,"Postseason":"Pre-draft projection"}])
    dd=pd.concat([d,projection],ignore_index=True)
    fig=go.Figure()
    fig.add_bar(x=dd.Season,y=dd.Draft_Picks,name="Total Picks",marker_color=GRAY,text=dd.Draft_Picks)
    fig.add_bar(x=dd.Season,y=dd.First_Rounders,name="First Round",marker_color=SCARLET,text=dd.First_Rounders)
    fig.add_vrect(x0=2025.5,x1=2026.5,fillcolor=GOLD,opacity=.12,line_width=0,annotation_text="Modeled")
    st.plotly_chart(style_fig(fig,500),use_container_width=True)
    draft_compare=dd[dd.Season.isin(comparison_seasons+[2026])][["Season","Draft_Picks","First_Rounders","Postseason"]].copy()
    draft_compare.columns=["Draft Year","Total Picks","First-Round Picks","Season Context"]
    st.dataframe(draft_compare,use_container_width=True,hide_index=True)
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
- **Season simulation:** 30,000 seeded simulations using opponent-tier probabilities and adjustable offense, defense, and volatility assumptions.

**Known limitations**

- No licensed PFF or tracking feed is included.
- No practice, injury, availability, or internal depth-chart information is available.
- Recruiting, portal, and draft outcomes can change after publication.
- Historical archive formatting varies; recent official seasons have the strongest metric completeness.
""")
    st.markdown("**Source links:** [Ohio State 2026 roster](https://ohiostatebuckeyes.com/sports/football/roster) • [Official statistics](https://ohiostatebuckeyes.com/sports/football/stats/2025-26) • [Official 2026 spring notes](https://ohiostatebuckeyes.com/documents/download/2026/4/17/2026_Ohio_State_Football_-_Spring_Game_Notes.pdf)")
    st.caption("The source table intentionally shows every complete season; it is a data dictionary and audit surface rather than a filtered performance visual.")
    st.dataframe(seasons,use_container_width=True,hide_index=True)
