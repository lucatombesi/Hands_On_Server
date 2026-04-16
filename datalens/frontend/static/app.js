/* DataLens — Frontend SPA */

// === Chart.js global defaults (dark theme) ===
Chart.defaults.color = "#8b8fa3";
Chart.defaults.borderColor = "#2e3345";
Chart.defaults.font.family = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
Chart.defaults.font.size = 11;

const PALETTE = {
    primary:    "rgba(99, 102, 241, 0.85)",
    primaryBdr: "rgba(99, 102, 241, 1)",
    success:    "rgba(34, 197, 94, 0.8)",
    warning:    "rgba(245, 158, 11, 0.8)",
    danger:     "rgba(239, 68, 68, 0.8)",
    info:       "rgba(59, 130, 246, 0.8)",
    muted:      "rgba(139, 143, 163, 0.5)",
};

// Multi-color palette for donut/pie
const MULTI = [
    "rgba(99,102,241,0.85)", "rgba(34,197,94,0.8)", "rgba(245,158,11,0.8)",
    "rgba(239,68,68,0.8)", "rgba(59,130,246,0.8)", "rgba(168,85,247,0.8)",
    "rgba(20,184,166,0.8)", "rgba(251,191,36,0.8)", "rgba(248,113,113,0.8)",
    "rgba(129,140,248,0.8)",
];

// Registry to destroy Chart instances before re-creating
const _charts = {};
function destroyChart(id) { if (_charts[id]) { _charts[id].destroy(); delete _charts[id]; } }

// === State ===
const state = {
    datasets: [],
    activeDatasetId: null,
    activeDatasetMeta: null,
    currentTab: "upload",
    preview: { page: 1, size: 50, data: null },
    query: { results: null },
};

// === API Layer ===
const api = {
    async request(method, path, body) {
        const opts = { method, headers: {} };
        if (body instanceof FormData) {
            opts.body = body;
        } else if (body) {
            opts.headers["Content-Type"] = "application/json";
            opts.body = JSON.stringify(body);
        }
        const res = await fetch(path, opts);
        const json = await res.json();
        if (!json.success) throw new Error(json.error || "Errore sconosciuto");
        return json.data;
    },
    upload(file)              { const fd = new FormData(); fd.append("file", file); return this.request("POST", "/api/datasets/upload", fd); },
    listDatasets()            { return this.request("GET", "/api/datasets"); },
    getDataset(id)            { return this.request("GET", `/api/datasets/${id}`); },
    deleteDataset(id)         { return this.request("DELETE", `/api/datasets/${id}`); },
    getPreview(id, page, sz)  { return this.request("GET", `/api/datasets/${id}/preview?page=${page}&size=${sz}`); },
    getStats(id)              { return this.request("GET", `/api/datasets/${id}/stats`); },
    getMissing(id)            { return this.request("GET", `/api/datasets/${id}/missing`); },
    getValueCounts(id, col, n){ return this.request("GET", `/api/datasets/${id}/value-counts/${encodeURIComponent(col)}?top_n=${n || 20}`); },
    filter(id, body)          { return this.request("POST", `/api/datasets/${id}/filter`, body); },
    sort(id, body)            { return this.request("POST", `/api/datasets/${id}/sort`, body); },
};

// === UI Helpers ===
const $  = sel => document.querySelector(sel);
const $$ = sel => document.querySelectorAll(sel);

function showBanner(msg, type = "success") {
    const b = $("#banner");
    b.className = `banner ${type}`;
    b.innerHTML = `<span>${msg}</span><button class="dismiss" onclick="this.parentElement.classList.add('hidden')">&times;</button>`;
    b.classList.remove("hidden");
    if (type === "success") setTimeout(() => b.classList.add("hidden"), 4000);
}

function formatBytes(b) {
    if (b < 1024) return b + " B";
    if (b < 1048576) return (b / 1024).toFixed(1) + " KB";
    return (b / 1048576).toFixed(1) + " MB";
}

function fmt(n) {
    if (n === null || n === undefined) return "—";
    return typeof n === "number" ? n.toLocaleString("it-IT") : String(n);
}

