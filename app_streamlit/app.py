"""
Dashboard Streamlit - Superstore Sales Analysis
"""

import sys
from pathlib import Path

# Allow importing the shared module from sibling directory
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import plotly.express as px
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import dendrogram
import pandas as pd

from shared.data_loader import (
    load_data,
    compute_kpis,
    get_top_items,
    get_monthly_sales,
    run_clustering,
)
from shared.constants import (
    COLORS,
    CATEGORY_COLORS,
    COLOR_SEQUENCE,
    KPI_LABELS,
    REGIONS,
    CATEGORIES,
)

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Superstore Dashboard",
    page_icon=":bar_chart:",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Custom CSS for KPI cards
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <style>
    [data-testid="stMetric"] {{
        background-color: {COLORS["light"]};
        border-radius: 8px;
        padding: 12px 16px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }}
    [data-testid="stMetricLabel"] {{
        color: {COLORS["primary"]};
        font-weight: 600;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Data loading (cached)
# ---------------------------------------------------------------------------
@st.cache_data
def cached_load_data():
    return load_data()


@st.cache_data
def cached_run_clustering(n_clusters: int):
    df = cached_load_data()
    return run_clustering(df, n_clusters=n_clusters)


df = cached_load_data()

# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Aller a",
    [
        "Vue Globale",
        "Analyse Produits",
        "Analyse Geographique",
        "Clustering (CAH Ward)",
    ],
)

st.sidebar.markdown("---")
st.sidebar.caption("Superstore Dashboard - Streamlit")

# =========================================================================
# Helper: Plotly layout defaults
# =========================================================================
PLOTLY_LAYOUT = dict(
    plot_bgcolor="white",
    paper_bgcolor="white",
    font_color=COLORS["primary"],
    margin=dict(l=40, r=20, t=40, b=40),
)


def apply_layout(fig, **kwargs):
    """Apply default layout + overrides to a plotly figure."""
    fig.update_layout(**{**PLOTLY_LAYOUT, **kwargs})
    return fig


# =========================================================================
# PAGE 1 : Vue Globale
# =========================================================================
if page == "Vue Globale":
    st.title("Vue Globale")

    # -- Category filter --------------------------------------------------
    cat_options = ["Toutes"] + CATEGORIES
    selected_cat = st.selectbox("Categorie", cat_options, index=0)

    filtered = df if selected_cat == "Toutes" else df[df["Category"] == selected_cat]

    # -- KPI cards --------------------------------------------------------
    kpis = compute_kpis(filtered)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(KPI_LABELS["total_sales"], f"${kpis['total_sales']:,.0f}")
    c2.metric(KPI_LABELS["total_profit"], f"${kpis['total_profit']:,.0f}")
    c3.metric(KPI_LABELS["nb_orders"], f"{kpis['nb_orders']:,}")
    c4.metric(KPI_LABELS["avg_margin"], f"{kpis['avg_margin']:.1f} %")

    st.markdown("---")

    # -- Sales by Category ------------------------------------------------
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Ventes par Categorie")
        sales_cat = get_top_items(filtered, "Category", "Sales", n=10)
        fig = px.bar(
            sales_cat,
            x="Category",
            y="Sales",
            color="Category",
            color_discrete_map=CATEGORY_COLORS,
            text_auto=",.0f",
        )
        apply_layout(fig, showlegend=False, xaxis_title="", yaxis_title="Ventes ($)")
        st.plotly_chart(fig, use_container_width=True)

    # -- Profit by Sub-Category (top 10) ----------------------------------
    with col_right:
        st.subheader("Profit par Sous-Categorie (Top 10)")
        profit_sub = get_top_items(filtered, "Sub_Category", "Profit", n=10)
        fig = px.bar(
            profit_sub,
            x="Profit",
            y="Sub_Category",
            orientation="h",
            color_discrete_sequence=[COLORS["accent"]],
            text_auto=",.0f",
        )
        apply_layout(
            fig,
            yaxis=dict(categoryorder="total ascending"),
            xaxis_title="Profit ($)",
            yaxis_title="",
        )
        st.plotly_chart(fig, use_container_width=True)

    # -- Monthly sales trend ----------------------------------------------
    st.subheader("Evolution Mensuelle des Ventes")
    monthly = get_monthly_sales(filtered)
    fig = px.line(
        monthly,
        x="Month",
        y="Sales",
        markers=True,
        color_discrete_sequence=[COLORS["secondary"]],
    )
    apply_layout(fig, xaxis_title="Mois", yaxis_title="Ventes ($)")
    st.plotly_chart(fig, use_container_width=True)

# =========================================================================
# PAGE 2 : Analyse Produits
# =========================================================================
elif page == "Analyse Produits":
    st.title("Analyse Produits")

    # -- Filters ----------------------------------------------------------
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        cat_sel = st.selectbox("Categorie", ["Toutes"] + CATEGORIES, key="prod_cat")
    filtered = df if cat_sel == "Toutes" else df[df["Category"] == cat_sel]

    with col_f2:
        sub_cats = ["Toutes"] + sorted(filtered["Sub_Category"].unique().tolist())
        sub_sel = st.selectbox("Sous-Categorie", sub_cats, key="prod_sub")
    if sub_sel != "Toutes":
        filtered = filtered[filtered["Sub_Category"] == sub_sel]

    # -- KPI cards --------------------------------------------------------
    kpis = compute_kpis(filtered)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(KPI_LABELS["total_sales"], f"${kpis['total_sales']:,.0f}")
    c2.metric(KPI_LABELS["total_profit"], f"${kpis['total_profit']:,.0f}")
    c3.metric(KPI_LABELS["nb_orders"], f"{kpis['nb_orders']:,}")
    c4.metric(KPI_LABELS["avg_margin"], f"{kpis['avg_margin']:.1f} %")

    st.markdown("---")

    # -- Scatter: Sales vs Profit -----------------------------------------
    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("Ventes vs Profit")
        fig = px.scatter(
            filtered,
            x="Sales",
            y="Profit",
            color="Category",
            color_discrete_map=CATEGORY_COLORS,
            opacity=0.6,
            hover_data=["Sub_Category"],
        )
        apply_layout(fig, xaxis_title="Ventes ($)", yaxis_title="Profit ($)")
        st.plotly_chart(fig, use_container_width=True)

    # -- Box plot: Sales distribution by Category -------------------------
    with col_right:
        st.subheader("Distribution des Ventes par Categorie")
        fig = px.box(
            filtered,
            x="Category",
            y="Sales",
            color="Category",
            color_discrete_map=CATEGORY_COLORS,
        )
        apply_layout(fig, showlegend=False, xaxis_title="", yaxis_title="Ventes ($)")
        st.plotly_chart(fig, use_container_width=True)

    # -- Table: Top 10 products -------------------------------------------
    st.subheader("Top 10 Produits par Ventes")
    top10 = get_top_items(filtered, "Sub_Category", "Sales", n=10)
    top10.columns = ["Sous-Categorie", "Ventes ($)"]
    top10["Ventes ($)"] = top10["Ventes ($)"].map(lambda v: f"${v:,.0f}")
    st.dataframe(top10, use_container_width=True, hide_index=True)

# =========================================================================
# PAGE 3 : Analyse Geographique
# =========================================================================
elif page == "Analyse Geographique":
    st.title("Analyse Geographique")

    # -- Region filter ----------------------------------------------------
    region_sel = st.selectbox("Region", ["Toutes"] + REGIONS, key="geo_region")
    filtered = df if region_sel == "Toutes" else df[df["Region"] == region_sel]

    # -- KPIs -------------------------------------------------------------
    nb_cities = filtered["City"].nunique()
    avg_sales_order = filtered["Sales"].mean() if len(filtered) > 0 else 0
    kpis = compute_kpis(filtered)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Villes Uniques", f"{nb_cities}")
    c2.metric("Ventes Moy. / Commande", f"${avg_sales_order:,.0f}")
    c3.metric(KPI_LABELS["total_sales"], f"${kpis['total_sales']:,.0f}")
    c4.metric(KPI_LABELS["total_profit"], f"${kpis['total_profit']:,.0f}")

    st.markdown("---")

    # -- Bar: Sales by State (top 10) -------------------------------------
    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("Ventes par Etat (Top 10)")
        top_states = get_top_items(filtered, "State", "Sales", n=10)
        fig = px.bar(
            top_states,
            x="Sales",
            y="State",
            orientation="h",
            color_discrete_sequence=[COLORS["accent"]],
            text_auto=",.0f",
        )
        apply_layout(
            fig,
            yaxis=dict(categoryorder="total ascending"),
            xaxis_title="Ventes ($)",
            yaxis_title="",
        )
        st.plotly_chart(fig, use_container_width=True)

    # -- Scatter: Sales vs Profit by Region -------------------------------
    with col_right:
        st.subheader("Ventes vs Profit par Region")
        region_agg = (
            filtered.groupby("Region")
            .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
            .reset_index()
        )
        fig = px.scatter(
            region_agg,
            x="Sales",
            y="Profit",
            color="Region",
            size="Sales",
            color_discrete_sequence=COLOR_SEQUENCE,
            text="Region",
        )
        apply_layout(fig, xaxis_title="Ventes ($)", yaxis_title="Profit ($)")
        fig.update_traces(textposition="top center")
        st.plotly_chart(fig, use_container_width=True)

# =========================================================================
# PAGE 4 : Clustering (CAH Ward)
# =========================================================================
elif page == "Clustering (CAH Ward)":
    st.title("Clustering Hierarchique (CAH - Methode Ward)")

    # -- Slider -----------------------------------------------------------
    n_clusters = st.slider("Nombre de clusters", min_value=3, max_value=7, value=5)

    agg_df, linkage_matrix, labels = cached_run_clustering(n_clusters)

    st.markdown("---")

    # -- Dendrogram -------------------------------------------------------
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Dendrogramme")
        fig_mpl, ax = plt.subplots(figsize=(10, 6))
        dendrogram(
            linkage_matrix,
            labels=labels,
            leaf_rotation=90,
            leaf_font_size=9,
            ax=ax,
            color_threshold=linkage_matrix[-(n_clusters - 1), 2],
        )
        ax.set_ylabel("Distance")
        ax.set_title("Dendrogramme - Ward")
        fig_mpl.tight_layout()
        st.pyplot(fig_mpl)

    # -- Scatter: Total_Sales vs Total_Profit by Cluster ------------------
    with col_right:
        st.subheader("Ventes vs Profit par Cluster")
        agg_df["Cluster"] = agg_df["Cluster"].astype(str)
        fig = px.scatter(
            agg_df,
            x="Total_Sales",
            y="Total_Profit",
            color="Cluster",
            text="Sub_Category",
            color_discrete_sequence=COLOR_SEQUENCE,
            size="Nb_Orders",
        )
        apply_layout(fig, xaxis_title="Ventes Totales ($)", yaxis_title="Profit Total ($)")
        fig.update_traces(textposition="top center", textfont_size=9)
        st.plotly_chart(fig, use_container_width=True)

    # -- Table: cluster characteristics -----------------------------------
    st.subheader("Caracteristiques des Clusters")
    cluster_stats = (
        agg_df.groupby("Cluster")[
            ["Total_Sales", "Total_Profit", "Total_Quantity", "Avg_Discount", "Avg_Margin", "Nb_Orders"]
        ]
        .mean()
        .reset_index()
    )
    cluster_stats.columns = [
        "Cluster",
        "Ventes Moy.",
        "Profit Moy.",
        "Quantite Moy.",
        "Remise Moy.",
        "Marge Moy. (%)",
        "Nb Commandes Moy.",
    ]
    # Format numeric columns nicely
    for col in cluster_stats.columns[1:]:
        cluster_stats[col] = cluster_stats[col].map(lambda v: f"{v:,.1f}")
    st.dataframe(cluster_stats, use_container_width=True, hide_index=True)
