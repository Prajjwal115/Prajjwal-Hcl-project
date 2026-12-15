/* ==========================================================================
   app.js — Interactive GitHub Pages Dashboard for Movie Ratings & Box Office
   Loads data/dashboard_data.json dynamically and updates KPIs, Charts & Tables
   ========================================================================== */

let RAW_DATA = null;
let FILTERED_MOVIES = [];
let CURRENT_PAGE = 1;
const PAGE_SIZE = 20;
let GENRE_METRIC = "revenue"; // "revenue" | "rating" | "roi"

const charts = {
  yearly: null,
  genre: null,
  top10: null,
  scatter: null,
};

const PALETTE = {
  navy: "#1f4e78",
  navyAlpha: "rgba(31, 78, 120, 0.82)",
  slateBar: "rgba(148, 163, 184, 0.45)",
  teal: "#0f766e",
  tealAlpha: "rgba(15, 118, 110, 0.85)",
  amber: "#d97706",
  rose: "#e11d48",
};

function fmtUsdMillions(m) {
  if (Math.abs(m) >= 1000) {
    return `$${(m / 1000).toFixed(2)}B`;
  }
  return `$${m.toFixed(1)}M`;
}

function fmtNum(n) {
  return new Intl.NumberFormat("en-US").format(n);
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function initDashboard() {
  try {
    const resp = await fetch("data/dashboard_data.json");
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    RAW_DATA = await resp.json();
    setupControls();
    renderGovernanceTables();
    applyFilters();
  } catch (err) {
    document.getElementById("filterSummary").innerHTML =
      `<span style="color:#be123c;font-weight:600;">Could not load data/dashboard_data.json (${escapeHtml(err.message)}). Run a local HTTP server (e.g. <code>python -m http.server</code>) or deploy via GitHub Pages.</span>`;
  }
}

function setupControls() {
  const { filters, project } = RAW_DATA;
  document.getElementById("datasetTimestamp").textContent =
    `Seed: 42 · Updated: ${project.generated_at_utc.slice(0, 10)}`;

  const genreSel = document.getElementById("genreFilter");
  filters.genres.forEach((g) => {
    const opt = document.createElement("option");
    opt.value = g;
    opt.textContent = g;
    genreSel.appendChild(opt);
  });

  const yearFromSel = document.getElementById("yearFrom");
  const yearToSel = document.getElementById("yearTo");
  for (let y = filters.min_year; y <= filters.max_year; y++) {
    const o1 = new Option(String(y), String(y));
    const o2 = new Option(String(y), String(y));
    yearFromSel.appendChild(o1);
    yearToSel.appendChild(o2);
  }
  yearFromSel.value = String(filters.min_year);
  yearToSel.value = String(filters.max_year);

  const langSel = document.getElementById("languageFilter");
  filters.languages.forEach((l) => {
    langSel.appendChild(new Option(l, l));
  });

  const mpaaSel = document.getElementById("mpaaFilter");
  filters.mpaa_ratings.forEach((m) => {
    mpaaSel.appendChild(new Option(m, m));
  });

  // Event listeners
  ["genreFilter", "yearFrom", "yearTo", "languageFilter", "mpaaFilter"].forEach((id) => {
    document.getElementById(id).addEventListener("change", () => {
      CURRENT_PAGE = 1;
      applyFilters();
    });
  });

  document.getElementById("searchInput").addEventListener("input", () => {
    CURRENT_PAGE = 1;
    applyFilters();
  });

  document.getElementById("sortSelect").addEventListener("change", () => {
    CURRENT_PAGE = 1;
    renderExplorerTable();
  });

  document.getElementById("resetBtn").addEventListener("click", () => {
    genreSel.value = "ALL";
    yearFromSel.value = String(filters.min_year);
    yearToSel.value = String(filters.max_year);
    langSel.value = "ALL";
    mpaaSel.value = "ALL";
    document.getElementById("searchInput").value = "";
    CURRENT_PAGE = 1;
    applyFilters();
  });

  // Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => {
        b.classList.remove("active");
        b.setAttribute("aria-selected", "false");
      });
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    });
  });

  // Genre Metric Toggle
  document.querySelectorAll(".pill-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".pill-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      GENRE_METRIC = btn.dataset.genreMetric;
      renderGenreChart();
    });
  });

  // Pagination
  document.getElementById("prevPageBtn").addEventListener("click", () => {
    if (CURRENT_PAGE > 1) {
      CURRENT_PAGE--;
      renderExplorerTable();
    }
  });
  document.getElementById("nextPageBtn").addEventListener("click", () => {
    const totalPages = Math.max(1, Math.ceil(FILTERED_MOVIES.length / PAGE_SIZE));
    if (CURRENT_PAGE < totalPages) {
      CURRENT_PAGE++;
      renderExplorerTable();
    }
  });
}