function buildTable(columns, rows) {
    let html = "<thead><tr>" + columns.map(c => `<th>${c}</th>`).join("") + "</tr></thead><tbody>";
    if (!rows.length) {
        html += `<tr><td colspan="${columns.length}" style="text-align:center;color:var(--text-muted)">Nessun dato</td></tr>`;
    }
    for (const row of rows) {
        html += "<tr>" + columns.map(c => {
            const v = row[c];
            return `<td>${v === null || v === undefined ? '<span style="color:var(--text-muted)">null</span>' : String(v)}</td>`;
        }).join("") + "</tr>";
    }
    return html + "</tbody>";
}

function buildPagination(containerId, pagination, onPage) {
    const c = $(`#${containerId}`);
    const { page, total_pages, total_rows } = pagination;
    c.innerHTML = `
        <button class="btn btn-small" ${page <= 1 ? "disabled" : ""} data-page="${page - 1}">&laquo; Prec</button>
        <span>Pagina ${page} di ${total_pages} (${fmt(total_rows)} righe)</span>
        <button class="btn btn-small" ${page >= total_pages ? "disabled" : ""} data-page="${page + 1}">Succ &raquo;</button>
    `;
    c.querySelectorAll("button[data-page]").forEach(btn =>
        btn.addEventListener("click", () => {
            const p = +btn.dataset.page;
            if (p >= 1 && p <= total_pages) onPage(p);
        })
    );
}

// === Tab Navigation ===
function switchTab(tab) {
    state.currentTab = tab;
    $$(".tab").forEach(t => t.classList.toggle("active", t.dataset.tab === tab));
    $$(".tab-content").forEach(tc => tc.classList.toggle("active", tc.id === `tab-${tab}`));

    if (tab === "datasets") loadDatasets();
    if (tab === "preview" && state.activeDatasetId) loadPreview();
    if (tab === "analysis" && state.activeDatasetId) loadAnalysis();
    if (tab === "query" && state.activeDatasetId) initQueryUI();
}

$$(".tab").forEach(t => t.addEventListener("click", () => switchTab(t.dataset.tab)));

// === Upload ===
const dropZone = $("#drop-zone");
dropZone.addEventListener("dragover", e => { e.preventDefault(); dropZone.classList.add("dragover"); });
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
dropZone.addEventListener("drop", e => { e.preventDefault(); dropZone.classList.remove("dragover"); if (e.dataTransfer.files.length) handleUpload(e.dataTransfer.files[0]); });
$("#file-input").addEventListener("change", e => { if (e.target.files.length) handleUpload(e.target.files[0]); });

async function handleUpload(file) {
    if (!file.name.toLowerCase().endsWith(".csv")) { showBanner("Sono accettati solo file CSV (.csv)", "error"); return; }
    const prog = $("#upload-progress");
    prog.classList.remove("hidden");
    $("#progress-fill").style.width = "50%";
    $("#upload-status").textContent = "Caricamento in corso...";
    try {
        const data = await api.upload(file);
        $("#progress-fill").style.width = "100%";
        $("#upload-status").textContent = "Caricamento completato!";
        showBanner(`Dataset "${data.filename}" caricato (${fmt(data.row_count)} righe)`);
        state.activeDatasetId = data.id;
        state.activeDatasetMeta = data;
        analysisCache = {};
        setTimeout(() => { prog.classList.add("hidden"); $("#progress-fill").style.width = "0%"; switchTab("datasets"); }, 1500);
    } catch (err) {
        prog.classList.add("hidden"); $("#progress-fill").style.width = "0%";
        showBanner(err.message, "error");
    }
    $("#file-input").value = "";
}

// === Datasets ===
async function loadDatasets() {
    const c = $("#datasets-list");
    c.innerHTML = '<div class="loading">Caricamento dataset</div>';
    try { state.datasets = await api.listDatasets(); renderDatasets(); }
    catch (err) { c.innerHTML = `<p style="color:var(--danger)">${err.message}</p>`; }
}

