import duckdb
import plotly.graph_objects as go
import streamlit as st

from diesel_radar.config import (
    DETOUR_COST_CT,
    EUR_PER_CT_PER_YEAR,  # noqa: F401
    SUCCESS_THRESHOLD_CT,  # noqa: F401
    WAREHOUSE,
)

st.set_page_config(page_title="Diesel Radar", layout="wide")

st.title("🎯 Diesel Radar")
st.write(
    "**The lever is where to refuel, not when.** " "Find the cheapest stations and save fuel costs."
)

# ==================== PHASE 1: KPI KACHELN ====================


@st.cache_data
def load_kpi_data():
    """Load KPI values from warehouse (read-only)."""
    con = duckdb.connect(str(WAREHOUSE), read_only=True)

    # Market price: average of all hourly prices
    market_price = (
        con.sql("""
        SELECT AVG(price) FROM gold_fr_price_hourly
    """)
        .df()
        .iloc[0, 0]
    )

    sim_data = con.sql("""
        SELECT 
           AVG((market_price - price_b ) * 100)   AS b_gross_savings    
        FROM sim_fr_refuels  
        WHERE price_b IS NOT NULL                    
        LIMIT 1
    """).df()

    b_gross = sim_data.iloc[0, 0]
    b_net = b_gross - DETOUR_COST_CT
    annual = b_net * 15_840
    success = "✓ yes" if b_net >= 3.0 else "✗ no"

    con.close()
    return market_price, b_net, annual, success


# Load data
market_price, b_net_savings, annual_value, success = load_kpi_data()

# Display 4 KPI tiles
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(label="Market price", value=f"{market_price:.3f} €/l")

with col2:
    st.metric(label="Strategy B (net)", value=f"{b_net_savings:.2f} ct/l")

with col3:
    st.metric(label="Annual value", value=f"{annual_value:,.0f} €")

with col4:
    st.metric(label="Success", value=success)


# Footer
st.divider()
st.write("**Data:** Roulez-Eco (Licence Ouverte 2.0) · Fleet fictional · In-sample")


st.divider()


@st.cache_data
def load_heatmap_data():
    """Load price by weekday and hour."""
    con = duckdb.connect(str(WAREHOUSE), read_only=True)

    df = con.sql(""" 
        SELECT 
           weekday   AS weekday,
           hour      AS hour,
           avg_price AS price
        FROM gold_fr_price_by_hour
        ORDER BY weekday, hour
""").df()

    con.close()
    return df


heatmap_data = load_heatmap_data()

pivot_data = heatmap_data.pivot(index="weekday", columns="hour", values="price")

fig = go.Figure(
    data=go.Heatmap(
        z=pivot_data.values, x=pivot_data.columns, y=pivot_data.index, colorscale="RdYlGn_r"
    )
)


fig.update_layout(
    title="Cheapest hours: weekday * hour",
    xaxis_title="Hour of day",
    yaxis_title="Weekday (0=Sun, 6=Sat)",
    height=400,
)

st.plotly_chart(fig, use_container_width=True)
st.write(" Spread only 0.75 ct/l →  **H1 rejected** (need >= 3 ct/l)")


# =============== PHASE 3: RANKING ==================


@st.cache_data
def load_ranking_data():
    """Load top 10 cheapest and most expensive stations"""
    con = duckdb.connect(str(WAREHOUSE), read_only=True)

    cheapest = con.sql(""" 
       SELECT 
          station_id,
          avg_dev_ct  

       FROM gold_fr_station_rank 
       ORDER BY avg_dev_ct ASC
       LIMIT 10

""").df()

    priciest = con.sql(""" 
    SELECT 
       station_id,
       avg_dev_ct    
    
    FROM gold_fr_station_rank
    ORDER BY avg_dev_ct DESC
    LIMIT 10
      
    """).df()

    con.close()
    return cheapest, priciest


cheapest, priciest = load_ranking_data()

cheapest["label"] = cheapest["station_id"].astype(str)
priciest["label"] = priciest["station_id"].astype(str)
col1, col2 = st.columns(2)

with col1:
    fig_cheap = go.Figure(
        data=go.Bar(
            x=cheapest["label"],
            y=cheapest["avg_dev_ct"],
            marker_color="green",
            text=cheapest["avg_dev_ct"].round(2),
            textposition="auto",
        )
    )

    fig_cheap.update_layout(
        title="TOP  10 Cheapest Stations",
        xaxis_title="Station ID",
        yaxis_title="Deviation from market (ct/l)",
        height=500,
        showlegend=False,
        xaxis=dict(type="category"),
    )
    st.plotly_chart(fig_cheap, use_container_width=True)


with col2:
    fig_dear = go.Figure(
        data=go.Bar(
            x=priciest["label"],
            y=priciest["avg_dev_ct"],
            marker_color="red",
            text=priciest["avg_dev_ct"].round(2),
            textposition="auto",
        )
    )

    fig_dear.update_layout(
        title="TOP 10 most Expensive Stations",
        xaxis_title="Station ID",
        yaxis_title="Deviation from market (ct/l)",
        height=500,
        showlegend=False,
        xaxis=dict(type="category"),
    )

    st.plotly_chart(fig_dear, use_container_width=True)


# ============= PHASE 4: SIMULATION ===============


st.write("### Refuel simulation: Strategy A vs. B")


@st.cache_data
def load_simulation_data():
    """Load refuel results for histogram"""
    con = duckdb.connect(str(WAREHOUSE), read_only=True)

    df = con.sql("""
    SELECT
      (market_price - price_a) * 100 AS savings_a,
      (market_price - price_b) * 100 AS savings_b

    FROM sim_fr_refuels
    WHERE price_b IS NOT NULL

""").df()

    con.close()
    return df


sim_data = load_simulation_data()


fig = go.Figure()

fig.add_trace(
    go.Histogram(x=sim_data["savings_a"], name="Strategy A", marker_color="blue", opacity=0.7)
)

fig.add_trace(
    go.Histogram(x=sim_data["savings_b"], name="Strategy B", marker_color="green", opacity=0.7)
)

fig.update_layout(
    title="Distribution of savings per stop",
    xaxis_title="Savings (ct/l)",
    yaxis_title="Number of stops",
    barmode="overlay",
    height=400,
)

st.plotly_chart(fig, use_container_width=True)
st.write("Strategy B (green) saves more at most stops compared to Strategy A (blue).")
