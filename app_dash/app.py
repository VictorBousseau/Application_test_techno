import sys
from pathlib import Path

# Allow imports from sibling 'shared' directory
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import dash
from dash import dcc, html, dash_table
import dash_bootstrap_components as dbc

from shared.data_loader import load_data, compute_kpis, get_top_items, get_monthly_sales, run_clustering
from shared.constants import COLORS, CATEGORY_COLORS, COLOR_SEQUENCE, KPI_LABELS, REGIONS, CATEGORIES

# ---------------------------------------------------------------------------
# Initialisation
# ---------------------------------------------------------------------------
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY],
    suppress_callback_exceptions=True,
)
app.title = "Superstore Dashboard"

df = load_data()

# ---------------------------------------------------------------------------
# Styles helpers
# ---------------------------------------------------------------------------
CARD_STYLE = {
    "backgroundColor": COLORS["light"],
    "borderRadius": "8px",
    "padding": "20px",
    "textAlign": "center",
    "boxShadow": "0 2px 4px rgba(0,0,0,0.1)",
    "margin": "8px",
    "flex": "1",
}

TAB_STYLE = {
    "padding": "8px 16px",
    "fontWeight": "bold",
}

TAB_SELECTED_STYLE = {
    **TAB_STYLE,
    "backgroundColor": COLORS["primary"],
    "color": "white",
    "borderRadius": "4px 4px 0 0",
}


def make_kpi_card(card_id, label, value):
    """Return a styled KPI card."""
    return html.Div(
        [
            html.H6(label, style={"color": COLORS["primary"], "marginBottom": "4px"}),
            html.H4(id=card_id, children=value, style={"color": COLORS["secondary"], "fontWeight": "bold"}),
        ],
        style=CARD_STYLE,
    )


# ---------------------------------------------------------------------------
# Tab 1 - Vue Globale
# ---------------------------------------------------------------------------
kpis = compute_kpis(df)

tab1 = dbc.Container([
    html.H3("Vue Globale", style={"color": COLORS["primary"], "marginTop": "16px"}),

    # KPI row
    html.Div(
        [
            make_kpi_card("kpi-sales", KPI_LABELS["total_sales"], f"{kpis['total_sales']:,.0f} $"),
            make_kpi_card("kpi-profit", KPI_LABELS["total_profit"], f"{kpis['total_profit']:,.0f} $"),
            make_kpi_card("kpi-orders", KPI_LABELS["nb_orders"], f"{kpis['nb_orders']:,}"),
            make_kpi_card("kpi-margin", KPI_LABELS["avg_margin"], f"{kpis['avg_margin']:.1f} %"),
        ],
        style={"display": "flex", "flexWrap": "wrap", "marginBottom": "16px"},
    ),

    # Filter
    dbc.Row([
        dbc.Col([
            html.Label("Categorie :", style={"fontWeight": "bold"}),
            dcc.Dropdown(
                id="tab1-category",
                options=[{"label": "Toutes", "value": "Toutes"}]
                    + [{"label": c, "value": c} for c in CATEGORIES],
                value="Toutes",
                clearable=False,
            ),
        ], width=4),
    ], className="mb-3"),

    # Charts
    dbc.Row([
        dbc.Col(dcc.Graph(id="tab1-bar-sales"), md=6),
        dbc.Col(dcc.Graph(id="tab1-bar-profit"), md=6),
    ]),
    dbc.Row([
        dbc.Col(dcc.Graph(id="tab1-line-monthly"), md=12),
    ]),
], fluid=True)