function renderDatasets() {
    const c = $("#datasets-list");
    if (!state.datasets.length) {
        c.innerHTML = '<div class="placeholder"><p>Nessun dataset. Carica un CSV dalla tab "Caricamento".</p></div>';
        return;
    }
    c.innerHTML = state.datasets.map(d => `
        <div class="dataset-card ${d.id === state.activeDatasetId ? "selected" : ""}" data-id="${d.id}">
            <h3>${d.filename}</h3>
            <div class="dataset-meta">
                <span>${fmt(d.row_count)} righe</span>
                <span>${d.column_count} colonne</span>
                <span>${formatBytes(d.size_bytes)}</span>
            </div>
            <div class="dataset-actions">
                <button class="btn btn-small btn-primary select-btn" data-id="${d.id}">Seleziona</button>
                <button class="btn btn-small btn-danger delete-btn" data-id="${d.id}">Elimina</button>
            </div>
        </div>`).join("");

    c.querySelectorAll(".select-btn").forEach(btn => btn.addEventListener("click", e => { e.stopPropagation(); selectDataset(btn.dataset.id); }));
    c.querySelectorAll(".delete-btn").forEach(btn => btn.addEventListener("click", e => { e.stopPropagation(); deleteDataset(btn.dataset.id); }));
}

async function selectDataset(id) {
    try {
        state.activeDatasetMeta = await api.getDataset(id);
        state.activeDatasetId = id;
        analysisCache = {};
        showBanner(`Dataset "${state.activeDatasetMeta.filename}" selezionato`);
        renderDatasets();
        state.preview = { page: 1, size: 50, data: null };
        state.query.results = null;
    } catch (err) { showBanner(err.message, "error"); }
}

async function deleteDataset(id) {
    if (!confirm("Eliminare questo dataset?")) return;
    try {
        await api.deleteDataset(id);
        if (state.activeDatasetId === id) { state.activeDatasetId = null; state.activeDatasetMeta = null; analysisCache = {}; }
        showBanner("Dataset eliminato");
        loadDatasets();
    } catch (err) { showBanner(err.message, "error"); }
}

// === Preview ===
async function loadPreview(page) {
    if (!state.activeDatasetId) return;
    if (page) state.preview.page = page;
    $("#preview-placeholder").classList.add("hidden");
    const content = $("#preview-content");
    content.classList.remove("hidden");
    $("#preview-title").textContent = `Anteprima: ${state.activeDatasetMeta?.filename || ""}`;
    $("#preview-table").innerHTML = '<tbody><tr><td class="loading">Caricamento</td></tr></tbody>';
    try {
        const data = await api.getPreview(state.activeDatasetId, state.preview.page, state.preview.size);
        state.preview.data = data;
        $("#preview-table").innerHTML = buildTable(data.columns, data.rows);
        buildPagination("preview-pagination", data.pagination, p => loadPreview(p));
    } catch (err) { showBanner(err.message, "error"); }
}

// =====================================================================
// === ANALISI =========================================================
// =====================================================================

let analysisCache = {};

async function loadAnalysis() {
    if (!state.activeDatasetId) return;
    const id = state.activeDatasetId;

    $("#analysis-placeholder").classList.add("hidden");
    $("#analysis-content").classList.remove("hidden");
    $("#analysis-title").textContent = state.activeDatasetMeta?.filename || "";

    if (!analysisCache[id]) analysisCache[id] = {};

    // Fetch stats + missing in parallel if not cached
    const [stats, missing] = await Promise.all([
        analysisCache[id].stats  ? Promise.resolve(analysisCache[id].stats)  : api.getStats(id).then(d => { analysisCache[id].stats  = d; return d; }),
        analysisCache[id].missing? Promise.resolve(analysisCache[id].missing): api.getMissing(id).then(d => { analysisCache[id].missing = d; return d; }),
    ]);

    // Render all sub-tabs
    renderOverview(stats, missing);
    renderStats(stats);

    // Populate column select for value counts
    if (state.activeDatasetMeta) {
        const sel = $("#vc-column-select");
        sel.innerHTML = state.activeDatasetMeta.columns.map(c => `<option value="${c.name}">${c.name}</option>`).join("");
    }
}

