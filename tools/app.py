from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"

COUNTRY_NAMES = {
    "AE": "United Arab Emirates", "AR": "Argentina", "AT": "Austria", "AU": "Australia",
    "BE": "Belgium", "BG": "Bulgaria", "BR": "Brazil", "CA": "Canada", "CH": "Switzerland",
    "CL": "Chile", "CN": "China", "CO": "Colombia", "CR": "Costa Rica", "CZ": "Czechia",
    "DE": "Germany", "DK": "Denmark", "DO": "Dominican Republic", "EC": "Ecuador",
    "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GB": "United Kingdom",
    "GR": "Greece", "ID": "Indonesia", "IN": "India", "IR": "Iran", "IT": "Italy",
    "JP": "Japan", "KE": "Kenya", "KR": "South Korea", "KZ": "Kazakhstan", "LK": "Sri Lanka",
    "LT": "Lithuania", "LU": "Luxembourg", "MX": "Mexico", "MY": "Malaysia", "NG": "Nigeria",
    "NL": "Netherlands", "NO": "Norway", "NZ": "New Zealand", "PE": "Peru", "PH": "Philippines",
    "PL": "Poland", "PT": "Portugal", "RO": "Romania", "RS": "Serbia", "RU": "Russia",
    "SA": "Saudi Arabia", "SE": "Sweden", "SG": "Singapore", "SI": "Slovenia",
    "SV": "El Salvador", "TR": "Turkey", "TW": "Taiwan", "UA": "Ukraine", "US": "United States",
    "VE": "Venezuela", "ZA": "South Africa",
}

ISO3 = {
    "AE": "ARE", "AR": "ARG", "AT": "AUT", "AU": "AUS", "BE": "BEL", "BG": "BGR",
    "BR": "BRA", "CA": "CAN", "CH": "CHE", "CL": "CHL", "CN": "CHN", "CO": "COL",
    "CR": "CRI", "CZ": "CZE", "DE": "DEU", "DK": "DNK", "DO": "DOM", "EC": "ECU",
    "EE": "EST", "ES": "ESP", "FI": "FIN", "FR": "FRA", "GB": "GBR", "GR": "GRC",
    "ID": "IDN", "IN": "IND", "IR": "IRN", "IT": "ITA", "JP": "JPN", "KE": "KEN",
    "KR": "KOR", "KZ": "KAZ", "LK": "LKA", "LT": "LTU", "LU": "LUX", "MX": "MEX",
    "MY": "MYS", "NG": "NGA", "NL": "NLD", "NO": "NOR", "NZ": "NZL", "PE": "PER",
    "PH": "PHL", "PL": "POL", "PT": "PRT", "RO": "ROU", "RS": "SRB", "RU": "RUS",
    "SA": "SAU", "SE": "SWE", "SG": "SGP", "SI": "SVN", "SV": "SLV", "TR": "TUR",
    "TW": "TWN", "UA": "UKR", "US": "USA", "VE": "VEN", "ZA": "ZAF",
}

combos = pd.read_csv(DATA_DIR / "best_region_combinations.csv")
full_rtt = pd.read_csv(DATA_DIR / "latency_by_region_country.csv")

st.title("Server Placement Decision Tool")
st.caption("A Data-Driven Product and Infrastructure Decision Framework for Live-Service Games — x24244155")
st.write(
    "Every number below is read from this project's processed dataset "
    "(3,945 RIPE Atlas probe x region measurements, 994 probes, 59 countries with a "
    "stable, >=3-probe aggregate). Nothing is simulated for this demo."
)

st.header("1. Pick a server budget")
budget = st.radio(
    "How many server regions can your studio afford?",
    [1, 2, 3],
    index=1,
    horizontal=True,
)

combo_row = combos[combos["n_regions"] == budget].iloc[0]
regions_in_combo = combo_row["best_combination"].split(" + ")
st.write(f"Recommended deployment: **{combo_row['best_combination']}**")
st.write(
    f"Covers **{combo_row['pct_countries_covered']}%** of the 59 measured countries "
    "at a practical 100ms threshold, found by testing every combination of regions."
)

st.table(
    combos.rename(
        columns={
            "n_regions": "Regions",
            "best_combination": "Best combination",
            "pct_countries_covered": "% countries covered",
        }
    )
)

st.header("2. Check a specific market")

