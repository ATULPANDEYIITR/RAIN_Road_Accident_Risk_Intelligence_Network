(() => {
  "use strict";

  const API = {
    live: "/health/live",
    ready: "/health/ready",
    model: "/api/v1/model-info",
    assess: "/api/v1/risk-assessments",
    batch: "/api/v1/risk-assessments/batch",
    summary: "/api/v1/risk-assessments/summary"
  };
  const BAND_META = {
    low: { label: "Low", color: "#c4f16a" },
    moderate: { label: "Moderate", color: "#f2d27b" },
    high: { label: "High", color: "#ffad75" },
    critical: { label: "Critical", color: "#ff707a" }
  };
  const OPTIONAL_TYPES = {
    traffic_volume_vph: "integer",
    visibility_m: "integer",
    rainfall_mm_per_hour: "float",
    junction_density_per_km: "float",
    reported_crashes_last_12_months: "integer",
    vulnerable_road_users_present: "boolean"
  };
  const SESSION = { assessments: [], lastAssessment: null, portfolio: null, model: null };
  let portfolioExport = null;

  const $ = (id) => document.getElementById(id);
  const all = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  function showToast(title, message, type = "success") {
    const toast = document.createElement("div");
    toast.className = `toast ${type === "error" ? "error" : ""}`;
    const mark = document.createElement("span");
    mark.className = "toast-mark";
    mark.textContent = type === "error" ? "!" : "✓";
    const body = document.createElement("div");
    const strong = document.createElement("strong");
    const detail = document.createElement("p");
    strong.textContent = title;
    detail.textContent = message;
    body.append(strong, detail);
    toast.append(mark, body);
    $("toast-region").append(toast);
    window.setTimeout(() => toast.remove(), 4600);
  }

  function errorMessage(data, fallback) {
    if (data && Array.isArray(data.detail)) {
      return data.detail.map((item) => {
        const location = Array.isArray(item.loc) ? item.loc.slice(1).join(".") : "input";
        return `${location}: ${item.msg || "Invalid value"}`;
      }).join(" · ");
    }
    if (data && typeof data.detail === "string") return data.detail;
    return fallback;
  }

  async function apiFetch(path, options = {}) {
    const response = await fetch(path, {
      ...options,
      headers: { Accept: "application/json", ...(options.headers || {}) },
      cache: "no-store"
    });
    const requestId = response.headers.get("X-Request-ID");
    let body = null;
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      body = await response.json();
    } else if (!response.ok) {
      body = { detail: await response.text() };
    }
    if (!response.ok) {
      const detail = errorMessage(body, `Request failed (HTTP ${response.status})`);
      const error = new Error(detail);
      error.status = response.status;
      error.requestId = requestId;
      throw error;
    }
    return { data: body, requestId, status: response.status };
  }

  function setApiStatus(state, label) {
    const status = $("api-status");
    status.className = `api-status ${state}`;
    status.lastElementChild.textContent = label;
  }

  function updateClock() {
    const now = new Date();
    $("local-clock").textContent = new Intl.DateTimeFormat(undefined, {
      hour: "2-digit", minute: "2-digit", hour12: false
    }).format(now);
    $("today-label").textContent = new Intl.DateTimeFormat(undefined, {
      weekday: "short", day: "2-digit", month: "short", year: "numeric"
    }).format(now).toUpperCase();
  }

  function navigate(page) {
    const target = $(`page-${page}`);
    if (!target) return;
    all(".page").forEach((section) => {
      const active = section === target;
      section.classList.toggle("active", active);
      section.hidden = !active;
    });
    all(".nav-item").forEach((item) => {
      const active = item.dataset.page === page;
      item.classList.toggle("active", active);
      if (active) item.setAttribute("aria-current", "page");
      else item.removeAttribute("aria-current");
    });
    $("breadcrumb-current").textContent = target.dataset.title || page;
    $("sidebar").classList.remove("open");
    $("mobile-menu").setAttribute("aria-expanded", "false");
    window.scrollTo({ top: 0, behavior: "smooth" });
    if (page === "operations") refreshOperations();
    if (page === "overview") renderOverview();
  }

  function buildPayload(form) {
    const payload = {
      speed_limit_kmh: Number($("speed_limit_kmh").value),
      observed_speed_kmh: Number($("observed_speed_kmh").value)
    };
    const segmentId = $("segment_id").value.trim();
    if (segmentId) payload.segment_id = segmentId;
    Object.entries(OPTIONAL_TYPES).forEach(([name, type]) => {
      const raw = $(name).value.trim();
      if (raw === "") return;
      if (type === "integer") payload[name] = Number.parseInt(raw, 10);
      else if (type === "float") payload[name] = Number(raw);
      else payload[name] = raw === "true";
    });
    ["road_surface", "lighting", "road_type", "time_of_day"].forEach((name) => {
      const value = $(name).value;
      if (value) payload[name] = value;
    });
    return payload;
  }

  function validatePayload(payload) {
    if (!Number.isInteger(payload.speed_limit_kmh) || payload.speed_limit_kmh < 1 || payload.speed_limit_kmh > 160) {
      return "Posted speed limit must be a whole number from 1 to 160 km/h.";
    }
    if (!Number.isFinite(payload.observed_speed_kmh) || payload.observed_speed_kmh < 0 || payload.observed_speed_kmh > 250) {
      return "Observed speed must be between 0 and 250 km/h.";
    }
    for (const [key, type] of Object.entries(OPTIONAL_TYPES)) {
      if (!(key in payload)) continue;
      const value = payload[key];
      if (type === "integer" && !Number.isInteger(value)) return `${key} must be a whole number.`;
      if (typeof value === "number" && !Number.isFinite(value)) return `${key} must be a finite number.`;
    }
    return null;
  }

  function riskClass(band) {
    return `band-${String(band || "low").toLowerCase()}`;
  }

  function renderFactors(factors) {
    const root = $("factor-list");
    root.replaceChildren();
    const rows = (factors || []).slice().sort((a, b) => b.points - a.points);
    const maxPoints = Math.max(1, ...rows.map((factor) => factor.points));
    if (!rows.length) {
      root.textContent = "No positive factor contributions were returned.";
      return;
    }
    rows.forEach((factor) => {
      const row = document.createElement("div");
      row.className = "factor-row";
      const name = document.createElement("span");
      name.className = "factor-name";
      name.textContent = factor.factor.replaceAll("_", " ");
      const points = document.createElement("b");
      points.className = "factor-points";
      points.textContent = `+${factor.points}`;
      const track = document.createElement("div");
      track.className = "factor-track";
      const fill = document.createElement("i");
      fill.style.width = `${Math.max(2, factor.points / maxPoints * 100)}%`;
      track.append(fill);
      row.append(name, points, track);
      root.append(row);
    });
  }

  function renderAssessment(result) {
    SESSION.lastAssessment = result;
    $("result-empty").hidden = true;
    $("result-populated").hidden = false;
    $("result-status").textContent = "ASSESSMENT COMPLETE";
    const score = Number(result.risk_score);
    const band = BAND_META[result.risk_band] || BAND_META.low;
    $("result-score").textContent = String(score);
    $("score-gauge").style.setProperty("--score-angle", `${Math.max(0, Math.min(100, score)) * 1}%`);
    $("score-gauge").style.setProperty("--gauge-color", band.color);
    $("result-band").textContent = band.label.toUpperCase() + " RISK";
    $("result-band").className = `result-band ${riskClass(result.risk_band)}`;
    $("result-segment").textContent = result.segment_id || "Unlabelled road segment";
    renderFactors(result.score_components);
    const recommendations = $("recommendation-list");
    recommendations.replaceChildren();
    (result.recommendations || []).forEach((recommendation) => {
      const li = document.createElement("li");
      li.textContent = recommendation;
      recommendations.append(li);
    });
    $("recommendation-count").textContent = `${(result.recommendations || []).length} PROMPTS`;
    const assumptionBox = $("assumption-box");
    assumptionBox.replaceChildren();
    if (result.assumptions && result.assumptions.length) {
      const title = document.createElement("strong");
      title.textContent = `${result.assumptions.length} ENGINE DEFAULT(S) APPLIED`;
      const detail = document.createElement("span");
      detail.textContent = result.assumptions.join(" · ");
      assumptionBox.append(title, detail);
      assumptionBox.hidden = false;
    } else {
      assumptionBox.hidden = true;
    }
    $("assessment-model-version").textContent = result.model_version || "—";
    SESSION.assessments.unshift(result);
    SESSION.assessments = SESSION.assessments.slice(0, 100);
    renderOverview();
    showToast("Assessment complete", `Risk index ${score} · ${band.label} band`);
  }

  async function submitAssessment(event) {
    event.preventDefault();
    const form = $("assessment-form");
    if (!form.reportValidity()) return;
    const payload = buildPayload(form);
    const validation = validatePayload(payload);
    if (validation) {
      showToast("Check the input", validation, "error");
      return;
    }
    const button = $("assess-submit");
    button.disabled = true;
    button.textContent = "Calculating…";
    try {
      const response = await apiFetch(API.assess, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      renderAssessment(response.data);
      if (response.requestId) $("result-status").title = `Request ID: ${response.requestId}`;
    } catch (error) {
      showToast("Assessment unavailable", error.message, "error");
    } finally {
      button.disabled = false;
      button.innerHTML = 'Calculate risk index <span>↗</span>';
    }
  }

  function renderOverview() {
    const assessments = SESSION.assessments;
    $("metric-assessed").textContent = String(assessments.length);
    if (!assessments.length) {
      $("metric-average").innerHTML = '—<small>/ 100</small>';
      $("metric-elevated").textContent = "0";
      $("metric-completeness").innerHTML = '—<small>%</small>';
    } else {
      const average = assessments.reduce((sum, item) => sum + item.risk_score, 0) / assessments.length;
      const elevated = assessments.filter((item) => item.risk_band === "high" || item.risk_band === "critical").length;
      const defaultCounts = assessments.reduce((sum, item) => sum + (item.assumptions || []).length, 0);
      const possible = assessments.length * 10;
      $("metric-average").innerHTML = `${average.toFixed(1)}<small>/ 100</small>`;
      $("metric-elevated").textContent = String(elevated);
      $("metric-completeness").innerHTML = `${Math.round((possible - defaultCounts) / possible * 100)}<small>%</small>`;
    }
    const counts = { low: 0, moderate: 0, high: 0, critical: 0 };
    assessments.forEach((item) => { if (counts[item.risk_band] !== undefined) counts[item.risk_band] += 1; });
    const total = assessments.length;
    let cursor = 0;
    const segments = Object.keys(counts).map((key) => {
      const start = cursor;
      cursor += total ? counts[key] / total * 100 : 0;
      return `${BAND_META[key].color} ${start}% ${cursor}%`;
    });
    $("overview-donut").style.background = total
      ? `conic-gradient(${segments.join(",")})`
      : "conic-gradient(#29404a 0 100%)";
    $("donut-total").textContent = String(total);
    const legend = $("overview-legend");
    legend.replaceChildren();
    if (!total) {
      const empty = document.createElement("div");
      empty.className = "legend-empty";
      empty.textContent = "Assess a segment to build your risk landscape.";
      legend.append(empty);
    } else {
      Object.entries(counts).forEach(([key, value]) => {
        const row = document.createElement("div");
        row.className = "legend-row";
        const dot = document.createElement("i");
        dot.className = "legend-dot";
        dot.style.background = BAND_META[key].color;
        const label = document.createElement("span");
        label.textContent = BAND_META[key].label;
        const count = document.createElement("b");
        count.textContent = String(value);
        row.append(dot, label, count);
        legend.append(row);
      });
    }
    const recent = $("recent-list");
    recent.replaceChildren();
    if (!total) {
      const empty = document.createElement("div");
      empty.className = "empty-state compact";
      empty.innerHTML = '<span class="empty-icon">⌁</span><strong>No signals yet</strong><p>Your assessments will appear here.</p>';
      recent.append(empty);
    } else {
      assessments.slice(0, 4).forEach((item) => {
        const row = document.createElement("div");
        row.className = "activity-row";
        const main = document.createElement("div");
        main.className = "activity-main";
        const icon = document.createElement("span");
        icon.className = "activity-icon";
        icon.textContent = "↗";
        const details = document.createElement("div");
        const name = document.createElement("strong");
        name.textContent = item.segment_id || "Unlabelled segment";
        const meta = document.createElement("small");
        meta.textContent = item.model_version || "RAIN heuristic";
        details.append(name, meta);
        main.append(icon, details);
        const score = document.createElement("div");
        score.className = "activity-score";
        const value = document.createElement("strong");
        value.className = riskClass(item.risk_band);
        value.textContent = String(item.risk_score);
        const band = document.createElement("small");
        band.textContent = (BAND_META[item.risk_band] || BAND_META.low).label.toUpperCase();
        score.append(value, band);
        row.append(main, score);
        recent.append(row);
      });
    }
  }

  function downloadFile(filename, content, mime = "application/json") {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  function exportLastAssessment() {
    if (!SESSION.lastAssessment) {
      showToast("Nothing to export", "Run an assessment first.", "error");
      return;
    }
    downloadFile("rain-assessment.json", JSON.stringify(SESSION.lastAssessment, null, 2));
  }

  function parseCsv(text) {
    const rows = [];
    let row = [];
    let cell = "";
    let quoted = false;
    for (let i = 0; i < text.length; i += 1) {
      const char = text[i];
      if (quoted) {
        if (char === '"' && text[i + 1] === '"') { cell += '"'; i += 1; }
        else if (char === '"') quoted = false;
        else cell += char;
      } else if (char === '"') {
        if (cell.length) throw new Error("A quoted CSV field must start at the beginning of a cell.");
        quoted = true;
      } else if (char === ",") {
        row.push(cell); cell = "";
      } else if (char === "\n") {
        row.push(cell); rows.push(row); row = []; cell = "";
      } else if (char !== "\r") {
        cell += char;
      }
    }
    if (quoted) throw new Error("CSV contains an unclosed quoted field.");
    if (cell.length || row.length) { row.push(cell); rows.push(row); }
    const meaningful = rows.filter((item) => item.some((value) => value.trim() !== ""));
    if (meaningful.length < 2) throw new Error("CSV needs a header row and at least one segment row.");
    const headers = meaningful[0].map((value) => value.trim());
    if (headers.some((value) => !value)) throw new Error("CSV headers cannot be blank.");
    if (new Set(headers).size !== headers.length) throw new Error("CSV headers must be unique.");
    const allowed = new Set([
      "segment_id", "speed_limit_kmh", "observed_speed_kmh", ...Object.keys(OPTIONAL_TYPES),
      "road_surface", "lighting", "road_type", "time_of_day"
    ]);
    const unknown = headers.filter((header) => !allowed.has(header));
    if (unknown.length) throw new Error(`Unknown CSV column(s): ${unknown.join(", ")}`);
    const missing = ["speed_limit_kmh", "observed_speed_kmh"].filter((name) => !headers.includes(name));
    if (missing.length) throw new Error(`Missing required column(s): ${missing.join(", ")}`);
    const records = meaningful.slice(1).map((values, index) => {
      if (values.length !== headers.length) throw new Error(`CSV row ${index + 2} has ${values.length} cells; expected ${headers.length}.`);
      const record = {};
      headers.forEach((header, column) => {
        const raw = values[column].trim();
        if (!raw) return;
        if (header in OPTIONAL_TYPES) {
          if (OPTIONAL_TYPES[header] === "boolean") {
            if (!["true", "false"].includes(raw.toLowerCase())) throw new Error(`Row ${index + 2}: ${header} must be true or false.`);
            record[header] = raw.toLowerCase() === "true";
          } else {
            const numeric = Number(raw);
            if (!Number.isFinite(numeric)) throw new Error(`Row ${index + 2}: ${header} must be numeric.`);
            if (OPTIONAL_TYPES[header] === "integer" && !Number.isInteger(numeric)) {
              throw new Error(`Row ${index + 2}: ${header} must be a whole number.`);
            }
            record[header] = numeric;
          }
        } else if (header === "speed_limit_kmh") {
          const numeric = Number(raw);
          if (!Number.isInteger(numeric)) throw new Error(`Row ${index + 2}: speed_limit_kmh must be an integer.`);
          record[header] = numeric;
        } else if (header === "observed_speed_kmh") {
          const numeric = Number(raw);
          if (!Number.isFinite(numeric)) throw new Error(`Row ${index + 2}: observed_speed_kmh must be numeric.`);
          record[header] = numeric;
        } else {
          record[header] = raw;
        }
      });
      return record;
    });
    if (!records.length) throw new Error("CSV contains no segment rows.");
    if (records.length > 100) throw new Error("A portfolio upload is limited to 100 segments.");
    return records;
  }

  async function runPortfolio() {
    const source = $("csv-input").value.trim();
    if (!source) {
      showToast("Add portfolio data", "Choose a CSV file or paste CSV content first.", "error");
      return;
    }
    if (source.length > 1024 * 1024) {
      showToast("CSV is too large", "Portfolio input is limited to 1 MB.", "error");
      return;
    }
    let assessments;
    try {
      assessments = parseCsv(source);
    } catch (error) {
      showToast("CSV validation failed", error.message, "error");
      return;
    }
    const button = $("run-portfolio");
    button.disabled = true;
    button.textContent = "Analysing…";
    try {
      const body = JSON.stringify({ assessments });
      const [batchResponse, summaryResponse] = await Promise.all([
        apiFetch(API.batch, { method: "POST", headers: { "Content-Type": "application/json" }, body }),
        apiFetch(API.summary, { method: "POST", headers: { "Content-Type": "application/json" }, body })
      ]);
      SESSION.portfolio = { results: batchResponse.data.results, summary: summaryResponse.data };
      portfolioExport = SESSION.portfolio;
      renderPortfolio(SESSION.portfolio);
      $("portfolio-results").hidden = false;
      showToast("Portfolio analysed", `${batchResponse.data.count} road segments assessed.`);
    } catch (error) {
      showToast("Portfolio analysis failed", error.message, "error");
    } finally {
      button.disabled = false;
      button.innerHTML = 'Analyse portfolio <span>↗</span>';
    }
  }

  function renderPortfolio(data) {
    const summary = data.summary;
    const metrics = [
      ["SEGMENTS ASSESSED", summary.assessment_count],
      ["AVERAGE INDEX", Number(summary.mean_score).toFixed(1)],
      ["HIGH / CRITICAL", `${summary.high_or_critical_count} · ${Number(summary.high_or_critical_percentage).toFixed(1)}%`],
      ["OBSERVATION COVERAGE", `${Number(summary.observation_completeness_percentage).toFixed(1)}%`]
    ];
    const kpis = $("portfolio-kpis");
    kpis.replaceChildren();
    metrics.forEach(([label, value]) => {
      const card = document.createElement("div");
      card.className = "portfolio-kpi";
      const small = document.createElement("small");
      small.textContent = label;
      const strong = document.createElement("strong");
      strong.textContent = String(value);
      card.append(small, strong);
      kpis.append(card);
    });
    const counts = summary.risk_band_counts;
    const maxCount = Math.max(1, ...Object.values(counts));
    const bars = $("portfolio-band-bars");
    bars.replaceChildren();
    Object.entries(BAND_META).forEach(([key, info]) => {
      const row = document.createElement("div");
      row.className = "band-bar-row";
      const label = document.createElement("span");
      label.textContent = info.label;
      const track = document.createElement("div");
      track.className = "band-bar-track";
      const fill = document.createElement("i");
      fill.style.width = `${counts[key] / maxCount * 100}%`;
      fill.style.background = info.color;
      track.append(fill);
      const value = document.createElement("b");
      value.textContent = String(counts[key]);
      row.append(label, track, value);
      bars.append(row);
    });
    const factors = $("portfolio-factor-bars");
    factors.replaceChildren();
    const factorList = summary.factor_contributions || [];
    if (!factorList.length) {
      factors.textContent = "No positive factor contributions were present.";
    } else {
      const maxPoints = Math.max(1, ...factorList.map((item) => item.total_points));
      factorList.slice(0, 7).forEach((item) => {
        const row = document.createElement("div");
        row.className = "factor-bar-row";
        const label = document.createElement("span");
        label.textContent = item.factor.replaceAll("_", " ");
        label.title = label.textContent;
        const track = document.createElement("div");
        track.className = "contribution-track";
        const fill = document.createElement("i");
        fill.style.width = `${item.total_points / maxPoints * 100}%`;
        fill.style.background = "linear-gradient(90deg,#56e3dd,#c4f16a)";
        track.append(fill);
        const value = document.createElement("b");
        value.textContent = String(item.total_points);
        row.append(label, track, value);
        factors.append(row);
      });
    }
    data.results.forEach((item) => {
      SESSION.assessments.unshift(item);
    });
    SESSION.assessments = SESSION.assessments.slice(0, 100);
    renderPortfolioTable();
    renderOverview();
  }

  function renderPortfolioTable() {
    if (!SESSION.portfolio) return;
    const filter = $("portfolio-filter").value;
    const search = $("portfolio-search").value.trim().toLowerCase();
    const sort = $("portfolio-sort").value;
    const rows = SESSION.portfolio.results.filter((item) => {
      const matchesBand = filter === "all" || item.risk_band === filter;
      const label = (item.segment_id || "Unlabelled").toLowerCase();
      return matchesBand && label.includes(search);
    });
    if (sort === "score-desc") rows.sort((a, b) => b.risk_score - a.risk_score);
    else if (sort === "score-asc") rows.sort((a, b) => a.risk_score - b.risk_score);
    else rows.sort((a, b) => String(a.segment_id || "").localeCompare(String(b.segment_id || "")));
    $("portfolio-count-chip").textContent = `${rows.length} / ${SESSION.portfolio.results.length} SEGMENTS`;
    const table = $("portfolio-table-body");
    table.replaceChildren();
    if (!rows.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 4;
      td.className = "no-table-results";
      td.textContent = "No segments match the selected search and risk-band filters.";
      tr.append(td);
      table.append(tr);
      return;
    }
    rows.forEach((item) => {
      const row = document.createElement("tr");
      const segment = document.createElement("td");
      segment.textContent = item.segment_id || "Unlabelled";
      const score = document.createElement("td");
      score.textContent = String(item.risk_score);
      const bandCell = document.createElement("td");
      const badge = document.createElement("span");
      badge.className = `table-band ${riskClass(item.risk_band)}`;
      badge.textContent = (BAND_META[item.risk_band] || BAND_META.low).label;
      bandCell.append(badge);
      const model = document.createElement("td");
      model.textContent = item.model_version || "—";
      row.append(segment, score, bandCell, model);
      table.append(row);
    });
  }

  function clearSession() {
    SESSION.assessments = [];
    SESSION.lastAssessment = null;
    SESSION.portfolio = null;
    portfolioExport = null;
    $("assessment-form").reset();
    $("csv-input").value = "";
    $("csv-file").value = "";
    $("file-name").textContent = "No file selected";
    $("portfolio-results").hidden = true;
    $("result-empty").hidden = false;
    $("result-populated").hidden = true;
    $("result-status").textContent = "AWAITING INPUT";
    renderOverview();
    showToast("Session cleared", "Browser-session assessment results and portfolio output were cleared.");
  }

  function exportPortfolio() {
    if (!portfolioExport) {
      showToast("No portfolio to export", "Run a portfolio analysis first.", "error");
      return;
    }
    downloadFile("rain-portfolio-results.json", JSON.stringify(portfolioExport, null, 2));
  }

  async function loadCsvFile(file) {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".csv") && file.type !== "text/csv") {
      showToast("Unsupported file", "Choose a CSV file.", "error");
      return;
    }
    if (file.size > 1024 * 1024) {
      showToast("File too large", "CSV uploads are limited to 1 MB.", "error");
      return;
    }
    $("csv-input").value = await file.text();
    $("file-name").textContent = `${file.name} · ${Math.ceil(file.size / 1024)} KB`;
    showToast("CSV loaded", "Review the rows and start portfolio analysis.");
  }

  function downloadTemplate() {
    const header = "segment_id,speed_limit_kmh,observed_speed_kmh,traffic_volume_vph,visibility_m,rainfall_mm_per_hour,road_surface,lighting,road_type,junction_density_per_km,reported_crashes_last_12_months,time_of_day,vulnerable_road_users_present\n";
    downloadFile("rain-portfolio-template.csv", header, "text/csv");
  }

  function setOpsCard(index, state, message) {
    const card = $("ops-checks").children[index];
    if (!card) return;
    const badge = card.querySelector(".ops-badge");
    badge.className = `ops-badge ${state}`;
    badge.textContent = state.toUpperCase();
    const paragraph = card.querySelector("p");
    if (message) paragraph.textContent = message;
  }

  async function refreshOperations() {
    $("ops-summary").className = "ops-summary";
    $("ops-summary").innerHTML = '<span class="ops-summary-icon">⌁</span><div><strong>Checking service health</strong><p>Contacting the RAIN API endpoints.</p></div><span class="pulse-loader"></span>';
    const checks = await Promise.allSettled([
      apiFetch(API.live),
      apiFetch(API.ready),
      apiFetch(API.model)
    ]);
    const good = checks.filter((result) => result.status === "fulfilled").length;
    setOpsCard(0, checks[0].status === "fulfilled" ? "ok" : "fail",
      checks[0].status === "fulfilled" ? "HTTP liveness endpoint responded successfully." : checks[0].reason.message);
    setOpsCard(1, checks[1].status === "fulfilled" ? "ok" : "fail",
      checks[1].status === "fulfilled" ? "Scoring engine readiness confirmed." : checks[1].reason.message);
    setOpsCard(2, checks[2].status === "fulfilled" ? "ok" : "fail",
      checks[2].status === "fulfilled" ? "Model metadata retrieved successfully." : checks[2].reason.message);
    const summary = $("ops-summary");
    summary.className = `ops-summary ${good === 3 ? "ok" : "fail"}`;
    summary.replaceChildren();
    const icon = document.createElement("span");
    icon.className = "ops-summary-icon";
    icon.textContent = good === 3 ? "✓" : "!";
    const text = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = good === 3 ? "All systems operational" : `${good} of 3 checks available`;
    const detail = document.createElement("p");
    detail.textContent = good === 3 ? "The API and in-process heuristic are responding." : "Review the failed check and service logs.";
    text.append(title, detail);
    summary.append(icon, text);
    if (checks[2].status === "fulfilled") {
      const model = checks[2].value.data;
      SESSION.model = model;
      $("sidebar-version").textContent = `v${model.model_version || "—"}`;
      $("hero-model-version").textContent = `HEURISTIC / ${model.model_version || "—"}`.toUpperCase();
      $("assessment-model-version").textContent = model.model_version || "—";
      const root = $("model-metadata");
      root.replaceChildren();
      [
        ["MODEL VERSION", model.model_version],
        ["APPROACH", model.approach],
        ["SCORE RANGE", model.score_range],
        ["CALIBRATION", model.calibration_status]
      ].forEach(([label, value]) => {
        const block = document.createElement("div");
        const small = document.createElement("small");
        small.textContent = label;
        const strong = document.createElement("strong");
        strong.textContent = value || "—";
        block.append(small, strong);
        root.append(block);
      });
      $("model-disclaimer").textContent = model.disclaimer || "No disclaimer returned.";
    }
    setApiStatus(good === 3 ? "online" : "offline", good === 3 ? "API connected" : "API degraded");
  }

  function bindEvents() {
    all(".nav-item").forEach((button) => button.addEventListener("click", () => navigate(button.dataset.page)));
    all("[data-go]").forEach((button) => button.addEventListener("click", () => navigate(button.dataset.go)));
    $("assessment-form").addEventListener("submit", submitAssessment);
    $("assessment-form").addEventListener("reset", () => {
      $("result-empty").hidden = false;
      $("result-populated").hidden = true;
      $("result-status").textContent = "AWAITING INPUT";
      SESSION.lastAssessment = null;
    });
    $("export-assessment").addEventListener("click", exportLastAssessment);
    $("choose-file").addEventListener("click", () => $("csv-file").click());
    $("csv-file").addEventListener("change", (event) => loadCsvFile(event.target.files[0]));
    $("run-portfolio").addEventListener("click", runPortfolio);
    $("download-template").addEventListener("click", downloadTemplate);
    $("export-portfolio").addEventListener("click", exportPortfolio);
    $("clear-session").addEventListener("click", clearSession);
    $("portfolio-filter").addEventListener("change", renderPortfolioTable);
    $("portfolio-sort").addEventListener("change", renderPortfolioTable);
    $("portfolio-search").addEventListener("input", renderPortfolioTable);
    $("refresh-operations").addEventListener("click", refreshOperations);
    $("refresh-all").addEventListener("click", refreshOperations);
    $("mobile-menu").addEventListener("click", () => {
      const open = $("sidebar").classList.toggle("open");
      $("mobile-menu").setAttribute("aria-expanded", String(open));
    });
    const drop = $("drop-zone");
    ["dragenter", "dragover"].forEach((eventName) => drop.addEventListener(eventName, (event) => {
      event.preventDefault();
      drop.classList.add("drag-over");
    }));
    ["dragleave", "drop"].forEach((eventName) => drop.addEventListener(eventName, (event) => {
      event.preventDefault();
      drop.classList.remove("drag-over");
    }));
    drop.addEventListener("drop", (event) => loadCsvFile(event.dataTransfer.files[0]));
  }

  async function initialise() {
    bindEvents();
    updateClock();
    window.setInterval(updateClock, 30000);
    renderOverview();
    try {
      await refreshOperations();
    } catch (error) {
      setApiStatus("offline", "API unavailable");
      showToast("Could not connect to RAIN", error.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", initialise);
})();