// ---- Panoramica ----
function renderOverview(stats, missing) {
    const meta = state.activeDatasetMeta;

    // KPIs
    const totalCells   = meta.row_count * meta.column_count;
    const totalMissing = missing.reduce((s, m) => s + m.missing_count, 0);
    const completeness = totalCells > 0 ? (((totalCells - totalMissing) / totalCells) * 100).toFixed(1) : 100;
    const numericCols  = stats.filter(s => s.type === "numeric").length;
    const categCols    = stats.filter(s => s.type === "categorical").length;

    const kpiLevel = completeness >= 95 ? "success" : completeness >= 80 ? "warning" : "danger";
    $("#overview-kpis").innerHTML = `
        <div class="kpi-card"><span class="kpi-label">Righe</span><span class="kpi-value kpi-value--primary">${fmt(meta.row_count)}</span></div>
        <div class="kpi-card"><span class="kpi-label">Colonne</span><span class="kpi-value kpi-value--primary">${meta.column_count}</span></div>
        <div class="kpi-card"><span class="kpi-label">Completezza</span><span class="kpi-value kpi-value--${kpiLevel}">${completeness}%</span><span class="kpi-sub">${fmt(totalMissing)} celle null</span></div>
        <div class="kpi-card"><span class="kpi-label">Numeriche</span><span class="kpi-value kpi-value--primary">${numericCols}</span><span class="kpi-sub">colonne</span></div>
        <div class="kpi-card"><span class="kpi-label">Categoriche</span><span class="kpi-value kpi-value--primary">${categCols}</span><span class="kpi-sub">colonne</span></div>
    `;

    // Missing values horizontal bar chart
    destroyChart("missing");
    const missingCtx = $("#chart-missing").getContext("2d");
    const missingData = [...missing].sort((a, b) => b.missing_percent - a.missing_percent);
    _charts["missing"] = new Chart(missingCtx, {
        type: "bar",
        data: {
            labels: missingData.map(m => m.column),
            datasets: [{
                label: "% mancanti",
                data: missingData.map(m => m.missing_percent),
                backgroundColor: missingData.map(m =>
                    m.missing_percent === 0 ? PALETTE.success :
                    m.missing_percent < 10   ? PALETTE.warning : PALETTE.danger
                ),
                borderRadius: 4,
                borderSkipped: false,
            }],
        },
        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: ctx => ` ${ctx.parsed.x}% (${missingData[ctx.dataIndex].missing_count} righe)`,
                    },
                },
            },
            scales: {
                x: {
                    min: 0, max: 100,
                    ticks: { callback: v => v + "%" },
                    grid: { color: "rgba(46,51,69,0.6)" },
                },
                y: { grid: { display: false } },
            },
        },
    });

    // Resize missing chart container based on number of columns
    const missingH = Math.max(200, missingData.length * 30);
    $(".chart-container--horizontal").style.height = missingH + "px";

    // Column types donut
    destroyChart("dtypes");
    const dtypesCtx = $("#chart-dtypes").getContext("2d");
    _charts["dtypes"] = new Chart(dtypesCtx, {
        type: "doughnut",
        data: {
            labels: ["Numeriche", "Categoriche"],
            datasets: [{
                data: [numericCols, categCols],
                backgroundColor: [PALETTE.primary, PALETTE.info],
                borderColor: "#1a1d27",
                borderWidth: 3,
                hoverOffset: 6,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "65%",
            plugins: {
                legend: { position: "bottom" },
                tooltip: { callbacks: { label: ctx => ` ${ctx.label}: ${ctx.parsed}` } },
            },
        },
    });

    // Completeness per column horizontal bar
    destroyChart("completeness");
    const complCtx = $("#chart-completeness").getContext("2d");
    // Show only columns with at least 1 missing, sorted worst first, top 10
    const withMissing = [...missing].filter(m => m.missing_count > 0).sort((a, b) => b.missing_percent - a.missing_percent).slice(0, 10);
    if (withMissing.length === 0) {
        // All complete — show a single green bar at 100%
        _charts["completeness"] = new Chart(complCtx, {
            type: "doughnut",
            data: {
                labels: ["Completo"],
                datasets: [{ data: [100], backgroundColor: [PALETTE.success], borderColor: "#1a1d27", borderWidth: 3 }],
            },
            options: {
                responsive: true, maintainAspectRatio: false, cutout: "65%",
                plugins: { legend: { display: false }, tooltip: { enabled: false } },
            },
        });
    } else {
        _charts["completeness"] = new Chart(complCtx, {
            type: "bar",
            data: {
                labels: withMissing.map(m => m.column),
                datasets: [{
                    label: "% completezza",
                    data: withMissing.map(m => +(100 - m.missing_percent).toFixed(1)),
                    backgroundColor: withMissing.map(m => {
                        const p = 100 - m.missing_percent;
                        return p >= 95 ? PALETTE.success : p >= 80 ? PALETTE.warning : PALETTE.danger;
                    }),
                    borderRadius: 4,
                    borderSkipped: false,
                }],
            },
            options: {
                indexAxis: "y",
                responsive: true, maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: { callbacks: { label: ctx => ` ${ctx.parsed.x}% completa` } },
                },
                scales: {
                    x: { min: 0, max: 100, ticks: { callback: v => v + "%" }, grid: { color: "rgba(46,51,69,0.6)" } },
                    y: { grid: { display: false } },
                },
            },
        });
    }
}

