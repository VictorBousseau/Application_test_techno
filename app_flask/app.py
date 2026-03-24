"""
Dashboard Flask – Superstore Analysis
Lancer avec : py app.py
"""

import sys
from pathlib import Path

# ── shared module import ────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared.data_loader import (
    load_data, compute_kpis, get_top_items, get_monthly_sales, run_clustering,
)
from shared.constants import (
    COLORS, CATEGORY_COLORS, COLOR_SEQUENCE, KPI_LABELS, REGIONS, CATEGORIES,
)

from flask import Flask, render_template, request, jsonify
import plotly.express as px
import plotly.graph_objects as go
import json
import numpy as np
from scipy.cluster.hierarchy import dendrogram

app = Flask(__name__)

# ── data ────────────────────────────────────────────────────────────
DF = load_data()


# ── helpers ─────────────────────────────────────────────────────────

def _filter_df(category=None, region=None, sub_category=None):
    """Apply optional filters and return a filtered copy."""
    df = DF.copy()
    if category and category != "Toutes":
        df = df[df["Category"] == category]
    if region and region != "Toutes":
        df = df[df["Region"] == region]
    if sub_category and sub_category != "Toutes":
        df = df[df["Sub_Category"] == sub_category]
    return df


def _overview_charts(df):
    """Return 3 Plotly figure JSONs for the overview page."""
    # 1 – Ventes par catégorie (pie)
    cat_sales = df.groupby("Category")["Sales"].sum().reset_index()
    fig_pie = px.pie(
        cat_sales, names="Category", values="Sales",
        title="Répartition des ventes par catégorie",
        color="Category", color_discrete_map=CATEGORY_COLORS,
    )
    fig_pie.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)")

    # 2 – Ventes mensuelles (line)
    monthly = get_monthly_sales(df)
    fig_line = px.line(
        monthly, x="Month", y="Sales",
        title="Évolution mensuelle des ventes",
        color_discrete_sequence=[COLORS["accent"]],
    )
    fig_line.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                           plot_bgcolor="rgba(0,0,0,0)")

    # 3 – Profit par segment (bar)
    seg = df.groupby("Segment")["Profit"].sum().reset_index()
    fig_bar = px.bar(
        seg, x="Segment", y="Profit",
        title="Profit par segment",
        color="Segment", color_discrete_sequence=COLOR_SEQUENCE,
    )
    fig_bar.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)")

    return fig_pie.to_json(), fig_line.to_json(), fig_bar.to_json()


def _product_charts(df):
    """Charts for the products page."""
    # Scatter Sales vs Profit
    fig_scatter = px.scatter(
        df, x="Sales", y="Profit", color="Category",
        title="Ventes vs Profit", color_discrete_map=CATEGORY_COLORS,
        hover_data=["Sub_Category"],
    )
    fig_scatter.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)")

    # Box plot Discount by Category
    fig_box = px.box(
        df, x="Category", y="Discount", color="Category",
        title="Distribution des remises par catégorie",
        color_discrete_map=CATEGORY_COLORS,
    )
    fig_box.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)")

    # Top 10 sub-categories
    top10 = get_top_items(df, "Sub_Category", "Sales", 10)
    fig_top = px.bar(
        top10, x="Sales", y="Sub_Category", orientation="h",
        title="Top 10 sous-catégories par ventes",
        color_discrete_sequence=[COLORS["accent"]],
    )
    fig_top.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", yaxis=dict(autorange="reversed"))

    return fig_scatter.to_json(), fig_box.to_json(), fig_top.to_json()


def _geo_charts(df):
    """Charts for the geographic page."""
    # Bar – Sales by region
    reg = df.groupby("Region")["Sales"].sum().reset_index()
    fig_bar = px.bar(
        reg, x="Region", y="Sales", color="Region",
        title="Ventes par région", color_discrete_sequence=COLOR_SEQUENCE,
    )
    fig_bar.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)")

    # Scatter – Sales vs Profit by State
    state = df.groupby("State").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")).reset_index()
    fig_scatter = px.scatter(
        state, x="Sales", y="Profit", text="State",
        title="Ventes vs Profit par état",
        color_discrete_sequence=[COLORS["secondary"]],
    )
    fig_scatter.update_traces(textposition="top center", textfont_size=8)
    fig_scatter.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)")

    return fig_bar.to_json(), fig_scatter.to_json()