# ---------------------------------------------------------------------------
# Tab 2 - Analyse Produits
# ---------------------------------------------------------------------------
tab2 = dbc.Container([
    html.H3("Analyse Produits", style={"color": COLORS["primary"], "marginTop": "16px"}),

    dbc.Row([
        dbc.Col([
            html.Label("Categorie :", style={"fontWeight": "bold"}),
            dcc.Dropdown(
                id="tab2-category",
                options=[{"label": "Toutes", "value": "Toutes"}]
                    + [{"label": c, "value": c} for c in CATEGORIES],
                value="Toutes",
                clearable=False,
            ),
        ], width=4),
        dbc.Col([
            html.Label("Sous-categorie :", style={"fontWeight": "bold"}),
            dcc.Dropdown(id="tab2-subcategory", value="Toutes", clearable=False),
        ], width=4),
    ], className="mb-3"),

    # Dynamic KPIs
    html.Div(id="tab2-kpis", style={"display": "flex", "flexWrap": "wrap", "marginBottom": "16px"}),

    dbc.Row([
        dbc.Col(dcc.Graph(id="tab2-scatter"), md=6),
        dbc.Col(dcc.Graph(id="tab2-box"), md=6),
    ]),

    html.H5("Top 10 produits par Ventes", style={"marginTop": "16px", "color": COLORS["primary"]}),
    html.Div(id="tab2-table"),
], fluid=True)

# ---------------------------------------------------------------------------
# Tab 3 - Analyse Geographique
# ---------------------------------------------------------------------------
tab3 = dbc.Container([
    html.H3("Analyse Geographique", style={"color": COLORS["primary"], "marginTop": "16px"}),

    dbc.Row([
        dbc.Col([
            html.Label("Region :", style={"fontWeight": "bold"}),
            dcc.Dropdown(
                id="tab3-region",
                options=[{"label": "Toutes", "value": "Toutes"}]
                    + [{"label": r, "value": r} for r in REGIONS],
                value="Toutes",
                clearable=False,
            ),
        ], width=4),
    ], className="mb-3"),

    html.Div(id="tab3-kpis", style={"display": "flex", "flexWrap": "wrap", "marginBottom": "16px"}),

    dbc.Row([
        dbc.Col(dcc.Graph(id="tab3-bar-state"), md=6),
        dbc.Col(dcc.Graph(id="tab3-scatter-region"), md=6),
    ]),
], fluid=True)

# ---------------------------------------------------------------------------
# Tab 4 - Clustering (CAH Ward)
# ---------------------------------------------------------------------------
tab4 = dbc.Container([
    html.H3("Clustering (CAH Ward)", style={"color": COLORS["primary"], "marginTop": "16px"}),

    dbc.Row([
        dbc.Col([
            html.Label("Nombre de clusters :", style={"fontWeight": "bold"}),
            dcc.Slider(
                id="tab4-n-clusters",
                min=3, max=7, step=1, value=5,
                marks={i: str(i) for i in range(3, 8)},
            ),
        ], width=6),
    ], className="mb-4"),

    dbc.Row([
        dbc.Col(dcc.Graph(id="tab4-dendrogram"), md=6),
        dbc.Col(dcc.Graph(id="tab4-scatter-cluster"), md=6),
    ]),

    html.H5("Caracteristiques des clusters", style={"marginTop": "16px", "color": COLORS["primary"]}),
    html.Div(id="tab4-table"),
], fluid=True)

# ---------------------------------------------------------------------------
# Layout principal
# ---------------------------------------------------------------------------
app.layout = html.Div([
    html.H1(
        "Superstore Dashboard",
        style={
            "textAlign": "center",
            "padding": "20px",
            "backgroundColor": COLORS["primary"],
            "color": "white",
            "margin": "0",
        },
    ),
    dcc.Tabs(
        id="main-tabs",
        value="tab-1",
        children=[
            dcc.Tab(label="Vue Globale", value="tab-1", style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
            dcc.Tab(label="Analyse Produits", value="tab-2", style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
            dcc.Tab(label="Analyse Geographique", value="tab-3", style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
            dcc.Tab(label="Clustering (CAH)", value="tab-4", style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
        ],
        style={"marginBottom": "0"},
    ),
    html.Div(id="tab-content"),
], style={"fontFamily": "Segoe UI, sans-serif"})

# ---------------------------------------------------------------------------
# Import callbacks (MUST come after app and layout are defined)
# ---------------------------------------------------------------------------
import callbacks  # noqa: F401, E402

# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True, port=8050)