// ---- Statistiche ----
function renderStats(stats) {
    const c = $("#stats-container");
    c.innerHTML = `<div class="stats-list">${stats.map(s => renderStatCard(s)).join("")}</div>`;
}

function renderStatCard(s) {
    const nullPct = s.total_count > 0 ? ((s.total_count - s.non_null_count) / s.total_count * 100).toFixed(1) : 0;

    if (s.type === "numeric") {
        const range = s.max - s.min;
        const q1pct  = range > 0 ? ((s.q25    - s.min) / range * 100).toFixed(1) : 0;
        const medpct = range > 0 ? ((s.median - s.min) / range * 100).toFixed(1) : 50;
        const q3pct  = range > 0 ? ((s.q75    - s.min) / range * 100).toFixed(1) : 100;
        const iqrW   = Math.max(0, q3pct - q1pct);

        return `
        <div class="stats-card">
            <div class="stats-card-meta">
                <span class="stats-card-name">${s.column}</span>
                <span class="badge">numerica</span>
                <span class="stats-card-nulls">${s.non_null_count} / ${s.total_count} non null (${nullPct}% mancanti)</span>
                <div class="boxplot-wrap">
                    <div class="boxplot-track">
                        <div class="boxplot-whisker" style="left:0%;width:${q1pct}%"></div>
                        <div class="boxplot-iqr" style="left:${q1pct}%;width:${iqrW}%"></div>
                        <div class="boxplot-median" style="left:${medpct}%"></div>
                        <div class="boxplot-whisker" style="left:${q3pct}%;width:${100 - q3pct}%"></div>
                    </div>
                    <div class="boxplot-labels">
                        <span>${fmt(s.min)}</span>
                        <span>Q1 ${fmt(s.q25)}</span>
                        <span>Md ${fmt(s.median)}</span>
                        <span>Q3 ${fmt(s.q75)}</span>
                        <span>${fmt(s.max)}</span>
                    </div>
                </div>
            </div>
            <div class="stats-grid">
                <div class="stat-item"><span class="stat-label">Media</span><span class="stat-value">${fmt(s.mean)}</span></div>
                <div class="stat-item"><span class="stat-label">Std Dev</span><span class="stat-value">${fmt(s.std)}</span></div>
                <div class="stat-item"><span class="stat-label">Min</span><span class="stat-value">${fmt(s.min)}</span></div>
                <div class="stat-item"><span class="stat-label">Max</span><span class="stat-value">${fmt(s.max)}</span></div>
                <div class="stat-item"><span class="stat-label">Mediana</span><span class="stat-value">${fmt(s.median)}</span></div>
                <div class="stat-item"><span class="stat-label">Q25</span><span class="stat-value">${fmt(s.q25)}</span></div>
                <div class="stat-item"><span class="stat-label">Q75</span><span class="stat-value">${fmt(s.q75)}</span></div>
                <div class="stat-item"><span class="stat-label">Asimmetria</span><span class="stat-value">${fmt(s.skewness)}</span></div>
                <div class="stat-item"><span class="stat-label">Curtosi</span><span class="stat-value">${fmt(s.kurtosis)}</span></div>
            </div>
        </div>`;
    } else {
        return `
        <div class="stats-card">
            <div class="stats-card-meta">
                <span class="stats-card-name">${s.column}</span>
                <span class="badge">categorica</span>
                <span class="stats-card-nulls">${s.non_null_count} / ${s.total_count} non null (${nullPct}% mancanti)</span>
            </div>
            <div class="stats-grid">
                <div class="stat-item"><span class="stat-label">Valori unici</span><span class="stat-value">${fmt(s.unique_count)}</span></div>
                <div class="stat-item"><span class="stat-label">Valore più freq.</span><span class="stat-value">${s.top_value ?? "—"}</span></div>
                <div class="stat-item"><span class="stat-label">Freq. massima</span><span class="stat-value">${fmt(s.top_frequency)}</span></div>
            </div>
        </div>`;
    }
}