codes = sorted(full_rtt["probe_country"].unique())
options = [f"{COUNTRY_NAMES.get(c, c)} ({c})" for c in codes]
default_index = options.index(next(o for o in options if o.endswith("(DE)")))
choice = st.selectbox("Target country", options, index=default_index)
code = choice.split("(")[-1].rstrip(")")

sub = (
    full_rtt[full_rtt["probe_country"] == code][["region", "rtt_median", "n_probes"]]
    .sort_values("rtt_median")
    .rename(columns={"region": "Region", "rtt_median": "Median RTT (ms)", "n_probes": "Probes"})
    .reset_index(drop=True)
)
st.table(sub)

best_region = sub.iloc[0]["Region"]
best_rtt = sub.iloc[0]["Median RTT (ms)"]
st.write(f"Best single region for this market: **{best_region}** at {best_rtt:.1f} ms.")

combo_best = sub[sub["Region"].isin(regions_in_combo)]["Median RTT (ms)"].min()
covered = combo_best <= 100
status = "covered" if covered else "NOT covered"
st.write(
    f"Your chosen budget ({combo_row['best_combination']}) reaches this market at "
    f"**{combo_best:.1f} ms** — {status} under the 100ms practical playability threshold."
)

st.header("3. See it on the map")
st.write(
    "Hover over any shaded country to see its name and numbers. Green means the budget "
    "picked above reaches it within the strict 60ms threshold, orange means it only "
    "reaches the practical 100ms threshold, and red means it is not reached at all. "
    "The country picked above is outlined in blue."
)

best_per_country = (
    full_rtt.sort_values("rtt_median")
    .groupby("probe_country", as_index=False)
    .first()[["probe_country", "region", "rtt_median"]]
    .rename(columns={"region": "best_region", "rtt_median": "best_rtt"})
)
combo_rtt = (
    full_rtt[full_rtt["region"].isin(regions_in_combo)]
    .groupby("probe_country")["rtt_median"]
    .min()
)
best_per_country["combo_rtt"] = best_per_country["probe_country"].map(combo_rtt)
best_per_country["country"] = best_per_country["probe_country"].map(COUNTRY_NAMES)
best_per_country["iso3"] = best_per_country["probe_country"].map(ISO3)


def tier(rtt):
    if rtt <= 60:
        return "Covered (<=60ms)"
    if rtt <= 100:
        return "Playable (60-100ms)"
    return "Not covered (>100ms)"


best_per_country["tier"] = best_per_country["combo_rtt"].apply(tier)
n_covered = (best_per_country["combo_rtt"] <= 100).sum()
st.write(f"**{n_covered} of 59** measured countries covered at this budget (<=100ms).")

best_per_country["status"] = best_per_country["tier"]
best_per_country.loc[best_per_country["probe_country"] == code, "status"] = "Selected market"

map_fig = px.choropleth(
    best_per_country,
    locations="iso3",
    locationmode="ISO-3",
    color="status",
    category_orders={
        "status": [
            "Covered (<=60ms)",
            "Playable (60-100ms)",
            "Not covered (>100ms)",
            "Selected market",
        ]
    },
    color_discrete_map={
        "Covered (<=60ms)": "#0ca30c",
        "Playable (60-100ms)": "#eb6834",
        "Not covered (>100ms)": "#d03b3b",
        "Selected market": "#2a78d6",
    },
    hover_name="country",
    hover_data={"iso3": False, "status": False, "tier": True, "best_region": True, "best_rtt": ":.1f"},
    template="plotly_white",
)
map_fig.update_traces(marker_line_color="white", marker_line_width=0.5)
map_fig.for_each_trace(
    lambda t: t.update(marker_line_color="#0b0b0b", marker_line_width=2.5)
    if t.name == "Selected market"
    else None
)
map_fig.update_geos(
    showcountries=True,
    showcoastlines=False,
    showland=True,
    landcolor="white",
    showocean=True,
    oceancolor="white",
    showlakes=False,
    bgcolor="white",
    projection_type="natural earth",
)
map_fig.update_layout(
    margin=dict(l=0, r=0, t=10, b=0),
    height=420,
    showlegend=True,
    legend=dict(orientation="h", yanchor="bottom", y=0.02, xanchor="left", x=0.02, title=None),
    paper_bgcolor="white",
    plot_bgcolor="white",
)
st.plotly_chart(map_fig, use_container_width=True)
