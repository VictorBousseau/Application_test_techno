/**
 * charts.js – Client-side Plotly rendering & AJAX helpers
 */

// ── Render a Plotly chart from JSON (fig object or string) ─────────
function renderPlotlyChart(divId, figData) {
    if (typeof figData === 'string') {
        figData = JSON.parse(figData);
    }
    const layout = Object.assign({}, figData.layout || {}, {
        autosize: true,
        margin: { t: 40, r: 20, b: 40, l: 50 },
    });
    const config = { responsive: true, displayModeBar: false };
    Plotly.react(divId, figData.data, layout, config);
}


// ── Fetch filtered data from /api/filter ───────────────────────────
function fetchFilteredData(params) {
    const query = new URLSearchParams(params).toString();
    return fetch('/api/filter?' + query)
        .then(response => {
            if (!response.ok) throw new Error('Erreur réseau');
            return response.json();
        });
}


// ── Update KPI cards ───────────────────────────────────────────────
function updateKPIs(kpis, labels) {
    for (const [key, value] of Object.entries(kpis)) {
        const el = document.getElementById('kpi-' + key);
        if (!el) continue;
        if (key === 'avg_margin') {
            el.textContent = value.toFixed(1) + '%';
        } else if (key === 'nb_orders') {
            el.textContent = value.toLocaleString('fr-FR');
        } else {
            el.textContent = '$' + value.toLocaleString('fr-FR', {
                minimumFractionDigits: 0,
                maximumFractionDigits: 0
            });
        }
    }
}


// ── Update sub-category dropdown (chained filter) ──────────────────
function updateSubCategoryDropdown(subCategories) {
    const select = document.getElementById('filter-subcategory');
    if (!select) return;
    // Keep "Toutes" and rebuild
    select.innerHTML = '<option value="Toutes">Toutes</option>';
    subCategories.forEach(sc => {
        const opt = document.createElement('option');
        opt.value = sc;
        opt.textContent = sc;
        select.appendChild(opt);
    });
}


// ── Update cluster table ───────────────────────────────────────────
function updateClusterTable(tableData) {
    const tbody = document.querySelector('#cluster-table tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    tableData.forEach(row => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${row.Sub_Category}</td>
            <td>$${Number(row.Total_Sales).toLocaleString('fr-FR', {maximumFractionDigits: 0})}</td>
            <td>$${Number(row.Total_Profit).toLocaleString('fr-FR', {maximumFractionDigits: 0})}</td>
            <td>${Number(row.Total_Quantity).toLocaleString('fr-FR', {maximumFractionDigits: 0})}</td>
            <td>${Number(row.Avg_Discount).toFixed(2)}</td>
            <td>${Number(row.Avg_Margin).toFixed(1)}%</td>
            <td>${row.Nb_Orders}</td>
            <td><span class="badge bg-info">${row.Cluster}</span></td>
        `;
        tbody.appendChild(tr);
    });
}
