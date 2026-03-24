import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dash import Input, Output, html, callback_context
import dash_table
import plotly.express as px
import plotly.figure_factory as ff

from app import app, df, CARD_STYLE
from shared.data_loader import compute_kpis, get_top_items, get_monthly_sales, run_clustering
from shared.constants import COLORS, CATEGORY_COLORS, COLOR_SEQUENCE, KPI_LABELS, CATEGORIES

# ===================================================================
# Tab routing
# ===================================================================
from app import tab1, tab2, tab3, tab4


@app.callback(Output("tab-content", "children"), Input("main-tabs", "value"))
def render_tab(tab):
    if tab == "tab-1":
        return tab1
    elif tab == "tab-2":
        return tab2
    elif tab == "tab-3":
        return tab3
    elif tab == "tab-4":
        return tab4
    return html.Div("Onglet inconnu")


# ===================================================================
# Helpers
# ===================================================================
def _filter_df(category="Toutes", subcategory="Toutes", region="Toutes"):
    """Return a filtered copy of the global dataframe."""
    dff = df.copy()
    if category != "Toutes":
        dff = dff[dff["Category"] == category]
    if subcategory != "Toutes":
        dff = dff[dff["Sub_Category"] == subcategory]
    if region != "Toutes":
        dff = dff[dff["Region"] == region]
    return dff


def _make_datatable(data, columns, table_id=""):
    """Build a styled DataTable."""
    return dash_table.DataTable(
        id=table_id,
        columns=[{"name": c, "id": c} for c in columns],
        data=data.to_dict("records"),
        page_size=10,
        style_header={
            "backgroundColor": COLORS["primary"],
            "color": "white",
            "fontWeight": "bold",
        },
        style_cell={"textAlign": "center", "padding": "8px"},
        style_data_conditional=[
            {"if": {"row_index": "odd"}, "backgroundColor": COLORS["light"]},
        ],
    )


# ===================================================================
# TAB 1 — Vue Globale
# ===================================================================
@app.callback(
    Output("kpi-sales", "children"),
    Output("kpi-profit", "children"),
    Output("kpi-orders", "children"),
    Output("kpi-margin", "children"),
    Output("tab1-bar-sales", "figure"),
    Output("tab1-bar-profit", "figure"),
    Output("tab1-line-monthly", "figure"),
    Input("tab1-category", "value"),
)
def update_tab1(category):
    dff = _filter_df(category=category)
    kpis = compute_kpis(dff)

    # KPI text
    sales_txt = f"{kpis['total_sales']:,.0f} $"
    profit_txt = f"{kpis['total_profit']:,.0f} $"
    orders_txt = f"{kpis['nb_orders']:,}"
    margin_txt = f"{kpis['avg_margin']:.1f} %"

    # Bar: Sales by Category
    top_cat = get_top_items(dff, "Category", "Sales", n=10)
    fig_cat = px.bar(
        top_cat, x="Category", y="Sales",
        color="Category",
        color_discrete_map=CATEGORY_COLORS,
        title="Ventes par Categorie",
        labels={"Sales": "Ventes ($)", "Category": "Categorie"},
    )
    fig_cat.update_layout(showlegend=False)

    # Bar: Profit by Sub_Category top 10
    top_sub = get_top_items(dff, "Sub_Category", "Profit", n=10)
    fig_sub = px.bar(
        top_sub, x="Profit", y="Sub_Category",
        orientation="h",
        color_discrete_sequence=[COLORS["accent"]],
        title="Profit par Sous-Categorie (Top 10)",
        labels={"Profit": "Profit ($)", "Sub_Category": "Sous-Categorie"},
    )
    fig_sub.update_layout(yaxis={"categoryorder": "total ascending"})

    # Line: Monthly sales
    monthly = get_monthly_sales(dff)
    fig_month = px.line(
        monthly, x="Month", y="Sales",
        markers=True,
        color_discrete_sequence=[COLORS["secondary"]],
        title="Evolution mensuelle des ventes",
        labels={"Month": "Mois", "Sales": "Ventes ($)"},
    )

    return sales_txt, profit_txt, orders_txt, margin_txt, fig_cat, fig_sub, fig_month


# ===================================================================
# TAB 2 — Analyse Produits
# ===================================================================
@app.callback(
    Output("tab2-subcategory", "options"),
    Output("tab2-subcategory", "value"),
    Input("tab2-category", "value"),
)
def chain_subcategory(category):
    dff = _filter_df(category=category)
    subs = sorted(dff["Sub_Category"].unique())
    options = [{"label": "Toutes", "value": "Toutes"}] + [{"label": s, "value": s} for s in subs]
    return options, "Toutes"