function applyFilters() {
  const genre = document.getElementById("genreFilter").value;
  let yFrom = Number(document.getElementById("yearFrom").value);
  let yTo = Number(document.getElementById("yearTo").value);
  if (yFrom > yTo) {
    const tmp = yFrom;
    yFrom = yTo;
    yTo = tmp;
  }
  const lang = document.getElementById("languageFilter").value;
  const mpaa = document.getElementById("mpaaFilter").value;
  const q = document.getElementById("searchInput").value.trim().toLowerCase();

  FILTERED_MOVIES = RAW_DATA.movies.filter((m) => {
    if (genre !== "ALL" && !m.genres.includes(genre)) return false;
    if (m.year < yFrom || m.year > yTo) return false;
    if (lang !== "ALL" && m.language !== lang) return false;
    if (mpaa !== "ALL" && m.mpaa !== mpaa) return false;
    if (q && !m.title.toLowerCase().includes(q) && !m.id.toLowerCase().includes(q)) return false;
    return true;
  });

  const summary = `Showing ${fmtNum(FILTERED_MOVIES.length)} of ${fmtNum(RAW_DATA.movies.length)} unique movies (${yFrom}–${yTo}${genre !== "ALL" ? ` · Genre: ${genre}` : ""}${lang !== "ALL" ? ` · ${lang}` : ""}${mpaa !== "ALL" ? ` · ${mpaa}` : ""})`;
  document.getElementById("filterSummary").textContent = summary;

  renderKPIs();
  renderYearlyChart();
  renderGenreChart();
  renderTop10ChartAndTable();
  renderScatterChart();
  renderExplorerTable();
}

function renderKPIs() {
  const n = FILTERED_MOVIES.length;
  if (n === 0) {
    ["kpiMovies", "kpiRevenue", "kpiProfit", "kpiRating", "kpiEdgeCases"].forEach((id) => {
      document.getElementById(id).textContent = "0";
    });
    return;
  }

  let sumBudget = 0;
  let sumRev = 0;
  let sumProfit = 0;
  let sumImdb = 0;
  let sumWeighted = 0;
  let profitable = 0;
  let zeroRev = 0;
  let imputedBudget = 0;

  for (const m of FILTERED_MOVIES) {
    sumBudget += m.budget_m;
    sumRev += m.revenue_m;
    sumProfit += m.profit_m;
    sumImdb += m.imdb;
    sumWeighted += m.weighted;
    if (m.profit_m > 0) profitable++;
    if (m.zero_rev === 1) zeroRev++;
    if (m.budget_imputed === 1) imputedBudget++;
  }

  const avgRev = sumRev / n;
  const overallRoi = sumBudget > 0 ? (sumProfit / sumBudget) * 100 : 0;
  const avgImdb = sumImdb / n;
  const avgWeighted = sumWeighted / n;
  const profPct = (profitable / n) * 100;

  document.getElementById("kpiMovies").textContent = fmtNum(n);
  document.getElementById("kpiProfitableShare").textContent = `${profitable} profitable (${profPct.toFixed(1)}%)`;

  document.getElementById("kpiRevenue").textContent = fmtUsdMillions(sumRev);
  document.getElementById("kpiAvgRevenue").textContent = `Avg ${fmtUsdMillions(avgRev)} / movie`;

  document.getElementById("kpiProfit").textContent = fmtUsdMillions(sumProfit);
  document.getElementById("kpiRoi").textContent = `Overall Studio ROI: ${overallRoi.toFixed(1)}%`;

  document.getElementById("kpiRating").textContent = `★ ${avgImdb.toFixed(2)}`;
  document.getElementById("kpiWeightedRating").textContent = `Weighted Score: ${avgWeighted.toFixed(2)} / 10`;

  document.getElementById("kpiEdgeCases").textContent = `${zeroRev + imputedBudget}`;
  document.getElementById("kpiEdgeDetail").textContent = `${imputedBudget} imputed budgets · ${zeroRev} zero-revenue`;
}

