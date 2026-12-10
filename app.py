import os
import pandas as pd
import plotly.express as px
from dash import Dash, html, dcc, Input, Output

app = Dash(__name__, title="Malaria and Student Health - Veritas University")
server = app.server  # gunicorn app:server needs this line

HERE = os.path.dirname(os.path.abspath(__file__))
mal = pd.read_csv(os.path.join(HERE, "data", "agg_malaria.csv"), keep_default_na=False)
lec = pd.read_csv(os.path.join(HERE, "data", "agg_lectures.csv"), keep_default_na=False)
hos = pd.read_csv(os.path.join(HERE, "data", "agg_hostel.csv"), keep_default_na=False)

NETS = ["Yes, every night", "Sometimes", "No", "I do not have a mosquito net"]
WINDOWS = ["Yes", "No", "Not sure"]
DRAIN = ["Good", "Fair", "Poor", "Not sure"]
LECS = ["None", "1-2 lectures", "3-5 lectures", "6+ lectures", "Not sure"]
BLUE, RED, GREY = "#1f4e79", "#c0392b", "#7f8c8d"


def pick(d, nets, wins, drains):
    return d[d["Mosquito_Net"].isin(nets) & d["Window_Net"].isin(wins) & d["Drainage"].isin(drains)]


def pct_malaria(d, by):
    """% with malaria among those who gave a clear answer (Not sure excluded)."""
    d = d[d["Had_Malaria"] != "Not sure"]
    t = d.pivot_table(index=by, columns="Had_Malaria", values="n", aggfunc="sum", fill_value=0)
    for c in ("Yes", "No"):
        if c not in t:
            t[c] = 0
    t["total"] = t["Yes"] + t["No"]
    t["pct"] = (t["Yes"] / t["total"] * 100).round(1)
    return t.reset_index()


def style(fig, title, xt=None, yt=None):
    fig.update_layout(title=title, template="plotly_white", margin=dict(t=50, b=40, l=40, r=10),
                      xaxis_title=xt, yaxis_title=yt, showlegend=False)
    return fig


def bar_pct(t, by, order, title):
    t = t.set_index(by).reindex([o for o in order if o in set(t[by])]).reset_index()
    fig = px.bar(t, x=by, y="pct", text=t["pct"].astype(str) + "% (n=" + t["total"].astype(str) + ")",
                 color_discrete_sequence=[BLUE])
    fig.update_yaxes(range=[0, 110])
    return style(fig, title, None, "Students with malaria (%)")


def kpi(label, value):
    return html.Div([html.Div(value, className="kv"), html.Div(label, className="kl")], className="kpi")


def card(q, finding_id, graph_id):
    return html.Div([html.H3(q), html.Div(id=finding_id, className="finding"), dcc.Graph(id=graph_id)], className="card")


app.layout = html.Div([
    html.H1("Malaria and Student Health at Veritas University"),
    html.P("SEN 381 - Group 1 | Survey of 150 students | Use the filters to explore the answers"),
    html.Div(id="kpis", className="kpirow"),
    html.Div([
        html.Div([html.B("Mosquito net use"), dcc.Checklist(NETS, NETS, id="nets")], className="filt"),
        html.Div([html.B("Window nets in room"), dcc.Checklist(WINDOWS, WINDOWS, id="wins", inline=True)], className="filt"),
        html.Div([html.B("Drainage around hostel"), dcc.Checklist(DRAIN, DRAIN, id="drains", inline=True)], className="filt"),
    ], className="filters"),
    card("Q1. What proportion of students had malaria this session?", "f1", "g1"),
    card("Q2. Is mosquito net use associated with malaria?", "f2", "g2"),
    card("Q3. Does the hostel environment relate to malaria? (hostel and window nets)", "f3", "g3"),
    dcc.Graph(id="g3b"),
    card("Q4. Is poor drainage associated with malaria?", "f4", "g4"),
    card("Q5. How many lectures do students miss because of malaria?", "f5", "g5"),
    html.P("Data: primary survey, Veritas University. Group counts only; no personal data is published. "
           "Associations do not prove cause.", className="foot"),
], className="page")