// ---- Sub-tab switch ----
$$(".sub-tab").forEach(t => {
    t.addEventListener("click", () => {
        $$(".sub-tab").forEach(s => s.classList.toggle("active", s === t));
        $$(".subtab-content").forEach(sc => sc.classList.toggle("active", sc.id === `subtab-${t.dataset.subtab}`));
        // Resize charts in case tab was hidden during creation
        Object.values(_charts).forEach(c => c.resize());
    });
});

// ---- Value Counts ----
let _vcChart = null;
$("#vc-load-btn").addEventListener("click", loadValueCounts);

async function loadValueCounts() {
    const col  = $("#vc-column-select").value;
    const topN = +$("#vc-topn-select").value;
    if (!col || !state.activeDatasetId) return;

    const card = $("#vc-chart-card");
    card.style.display = "none";
    const tableDiv = $("#vc-table-container");
    tableDiv.innerHTML = '<div class="loading">Caricamento</div>';

    try {
        const data = await api.getValueCounts(state.activeDatasetId, col, topN);

        // Update card header
        $("#vc-chart-title").textContent = `Value counts: ${col}`;
        $("#vc-chart-hint").textContent = `${fmt(data.unique_count)} valori unici — ${fmt(data.total_non_null)} non null${data.truncated ? " (troncato)" : ""}`;

        // Resize chart container based on N items
        const chartH = Math.max(180, data.values.length * 28);
        $("#vc-chart-container").style.height = chartH + "px";

        // Destroy previous chart
        if (_vcChart) { _vcChart.destroy(); _vcChart = null; }

        card.style.display = "block";
        const ctx = $("#chart-valuecounts").getContext("2d");
        _vcChart = new Chart(ctx, {
            type: "bar",
            data: {
                labels: data.values.map(v => v.value),
                datasets: [{
                    label: "Conteggio",
                    data: data.values.map(v => v.count),
                    backgroundColor: MULTI.slice(0, data.values.length).map((_, i) =>
                        `hsla(${240 + i * (120 / data.values.length)}, 70%, 65%, 0.8)`
                    ),
                    borderRadius: 4,
                    borderSkipped: false,
                }],
            },
            options: {
                indexAxis: "y",
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: ctx2 => ` ${fmt(ctx2.parsed.x)} (${data.values[ctx2.dataIndex].percent}%)`,
                        },
                    },
                },
                scales: {
                    x: { grid: { color: "rgba(46,51,69,0.6)" } },
                    y: { grid: { display: false } },
                },
            },
        });

        // Small table below chart
        let tbl = '<div class="vc-table-below"><table><thead><tr><th>Valore</th><th>Conteggio</th><th>%</th></tr></thead><tbody>';
        for (const v of data.values) {
            tbl += `<tr><td>${v.value}</td><td>${fmt(v.count)}</td><td>${v.percent}%</td></tr>`;
        }
        tableDiv.innerHTML = tbl + "</tbody></table></div>";
    } catch (err) {
        card.style.display = "none";
        tableDiv.innerHTML = `<p style="color:var(--danger)">${err.message}</p>`;
    }
}