def _clustering_charts(df, n_clusters=5):
    """Charts for the clustering page."""
    agg, linkage_matrix, labels = run_clustering(df, n_clusters)

    # Dendrogram via scipy → plotly
    dendro = dendrogram(linkage_matrix, labels=labels, no_plot=True)
    fig_dendro = go.Figure()
    for i, (x, y) in enumerate(zip(dendro["icoord"], dendro["dcoord"])):
        fig_dendro.add_trace(go.Scatter(
            x=x, y=y, mode="lines",
            line=dict(color=COLOR_SEQUENCE[i % len(COLOR_SEQUENCE)]),
            showlegend=False,
        ))
    fig_dendro.update_layout(
        title="Dendrogramme (méthode Ward)",
        xaxis=dict(tickvals=dendro["leaves"],
                    ticktext=[labels[i] for i in dendro["leaves"]],
                    tickangle=-45),
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )

    # Scatter – Total_Sales vs Total_Profit coloured by cluster
    agg["Cluster"] = agg["Cluster"].astype(str)
    fig_scatter = px.scatter(
        agg, x="Total_Sales", y="Total_Profit", color="Cluster",
        text="Sub_Category", title="Clusters : Ventes vs Profit",
        color_discrete_sequence=COLOR_SEQUENCE,
    )
    fig_scatter.update_traces(textposition="top center", textfont_size=9)
    fig_scatter.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)")

    # Table data
    table_data = agg.round(2).to_dict(orient="records")

    return fig_dendro.to_json(), fig_scatter.to_json(), table_data


# ── routes ──────────────────────────────────────────────────────────

@app.route("/")
def overview():
    df = _filter_df()
    kpis = compute_kpis(df)
    pie_json, line_json, bar_json = _overview_charts(df)
    return render_template(
        "overview.html", kpis=kpis, kpi_labels=KPI_LABELS,
        pie_json=pie_json, line_json=line_json, bar_json=bar_json,
        categories=CATEGORIES, colors=COLORS,
    )


@app.route("/products")
def products():
    df = _filter_df()
    kpis = compute_kpis(df)
    scatter_json, box_json, top_json = _product_charts(df)
    sub_categories = sorted(DF["Sub_Category"].unique().tolist())
    return render_template(
        "products.html", kpis=kpis, kpi_labels=KPI_LABELS,
        scatter_json=scatter_json, box_json=box_json, top_json=top_json,
        categories=CATEGORIES, sub_categories=sub_categories, colors=COLORS,
    )


@app.route("/geographic")
def geographic():
    df = _filter_df()
    kpis = compute_kpis(df)
    bar_json, scatter_json = _geo_charts(df)
    return render_template(
        "geographic.html", kpis=kpis, kpi_labels=KPI_LABELS,
        bar_json=bar_json, scatter_json=scatter_json,
        regions=REGIONS, colors=COLORS,
    )


@app.route("/clustering")
def clustering():
    df = _filter_df()
    dendro_json, scatter_json, table_data = _clustering_charts(df)
    return render_template(
        "clustering.html",
        dendro_json=dendro_json, scatter_json=scatter_json,
        table_data=table_data, colors=COLORS,
    )


@app.route("/api/filter")
def api_filter():
    """AJAX endpoint – returns filtered KPIs + chart data as JSON."""
    category = request.args.get("category", "Toutes")
    region = request.args.get("region", "Toutes")
    sub_category = request.args.get("sub_category", "Toutes")
    n_clusters = int(request.args.get("n_clusters", 5))
    page = request.args.get("page", "overview")

    df = _filter_df(category, region, sub_category)
    kpis = compute_kpis(df)

    result = {"kpis": kpis, "kpi_labels": KPI_LABELS}

    if page == "overview":
        pie_json, line_json, bar_json = _overview_charts(df)
        result["charts"] = {"pie": pie_json, "line": line_json, "bar": bar_json}
    elif page == "products":
        scatter_json, box_json, top_json = _product_charts(df)
        result["charts"] = {"scatter": scatter_json, "box": box_json, "top": top_json}
    elif page == "geographic":
        bar_json, scatter_json = _geo_charts(df)
        result["charts"] = {"bar": bar_json, "scatter": scatter_json}
    elif page == "clustering":
        dendro_json, scatter_json, table_data = _clustering_charts(df, n_clusters)
        result["charts"] = {"dendro": dendro_json, "scatter": scatter_json}
        result["table_data"] = table_data

    # Get sub-categories for the filtered category (for chained dropdown)
    if category and category != "Toutes":
        result["sub_categories"] = sorted(
            DF[DF["Category"] == category]["Sub_Category"].unique().tolist()
        )
    else:
        result["sub_categories"] = sorted(DF["Sub_Category"].unique().tolist())

    return jsonify(result)


# ── main ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, port=5000)
