# Comparaison Streamlit vs Dash vs Flask - Dashboard Superstore

Projet de comparaison de 3 frameworks Python pour la creation de dashboards interactifs,
a destination d'un data analyst cherchant une alternative a Power BI.

## Dataset
**Superstore** (~10 000 lignes) : donnees de ventes avec categories, sous-categories,
ventes, profit, quantites, regions, segments.

## Structure du projet

```
data/                 → Dataset Superstore (CSV)
shared/               → Module partage (chargement, KPIs, clustering)
app_streamlit/        → Application Streamlit
app_dash/             → Application Dash (Plotly)
app_flask/            → Application Flask + Bootstrap + Plotly.js
comparison_notes.md   → Comparatif detaille des 3 frameworks
```

## Fonctionnalites (identiques dans les 3 apps)

1. **Vue Globale** : KPIs, ventes par categorie, profit par sous-categorie, tendance mensuelle
2. **Analyse Produits** : scatter ventes/profit, box plot, top 10, filtres chaines
3. **Analyse Geographique** : ventes par etat/region, scatter profit
4. **Clustering (CAH Ward)** : dendrogramme, scatter par cluster, tableau caracteristiques

## Lancement

### Prerequisites
```bash
py -m pip install streamlit plotly pandas numpy scipy scikit-learn matplotlib dash dash-bootstrap-components flask
```

### Streamlit (port 8501)
```bash
cd app_streamlit
py -m streamlit run app.py
```

### Dash (port 8050)
```bash
cd app_dash
py app.py
```

### Flask (port 5000)
```bash
cd app_flask
py app.py
```
