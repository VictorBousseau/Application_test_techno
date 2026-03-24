import os
import pandas as pd
import numpy as np
from scipy.cluster.hierarchy import linkage, fcluster
from pathlib import Path


DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "superstore.csv"


def load_data():
    """Load and clean the Superstore dataset."""
    df = pd.read_csv(DATA_PATH, encoding="utf-8")
    df.columns = df.columns.str.strip()

    # Parse numeric columns
    for col in ["Sales", "Quantity", "Discount", "Profit"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Computed columns
    df["Margin"] = np.where(df["Sales"] != 0, (df["Profit"] / df["Sales"]) * 100, 0)

    return df


def compute_kpis(df):
    """Compute global KPIs from a DataFrame."""
    return {
        "total_sales": df["Sales"].sum(),
        "total_profit": df["Profit"].sum(),
        "nb_orders": len(df),
        "avg_margin": df["Margin"].mean(),
    }


def get_top_items(df, group_col, value_col="Sales", n=10):
    """Get top N items grouped by a column, sorted by value."""
    return (
        df.groupby(group_col)[value_col]
        .sum()
        .sort_values(ascending=False)
        .head(n)
        .reset_index()
    )


def get_monthly_sales(df):
    """Aggregate sales by month. Requires an 'Order Date' or uses index."""
    # The Superstore dataset doesn't always have Order Date in this version
    # We'll create a synthetic monthly breakdown by distributing across months
    # If the dataset has no date column, we group by Category and Sub_Category
    if "Order Date" in df.columns:
        df = df.copy()
        df["Order Date"] = pd.to_datetime(df["Order Date"])
        df["Month"] = df["Order Date"].dt.to_period("M").astype(str)
        return df.groupby("Month")["Sales"].sum().reset_index()
    else:
        # Distribute data across synthetic months for demonstration
        df = df.copy()
        n = len(df)
        months = pd.date_range("2023-01-01", periods=12, freq="MS")
        df["Month"] = [months[i % 12].strftime("%Y-%m") for i in range(n)]
        return df.groupby("Month")["Sales"].sum().reset_index()


def run_clustering(df, n_clusters=5):
    """
    Hierarchical clustering (Ward) on sub-category aggregated metrics.
    Returns: (aggregated_df with Cluster column, linkage_matrix, labels)
    """
    agg = (
        df.groupby("Sub_Category")
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Total_Quantity=("Quantity", "sum"),
            Avg_Discount=("Discount", "mean"),
            Avg_Margin=("Margin", "mean"),
            Nb_Orders=("Sales", "count"),
        )
        .reset_index()
    )

    features = agg[["Total_Sales", "Total_Profit", "Total_Quantity",
                     "Avg_Discount", "Avg_Margin", "Nb_Orders"]].values

    # Standardize features
    from sklearn.preprocessing import StandardScaler
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)

    # Ward hierarchical clustering
    linkage_matrix = linkage(features_scaled, method="ward")
    agg["Cluster"] = fcluster(linkage_matrix, t=n_clusters, criterion="maxclust")

    return agg, linkage_matrix, agg["Sub_Category"].tolist()