@app.callback(
    Output("tab2-kpis", "children"),
    Output("tab2-scatter", "figure"),
    Output("tab2-box", "figure"),
    Output("tab2-table", "children"),
    Input("tab2-category", "value"),
    Input("tab2-subcategory", "value"),
)
def update_tab2(category, subcategory):
    dff = _filter_df(category=category, subcategory=subcategory)
    kpis = compute_kpis(dff)

    # KPIs
    kpi_cards = [
        html.Div([
            html.H6(KPI_LABELS[k], style={"color": COLORS["primary"], "marginBottom": "4px"}),
            html.H4(
                f"{v:,.0f} $" if "sales" in k or "profit" in k else (f"{v:,.0f}" if "orders" in k else f"{v:.1f} %"),
                style={"color": COLORS["secondary"], "fontWeight": "bold"},
            ),
        ], style=CARD_STYLE)
        for k, v in kpis.items()
    ]

    # Scatter: Sales vs Profit
    fig_scatter = px.scatter(
        dff, x="Sales", y="Profit",
        color="Category",
        color_discrete_map=CATEGORY_COLORS,
        title="Ventes vs Profit",
        labels={"Sales": "Ventes ($)", "Profit": "Profit ($)", "Category": "Categorie"},
        opacity=0.6,
    )

    # Box: Sales by Category
    fig_box = px.box(
        dff, x="Category", y="Sales",
        color="Category",
        color_discrete_map=CATEGORY_COLORS,
        title="Distribution des ventes par Categorie",
        labels={"Sales": "Ventes ($)", "Category": "Categorie"},
    )
    fig_box.update_layout(showlegend=False)

    # Table top 10
    top10 = get_top_items(dff, "Sub_Category", "Sales", n=10)
    top10["Sales"] = top10["Sales"].round(2)
    table = _make_datatable(top10, ["Sub_Category", "Sales"], table_id="tab2-dt")

    return kpi_cards, fig_scatter, fig_box, table


# ===================================================================
# TAB 3 — Analyse Geographique
# ===================================================================
@app.callback(
    Output("tab3-kpis", "children"),
    Output("tab3-bar-state", "figure"),
    Output("tab3-scatter-region", "figure"),
    Input("tab3-region", "value"),
)
def update_tab3(region):
    dff = _filter_df(region=region)

    nb_cities = dff["City"].nunique()
    avg_sales = dff["Sales"].mean()

    kpi_cards = [
        html.Div([
            html.H6("Villes uniques", style={"color": COLORS["primary"], "marginBottom": "4px"}),
            html.H4(f"{nb_cities}", style={"color": COLORS["secondary"], "fontWeight": "bold"}),
        ], style=CARD_STYLE),
        html.Div([
            html.H6("Vente moyenne / commande", style={"color": COLORS["primary"], "marginBottom": "4px"}),
            html.H4(f"{avg_sales:,.0f} $", style={"color": COLORS["secondary"], "fontWeight": "bold"}),
        ], style=CARD_STYLE),
    ]

    # Bar: Sales by State top 10
    top_states = get_top_items(dff, "State", "Sales", n=10)
    fig_state = px.bar(
        top_states, x="Sales", y="State",
        orientation="h",
        color_discrete_sequence=[COLORS["accent"]],
        title="Ventes par Etat (Top 10)",
        labels={"Sales": "Ventes ($)", "State": "Etat"},
    )
    fig_state.update_layout(yaxis={"categoryorder": "total ascending"})

    # Scatter: Sales vs Profit by Region
    region_agg = (
        dff.groupby("Region")
        .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
        .reset_index()
    )
    fig_region = px.scatter(
        region_agg, x="Sales", y="Profit",
        color="Region",
        size="Sales",
        color_discrete_sequence=COLOR_SEQUENCE,
        title="Ventes vs Profit par Region",
        labels={"Sales": "Ventes ($)", "Profit": "Profit ($)"},
    )

    return kpi_cards, fig_state, fig_region


# ===================================================================
# TAB 4 — Clustering (CAH Ward)
# ===================================================================
@app.callback(
    Output("tab4-dendrogram", "figure"),
    Output("tab4-scatter-cluster", "figure"),
    Output("tab4-table", "children"),
    Input("tab4-n-clusters", "value"),
)
def update_tab4(n_clusters):
    agg_df, linkage_matrix, labels = run_clustering(df, n_clusters=n_clusters)

    # Dendrogram
    fig_dendro = ff.create_dendrogram(
        linkage_matrix,
        orientation="bottom",
        labels=labels,
        linkagefun=lambda x: x,  # already computed
    )
    fig_dendro.update_layout(
        title="Dendrogramme (methode Ward)",
        xaxis_title="Sous-Categorie",
        yaxis_title="Distance",
        height=450,
    )

    # Scatter: Total_Sales vs Total_Profit colored by Cluster
    agg_df["Cluster"] = agg_df["Cluster"].astype(str)
    fig_scatter = px.scatter(
        agg_df, x="Total_Sales", y="Total_Profit",
        color="Cluster",
        text="Sub_Category",
        color_discrete_sequence=COLOR_SEQUENCE,
        title="Clusters : Ventes vs Profit",
        labels={"Total_Sales": "Ventes totales ($)", "Total_Profit": "Profit total ($)", "Cluster": "Cluster"},
    )
    fig_scatter.update_traces(textposition="top center")

    # Table
    display_cols = ["Sub_Category", "Total_Sales", "Total_Profit", "Total_Quantity",
                    "Avg_Discount", "Avg_Margin", "Nb_Orders", "Cluster"]
    table_df = agg_df[display_cols].copy()
    for c in ["Total_Sales", "Total_Profit", "Avg_Discount", "Avg_Margin"]:
        table_df[c] = table_df[c].round(2)
    table = _make_datatable(table_df, display_cols, table_id="tab4-dt")

    return fig_dendro, fig_scatter, table