function renderYearlyChart() {
  const byYear = new Map();
  for (const m of FILTERED_MOVIES) {
    if (!byYear.has(m.year)) {
      byYear.set(m.year, { rev: 0, profit: 0, count: 0 });
    }
    const acc = byYear.get(m.year);
    acc.rev += m.revenue_m;
    acc.profit += m.profit_m;
    acc.count += 1;
  }
  const years = Array.from(byYear.keys()).sort((a, b) => a - b);
  const revData = years.map((y) => Number((byYear.get(y).rev / 1000).toFixed(3)));
  const profData = years.map((y) => Number((byYear.get(y).profit / 1000).toFixed(3)));

  if (charts.yearly) charts.yearly.destroy();
  charts.yearly = new Chart(document.getElementById("yearlyChart"), {
    data: {
      labels: years,
      datasets: [
        {
          type: "bar",
          label: "Box-Office Revenue ($B)",
          data: revData,
          backgroundColor: PALETTE.slateBar,
          borderColor: "rgba(100, 116, 139, 0.7)",
          borderWidth: 1,
          borderRadius: 5,
        },
        {
          type: "line",
          label: "Revenue Trend ($B)",
          data: revData,
          borderColor: PALETTE.navy,
          backgroundColor: PALETTE.navy,
          borderWidth: 2.5,
          tension: 0.25,
          pointRadius: 3,
        },
        {
          type: "line",
          label: "Net Profit ($B)",
          data: profData,
          borderColor: PALETTE.teal,
          backgroundColor: PALETTE.teal,
          borderWidth: 2.2,
          borderDash: [5, 4],
          tension: 0.25,
          pointRadius: 2.5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { position: "top", labels: { boxWidth: 12, font: { size: 11 } } },
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.dataset.label}: $${ctx.parsed.y.toFixed(2)}B`,
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: { callback: (v) => `$${v}B` },
          grid: { color: "#f1f5f9" },
        },
        x: { grid: { display: false } },
      },
    },
  });
}

function renderGenreChart() {
  // Explode filtered movies across their normalized genres (bridge logic)
  const genreMap = new Map();
  for (const m of FILTERED_MOVIES) {
    for (const g of m.genres) {
      if (!genreMap.has(g)) {
        genreMap.set(g, { rev: 0, ratingSum: 0, roiSum: 0, count: 0 });
      }
      const acc = genreMap.get(g);
      acc.rev += m.revenue_m;
      acc.ratingSum += m.imdb;
      acc.roiSum += m.roi;
      acc.count += 1;
    }
  }

  const rows = Array.from(genreMap.entries()).map(([genre, v]) => ({
    genre,
    revenueB: v.rev / 1000,
    avgRating: v.ratingSum / v.count,
    avgRoi: v.roiSum / v.count,
    count: v.count,
  }));

  rows.sort((a, b) => {
    if (GENRE_METRIC === "rating") return b.avgRating - a.avgRating;
    if (GENRE_METRIC === "roi") return b.avgRoi - a.avgRoi;
    return b.revenueB - a.revenueB;
  });

  const labels = rows.map((r) => `${r.genre} (${r.count})`);
  const values = rows.map((r) => {
    if (GENRE_METRIC === "rating") return Number(r.avgRating.toFixed(2));
    if (GENRE_METRIC === "roi") return Number(r.avgRoi.toFixed(1));
    return Number(r.revenueB.toFixed(2));
  });

  const labelTitle =
    GENRE_METRIC === "rating"
      ? "Average IMDb Rating (★)"
      : GENRE_METRIC === "roi"
      ? "Average Movie ROI (%)"
      : "Total Genre Box-Office ($B)";

  const barColor =
    GENRE_METRIC === "rating"
      ? "rgba(217, 119, 6, 0.85)"
      : GENRE_METRIC === "roi"
      ? PALETTE.tealAlpha
      : PALETTE.navyAlpha;

  if (charts.genre) charts.genre.destroy();
  charts.genre = new Chart(document.getElementById("genreChart"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: labelTitle,
          data: values,
          backgroundColor: barColor,
          borderRadius: 5,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const v = ctx.parsed.x;
              if (GENRE_METRIC === "rating") return `Avg IMDb: ★ ${v.toFixed(2)}`;
              if (GENRE_METRIC === "roi") return `Avg ROI: ${v.toFixed(1)}%`;
              return `Total Revenue: $${v.toFixed(2)}B`;
            },
          },
        },
      },
      scales: {
        x: {
          beginAtZero: GENRE_METRIC !== "rating",
          min: GENRE_METRIC === "rating" ? 5.0 : 0,
          grid: { color: "#f1f5f9" },
        },
        y: { grid: { display: false }, ticks: { font: { size: 11 } } },
      },
    },
  });
}

function renderTop10ChartAndTable() {
  const top10 = [...FILTERED_MOVIES].sort((a, b) => b.profit_m - a.profit_m).slice(0, 10);

  if (charts.top10) charts.top10.destroy();
  charts.top10 = new Chart(document.getElementById("top10Chart"), {
    type: "bar",
    data: {
      labels: top10.map((m) => `${m.title} (${m.year})`),
      datasets: [
        {
          label: "Net Profit ($M)",
          data: top10.map((m) => Number(m.profit_m.toFixed(2))),
          backgroundColor: top10.map((_, idx) => (idx < 3 ? PALETTE.tealAlpha : PALETTE.navyAlpha)),
          borderRadius: 5,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const m = top10[ctx.dataIndex];
              return `Net Profit: $${m.profit_m.toFixed(1)}M | ROI: ${m.roi.toFixed(0)}% | ★ ${m.imdb}`;
            },
          },
        },
      },
      scales: {
        x: {
          beginAtZero: true,
          ticks: { callback: (v) => `$${v}M` },
          grid: { color: "#f1f5f9" },
        },
        y: { grid: { display: false }, ticks: { font: { size: 11 } } },
      },
    },
  });

  const tbody = document.querySelector("#top10Table tbody");
  tbody.innerHTML = "";
  top10.forEach((m, idx) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${idx + 1}</strong></td>
      <td><code>${escapeHtml(m.id)}</code></td>
      <td><strong>${escapeHtml(m.title)}</strong></td>
      <td>${m.year}</td>
      <td>${m.genres.map((g) => `<span class="genre-pill">${escapeHtml(g)}</span>`).join("")}</td>
      <td>${escapeHtml(m.language)}</td>
      <td class="num">$${m.budget_m.toFixed(1)}M</td>
      <td class="num">$${m.revenue_m.toFixed(1)}M</td>
      <td class="num" style="color:${m.profit_m >= 0 ? "#0f766e" : "#be123c"};font-weight:700;">$${m.profit_m.toFixed(1)}M</td>
      <td class="num">${m.roi.toFixed(1)}%</td>
      <td class="num">★ ${m.imdb.toFixed(1)}</td>
    `;
    tbody.appendChild(tr);
  });
}

function renderScatterChart() {
  // Sample up to 400 points deterministically if > 400 so Canvas stays snappy
  const step = Math.max(1, Math.floor(FILTERED_MOVIES.length / 400));
  const profitablePts = [];
  const lossPts = [];
  const zeroRevPts = [];

  for (let i = 0; i < FILTERED_MOVIES.length; i += step) {
    const m = FILTERED_MOVIES[i];
    const pt = { x: m.weighted, y: m.profit_m, title: m.title, year: m.year, budget: m.budget_m };
    if (m.zero_rev === 1) zeroRevPts.push(pt);
    else if (m.profit_m < 0) lossPts.push(pt);
    else profitablePts.push(pt);
  }

  if (charts.scatter) charts.scatter.destroy();
  charts.scatter = new Chart(document.getElementById("scatterChart"), {
    type: "scatter",
    data: {
      datasets: [
        {
          label: "Profitable Releases",
          data: profitablePts,
          backgroundColor: "rgba(15, 118, 110, 0.52)",
          pointRadius: 4,
        },
        {
          label: "Unprofitable Releases",
          data: lossPts,
          backgroundColor: "rgba(217, 119, 6, 0.65)",
          pointRadius: 4.5,
        },
        {
          label: "Zero-Revenue / Unreported",
          data: zeroRevPts,
          backgroundColor: "rgba(225, 29, 72, 0.85)",
          pointRadius: 5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "top", labels: { boxWidth: 10, font: { size: 11 } } },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const p = ctx.raw;
              return `${p.title} (${p.year}): ★ ${p.x} | Profit $${p.y.toFixed(1)}M`;
            },
          },
        },
      },
      scales: {
        x: { title: { display: true, text: "Weighted Rating (0.6 IMDb + 0.4 TMDB)" }, grid: { color: "#f1f5f9" } },
        y: {
          title: { display: true, text: "Net Profit ($M)" },
          ticks: { callback: (v) => `$${v}M` },
          grid: { color: "#f1f5f9" },
        },
      },
    },
  });
}