@app.callback(
    Output("kpis", "children"),
    Output("f1", "children"), Output("g1", "figure"),
    Output("f2", "children"), Output("g2", "figure"),
    Output("f3", "children"), Output("g3", "figure"), Output("g3b", "figure"),
    Output("f4", "children"), Output("g4", "figure"),
    Output("f5", "children"), Output("g5", "figure"),
    Input("nets", "value"), Input("wins", "value"), Input("drains", "value"),
)
def update(nets, wins, drains):
    m = pick(mal, nets or [], wins or [], drains or [])
    l = pick(lec, nets or [], wins or [], drains or [])
    if m.empty:
        empty = px.bar(title="No students match these filters")
        return ([kpi("Respondents", "0")], "No data for this selection.", empty, "", empty, "", empty, empty, "", empty, "", empty)

    total = int(m["n"].sum())
    ov = pct_malaria(m.assign(All="All"), "All").iloc[0]
    # Q1
    cnt = m.groupby("Had_Malaria", as_index=False)["n"].sum()
    g1 = px.bar(cnt, x="Had_Malaria", y="n", text="n", color_discrete_sequence=[BLUE],
                category_orders={"Had_Malaria": ["Yes", "No", "Not sure"]})
    g1 = style(g1, "Had malaria this session?", None, "Students")
    f1 = f"{ov['pct']:.0f}% of students who gave a clear answer ({int(ov['Yes'])} of {int(ov['total'])}) had malaria at least once this session."
    # Q2
    t2 = pct_malaria(m, "Mosquito_Net")
    g2 = bar_pct(t2, "Mosquito_Net", NETS, "Malaria rate by mosquito net use")
    f2 = "Malaria rates are similar whatever the net habit, so net use alone shows no clear link in this sample."
    # Q3
    t3w = pct_malaria(m, "Window_Net")
    g3 = bar_pct(t3w, "Window_Net", WINDOWS, "Malaria rate by window nets in the room")
    h = hos[hos["Had_Malaria"] != "Not sure"].pivot_table(index="Hostel_Group", columns="Had_Malaria", values="n", aggfunc="sum", fill_value=0)
    h["total"] = h["Yes"] + h["No"]; h["pct"] = (h["Yes"] / h["total"] * 100).round(1)
    h = h.reset_index().sort_values("pct")
    g3b = px.bar(h, x="pct", y="Hostel_Group", orientation="h", text=h["pct"].astype(str) + "% (n=" + h["total"].astype(str) + ")",
                 color_discrete_sequence=[BLUE])
    g3b = style(g3b, "Malaria rate by hostel (all students; not affected by filters)", "Students with malaria (%)", None)
    f3 = "Rooms without window nets show higher malaria rates; hostel rates differ, but most hostels have few respondents."
    # Q4
    t4 = pct_malaria(m, "Drainage")
    g4 = bar_pct(t4, "Drainage", DRAIN, "Malaria rate by drainage condition")
    f4 = "Students near poor drainage had the highest malaria rate of any group."
    # Q5
    lc = l.groupby("Lectures", as_index=False)["n"].sum()
    lc = lc.set_index("Lectures").reindex([x for x in LECS if x in set(lc["Lectures"])]).reset_index()
    g5 = px.bar(lc, x="Lectures", y="n", text="n", color_discrete_sequence=[BLUE])
    g5 = style(g5, "Lectures missed because of malaria", None, "Students")
    answered = lc[lc["Lectures"] != "Not sure"]["n"].sum()
    missed = lc[~lc["Lectures"].isin(["None", "Not sure"])]["n"].sum()
    f5 = f"{missed / answered * 100:.0f}% of students who answered ({int(missed)} of {int(answered)}) missed at least one lecture." if answered else ""

    poor = t4[t4["Drainage"] == "Poor"]
    kpis = [kpi("Respondents (selected)", str(total)),
            kpi("Had malaria", f"{ov['pct']:.0f}%"),
            kpi("Malaria rate, poor drainage", f"{poor['pct'].iloc[0]:.0f}%" if len(poor) else "n/a"),
            kpi("Missed 1+ lectures", f"{missed / answered * 100:.0f}%" if answered else "n/a")]
    return kpis, f1, g1, f2, g2, f3, g3, g3b, f4, g4, f5, g5


if __name__ == "__main__":
    app.run(debug=True)