// =====================================================================
// === QUERY ===========================================================
// =====================================================================

function initQueryUI() {
    if (!state.activeDatasetId || !state.activeDatasetMeta) return;
    $("#query-placeholder").classList.add("hidden");
    $("#query-content").classList.remove("hidden");
    $("#query-title").textContent = `Query: ${state.activeDatasetMeta.filename}`;
}

function colOptions() {
    if (!state.activeDatasetMeta) return "";
    return state.activeDatasetMeta.columns.map(c => `<option value="${c.name}">${c.name}</option>`).join("");
}

const OP_LABELS = {
    eq: "=", ne: "!=", gt: ">", gte: ">=", lt: "<", lte: "<=",
    contains: "contiene", not_contains: "non contiene", is_null: "è null", not_null: "non è null",
};

function addFilterRow() {
    const row = document.createElement("div");
    row.className = "filter-row";
    row.innerHTML = `
        <select class="filter-col">${colOptions()}</select>
        <select class="filter-op">${Object.entries(OP_LABELS).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select>
        <input class="filter-val" type="text" placeholder="Valore">
        <button class="remove-btn">&times;</button>
    `;
    row.querySelector(".remove-btn").addEventListener("click", () => row.remove());
    row.querySelector(".filter-op").addEventListener("change", e => {
        row.querySelector(".filter-val").style.display = ["is_null", "not_null"].includes(e.target.value) ? "none" : "";
    });
    $("#filter-conditions").appendChild(row);
}

function addSortRow() {
    const row = document.createElement("div");
    row.className = "sort-row";
    row.innerHTML = `
        <select class="sort-col">${colOptions()}</select>
        <select class="sort-dir"><option value="true">Crescente</option><option value="false">Decrescente</option></select>
        <button class="remove-btn">&times;</button>
    `;
    row.querySelector(".remove-btn").addEventListener("click", () => row.remove());
    $("#sort-columns").appendChild(row);
}

$("#add-filter-btn").addEventListener("click", addFilterRow);
$("#add-sort-btn").addEventListener("click", addSortRow);

$("#run-filter-btn").addEventListener("click", async () => {
    const rows = $$("#filter-conditions .filter-row");
    if (!rows.length) { showBanner("Aggiungi almeno una condizione", "error"); return; }
    const conditions = Array.from(rows).map(row => {
        const op = row.querySelector(".filter-op").value;
        const cond = { column: row.querySelector(".filter-col").value, operator: op };
        if (!["is_null", "not_null"].includes(op)) {
            let val = row.querySelector(".filter-val").value;
            const n = Number(val);
            if (!isNaN(n) && val.trim() !== "") val = n;
            cond.value = val;
        }
        return cond;
    });
    await runQuery("filter", { conditions, logic: $("#filter-logic").value, page: 1, page_size: 50 });
});

$("#run-sort-btn").addEventListener("click", async () => {
    const rows = $$("#sort-columns .sort-row");
    if (!rows.length) { showBanner("Aggiungi almeno una colonna", "error"); return; }
    const columns = Array.from(rows).map(row => ({
        name: row.querySelector(".sort-col").value,
        ascending: row.querySelector(".sort-dir").value === "true",
    }));
    await runQuery("sort", { columns, page: 1, page_size: 50 });
});

async function runQuery(type, body, page) {
    if (!state.activeDatasetId) return;
    if (page) body.page = page;
    const resultsDiv = $("#query-results");
    resultsDiv.classList.remove("hidden");
    $("#query-table").innerHTML = '<tbody><tr><td class="loading">Esecuzione query</td></tr></tbody>';
    try {
        const data = type === "filter"
            ? await api.filter(state.activeDatasetId, body)
            : await api.sort(state.activeDatasetId, body);
        state.query._lastType = type;
        state.query._lastBody = body;
        $("#query-table").innerHTML = buildTable(data.columns, data.rows);
        buildPagination("query-pagination", data.pagination, p => runQuery(type, { ...body, page: p }));
    } catch (err) {
        showBanner(err.message, "error");
        resultsDiv.classList.add("hidden");
    }
}

// === Init ===
document.addEventListener("DOMContentLoaded", loadDatasets);