function renderExplorerTable() {
  const sortMode = document.getElementById("sortSelect").value;
  const sorted = [...FILTERED_MOVIES].sort((a, b) => {
    if (sortMode === "revenue_desc") return b.revenue_m - a.revenue_m;
    if (sortMode === "imdb_desc") return b.imdb - a.imdb;
    if (sortMode === "roi_desc") return b.roi - a.roi;
    if (sortMode === "year_desc") return b.year - a.year;
    return b.profit_m - a.profit_m;
  });

  const totalPages = Math.max(1, Math.ceil(sorted.length / PAGE_SIZE));
  if (CURRENT_PAGE > totalPages) CURRENT_PAGE = totalPages;
  const start = (CURRENT_PAGE - 1) * PAGE_SIZE;
  const slice = sorted.slice(start, start + PAGE_SIZE);

  document.getElementById("explorerCount").textContent =
    `Showing ${sorted.length ? start + 1 : 0}–${start + slice.length} of ${fmtNum(sorted.length)} matching movies`;
  document.getElementById("pageIndicator").textContent = `Page ${CURRENT_PAGE} of ${totalPages}`;
  document.getElementById("prevPageBtn").disabled = CURRENT_PAGE <= 1;
  document.getElementById("nextPageBtn").disabled = CURRENT_PAGE >= totalPages;

  const tbody = document.querySelector("#explorerTable tbody");
  tbody.innerHTML = "";
  slice.forEach((m) => {
    const flags = [];
    if (m.budget_imputed) flags.push(`<span class="badge badge-amber">Budget Imputed</span>`);
    if (m.zero_rev) flags.push(`<span class="badge badge-rose">Zero Revenue</span>`);
    if (!flags.length) flags.push(`<span class="badge badge-success">Clean</span>`);

    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><code>${escapeHtml(m.id)}</code></td>
      <td><strong>${escapeHtml(m.title)}</strong></td>
      <td>${m.year}</td>
      <td>${m.genres.map((g) => `<span class="genre-pill">${escapeHtml(g)}</span>`).join("")}</td>
      <td>${escapeHtml(m.language)} · ${escapeHtml(m.mpaa)}</td>
      <td class="num">$${m.budget_m.toFixed(1)}M</td>
      <td class="num">$${m.revenue_m.toFixed(1)}M</td>
      <td class="num" style="color:${m.profit_m >= 0 ? "#0f766e" : "#be123c"};font-weight:700;">$${m.profit_m.toFixed(1)}M</td>
      <td class="num">${m.roi.toFixed(1)}%</td>
      <td class="num">★ ${m.imdb.toFixed(1)}</td>
      <td>${flags.join(" ")}</td>
    `;
    tbody.appendChild(tr);
  });
}

function renderGovernanceTables() {
  // 1. Genre Verification Table
  const vBody = document.querySelector("#verifTable tbody");
  vBody.innerHTML = "";
  RAW_DATA.genre_verification.forEach((r) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${escapeHtml(r.genre)}</strong></td>
      <td class="num">${r.python_movie_count} / ${r.sql_movie_count}</td>
      <td class="num">★ ${Number(r.python_avg_imdb_rating).toFixed(2)}</td>
      <td class="num">★ ${Number(r.sql_avg_imdb_rating).toFixed(2)}</td>
      <td class="num">$${(r.python_total_revenue_usd / 1e6).toFixed(2)}M</td>
      <td class="num">$${(r.sql_total_revenue_usd / 1e6).toFixed(2)}M</td>
      <td><span class="badge badge-success">${escapeHtml(r.reconciled_status)}</span></td>
    `;
    vBody.appendChild(tr);
  });

  // 2. Data Quality Log Table
  const dqBody = document.querySelector("#dqTable tbody");
  dqBody.innerHTML = "";
  RAW_DATA.data_quality_log.forEach((r) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${escapeHtml(r.issue)}</strong></td>
      <td>${escapeHtml(r.rule_applied)}</td>
      <td class="num"><strong>${fmtNum(r.rows_affected)}</strong></td>
    `;
    dqBody.appendChild(tr);
  });

  // 3. Automated Test Results Table
  const tBody = document.querySelector("#testTable tbody");
  if (tBody && Array.isArray(RAW_DATA.test_results)) {
    tBody.innerHTML = "";
    RAW_DATA.test_results.forEach((r) => {
      const tr = document.createElement("tr");
      const badgeCls = r.status === "PASS" ? "badge-success" : "badge-rose";
      tr.innerHTML = `
        <td><code>${escapeHtml(r.test_id)}</code></td>
        <td><strong>${escapeHtml(r.test_name)}</strong></td>
        <td><span class="badge ${badgeCls}">${escapeHtml(r.status)}</span></td>
        <td>${escapeHtml(r.details)}</td>
      `;
      tBody.appendChild(tr);
    });
  }

  // 4. Reconciliation Cards
  const recon = RAW_DATA.reconciliation;
  const items = [
    { label: "Raw Metadata Rows", val: fmtNum(recon.raw_metadata_rows) },
    { label: "Raw Rating Rows", val: fmtNum(recon.raw_ratings_rows) },
    { label: "Clean Fact Movies", val: fmtNum(recon.clean_fact_movies_rows) },
    { label: "Bridge Genre Links", val: fmtNum(recon.bridge_movie_genre_rows) },
    { label: "Normalized Genres", val: fmtNum(recon.dim_genre_rows) },
    { label: "Python = SQL Parity", val: RAW_DATA.kpis.python_sql_revenue_parity ? "100% PASS" : "CHECK" },
  ];
  const container = document.getElementById("reconCards");
  container.innerHTML = items
    .map((it) => `<div class="arch-tile"><div class="label">${it.label}</div><div class="val">${it.val}</div></div>`)
    .join("");
}

document.addEventListener("DOMContentLoaded", initDashboard);
