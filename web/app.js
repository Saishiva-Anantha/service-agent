/* Puravankara Compliance Intelligence Portal — Frontend Controller */

const state = {
  dashboard: null,
  requirements: [],
  documents: [],
  selectedFiles: [],
  chatHistory: [],
  activeJobId: null,
  pollTimer: null,
  searchDebounce: null,
};

document.addEventListener("DOMContentLoaded", () => {
  initNavigation();
  initUploadDropzone();
  initProjectSelector();
  loadAllData();
});

/* ── Navigation ──────────────────────────────────────────────────────── */
function initNavigation() {
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });
}

function switchTab(tabName) {
  document.querySelectorAll(".nav-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `tab-${tabName}`);
  });
  if (tabName === "tracker") loadTracker();
  if (tabName === "dashboard" || tabName === "architecture") loadDashboard();
}

function initProjectSelector() {
  const sel = document.getElementById("projectSelector");
  sel.addEventListener("change", () => {
    document.getElementById("heroProjectName").textContent = sel.value.split("—")[0].trim();
  });
}

/* ── Data Loading ────────────────────────────────────────────────────── */
async function loadAllData() {
  await Promise.all([loadHealth(), loadDashboard(), loadTracker()]);
}

async function loadHealth() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    if (data.model) {
      document.getElementById("heroModelBadge").textContent = data.model;
    }
  } catch (e) {
    console.warn("Health check failed:", e);
  }
}

async function loadDashboard() {
  try {
    const res = await fetch("/api/dashboard");
    const data = await res.json();
    state.dashboard = data;
    state.documents = data.documents || [];

    renderKPIs(data.kpis);
    renderDonutChart(data.status_distribution, data.kpis.compliance_rate);
    renderCategoryChart(data.categories);
    renderDocProgress(data.documents);
    renderDeadlines(data.deadlines);
    renderActivity(data.recent_activity);
    renderSampleBanner(data);
    populateDocumentFilters(data.documents);
    renderRepositoryTable(data.documents);
    renderQADocScope(data.documents);
  } catch (e) {
    showToast("Failed to load dashboard metrics: " + e.message);
  }
}

function renderKPIs(k) {
  document.getElementById("kpiDocs").textContent = k.documents;
  document.getElementById("kpiAvgTime").textContent = k.avg_processing_time_sec
    ? `Avg processing: ${k.avg_processing_time_sec}s/doc`
    : "Avg processing: —";
  document.getElementById("kpiReqs").textContent = k.requirements;
  document.getElementById("kpiVerified").textContent = `${k.verified} human-verified`;
  document.getElementById("kpiCompleted").textContent = k.completed;
  document.getElementById("kpiRate").textContent = `${k.compliance_rate}% compliance rate`;
  document.getElementById("kpiPending").textContent = k.pending;
  document.getElementById("kpiIssues").textContent = k.issues;
  document.getElementById("kpiIssuesSplit").textContent = `${k.missing} missing · ${k.expired} expired`;
  document.getElementById("kpiFlagged").textContent = k.flagged;
}

function renderSampleBanner(data) {
  const banner = document.getElementById("sampleBanner");
  const chips = document.getElementById("sampleFilesChips");
  const available = (data.sample_status && data.sample_status.available) || [];
  const unprocessed = (data.sample_status && data.sample_status.unprocessed) || [];
  const hasExtractionErrors = state.requirements.some((r) => r.requirement === "Extraction error");

  chips.innerHTML = available.map((f) => `<span class="chip">📄 ${escapeHtml(f)}</span>`).join("");

  if ((unprocessed.length > 0 || data.kpis.documents === 0 || hasExtractionErrors) && available.length > 0) {
    banner.classList.remove("hidden");
    const txt = document.getElementById("sampleBannerText");
    if (hasExtractionErrors) {
      txt.textContent = "Previous database entries contain model errors from an earlier run. Click 'Process Sample Documents' or 'Re-Index All 5 Samples' to run live Gemini 3.5 Flash extraction.";
    } else {
      txt.textContent = `${available.length} Puravankara compliance PDFs are available in the workspace (${unprocessed.length} not yet processed).`;
    }
  } else {
    banner.classList.add("hidden");
  }
}

/* ── Charts (Pure SVG) ───────────────────────────────────────────────── */
function renderDonutChart(dist, rate) {
  const wrap = document.getElementById("donutChartWrap");
  const entries = [
    { key: "Completed", val: dist.Completed || 0, color: "#059669" },
    { key: "Pending", val: dist.Pending || 0, color: "#D97706" },
    { key: "Missing", val: dist.Missing || 0, color: "#DC2626" },
    { key: "Expired", val: dist.Expired || 0, color: "#6B7280" },
  ];
  const total = entries.reduce((s, e) => s + e.val, 0);
  if (!total) {
    wrap.innerHTML = `<div class="muted-sm">Upload compliance documents to view status distribution.</div>`;
    return;
  }

  const r = 64;
  const c = 2 * Math.PI * r;
  let offset = 0;
  const circles = entries
    .filter((e) => e.val > 0)
    .map((e) => {
      const len = (e.val / total) * c;
      const seg = `<circle cx="90" cy="90" r="${r}" fill="none" stroke="${e.color}" stroke-width="22" stroke-dasharray="${len} ${c - len}" stroke-dashoffset="${-offset}" transform="rotate(-90 90 90)"/>`;
      offset += len;
      return seg;
    })
    .join("");

  const legend = entries
    .map(
      (e) =>
        `<div style="display:flex;align-items:center;gap:6px;font-size:0.78rem;">
          <span style="width:10px;height:10px;border-radius:3px;background:${e.color};display:inline-block;"></span>
          <span>${e.key}: <strong>${e.val}</strong></span>
        </div>`
    )
    .join("");

  wrap.innerHTML = `
    <svg width="180" height="180" viewBox="0 0 180 180">
      <circle cx="90" cy="90" r="${r}" fill="none" stroke="#F3F4F6" stroke-width="22"/>
      ${circles}
      <text x="90" y="86" text-anchor="middle" font-size="22" font-weight="700" fill="#0B1F3A">${rate}%</text>
      <text x="90" y="104" text-anchor="middle" font-size="10" fill="#6B7280">COMPLIANT</text>
    </svg>
    <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:6px 16px;margin-top:8px;">${legend}</div>
  `;
}

function renderCategoryChart(categories) {
  const wrap = document.getElementById("categoryChartWrap");
  if (!categories || !categories.length) {
    wrap.innerHTML = `<div class="muted-sm">No extracted categories yet.</div>`;
    return;
  }
  const maxTotal = Math.max(...categories.map((c) => c.Total), 1);
  wrap.innerHTML = categories
    .slice(0, 7)
    .map((c) => {
      const pct = Math.round((c.Total / maxTotal) * 100);
      return `
        <div class="bar-row">
          <div class="bar-row-head">
            <span><strong>${escapeHtml(c.category)}</strong></span>
            <span>${c.Total} reqs (${c.Completed} done)</span>
          </div>
          <div class="bar-track">
            <div class="bar-seg-navy" style="width:${pct}%"></div>
          </div>
        </div>
      `;
    })
    .join("");
}

function renderDocProgress(docs) {
  const wrap = document.getElementById("docProgressWrap");
  if (!docs || !docs.length) {
    wrap.innerHTML = `<div class="muted-sm">No documents indexed yet.</div>`;
    return;
  }
  wrap.innerHTML = docs
    .slice(0, 6)
    .map((d) => {
      const s = d.summary || {};
      const tot = Math.max(s.Total || 0, 1);
      const g = ((s.Completed || 0) / tot) * 100;
      const a = ((s.Pending || 0) / tot) * 100;
      const r = ((s.Missing || 0) / tot) * 100;
      const sl = ((s.Expired || 0) / tot) * 100;
      const timeBadge = d.processing_time_sec ? ` · ${d.processing_time_sec}s` : "";
      return `
        <div class="bar-row">
          <div class="bar-row-head">
            <span title="${escapeHtml(d.filename)}"><strong>${escapeHtml(truncate(d.filename, 30))}</strong></span>
            <span>${d.compliance_pct}% (${s.Total || 0}${timeBadge})</span>
          </div>
          <div class="bar-track">
            <div class="bar-seg-green" style="width:${g}%"></div>
            <div class="bar-seg-amber" style="width:${a}%"></div>
            <div class="bar-seg-red" style="width:${r}%"></div>
            <div class="bar-seg-slate" style="width:${sl}%"></div>
          </div>
        </div>
      `;
    })
    .join("");
}

function renderDeadlines(deadlines) {
  const el = document.getElementById("deadlinesList");
  if (!deadlines || !deadlines.length) {
    el.innerHTML = `<div class="muted-sm">No expiry or due dates extracted yet.</div>`;
    return;
  }
  el.innerHTML = deadlines
    .map((d) => {
      let urgency;
      if (d.status === "Expired") {
        urgency = `<span class="status-pill status-Expired">Expired ${Math.abs(d.days_left)}d ago</span>`;
      } else if (d.status === "Completed") {
        urgency = `<span class="status-pill status-Completed">Valid · ${escapeHtml(d.date_str)}</span>`;
      } else if (d.days_left < 0) {
        urgency = `<span class="status-pill status-Missing">Overdue ${Math.abs(d.days_left)}d</span>`;
      } else if (d.days_left <= 90) {
        urgency = `<span class="status-pill status-Pending">Due in ${d.days_left}d</span>`;
      } else {
        urgency = `<span class="status-pill status-Completed">${escapeHtml(d.date_str)}</span>`;
      }
      return `
        <div class="list-item">
          <div>
            <div class="list-item-title">${escapeHtml(d.requirement)} <span class="code-badge">${escapeHtml(d.req_code)}</span></div>
            <div class="list-item-sub">${escapeHtml(d.filename)} · ${escapeHtml(d.document_category)} · Date: ${escapeHtml(d.date_str)}</div>
          </div>
          ${urgency}
        </div>
      `;
    })
    .join("");
}

function renderActivity(logs) {
  const el = document.getElementById("activityList");
  if (!logs || !logs.length) {
    el.innerHTML = `<div class="muted-sm">No recent activity logged.</div>`;
    return;
  }
  el.innerHTML = logs
    .map(
      (a) => `
      <div class="list-item">
        <div>
          <div class="list-item-title">${escapeHtml(a.description)}</div>
          <div class="list-item-sub">${escapeHtml(a.event_type)} · ${escapeHtml((a.created_at || "").slice(0, 16).replace("T", " "))}</div>
        </div>
      </div>
    `
    )
    .join("");
}

/* ── Upload & 6-Layer Pipeline ───────────────────────────────────────── */
function initUploadDropzone() {
  const dz = document.getElementById("dropZone");
  const input = document.getElementById("pdfFileInput");

  dz.addEventListener("dragover", (e) => {
    e.preventDefault();
    dz.classList.add("dragover");
  });
  dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
  dz.addEventListener("drop", (e) => {
    e.preventDefault();
    dz.classList.remove("dragover");
    addSelectedFiles(Array.from(e.dataTransfer.files));
  });
  input.addEventListener("change", (e) => {
    addSelectedFiles(Array.from(e.target.files));
    input.value = "";
  });
}

function addSelectedFiles(files) {
  const pdfs = files.filter((f) => f.name.toLowerCase().endsWith(".pdf"));
  if (pdfs.length !== files.length) {
    showToast("Only PDF files are accepted for compliance processing.");
  }
  state.selectedFiles.push(...pdfs);
  renderSelectedFiles();
}

function clearSelectedFiles() {
  state.selectedFiles = [];
  renderSelectedFiles();
}

function renderSelectedFiles() {
  const bar = document.getElementById("selectedFilesBar");
  const list = document.getElementById("selectedFilesList");
  const count = document.getElementById("selectedCount");
  if (!state.selectedFiles.length) {
    bar.classList.add("hidden");
    return;
  }
  bar.classList.remove("hidden");
  count.textContent = `${state.selectedFiles.length} PDF file(s) ready`;
  list.innerHTML = state.selectedFiles
    .map((f) => `<span class="chip">📄 ${escapeHtml(f.name)} (${Math.max(1, Math.round(f.size / 1024))} KB)</span>`)
    .join("");
}

async function uploadAndProcess() {
  if (!state.selectedFiles.length) return;
  const btn = document.getElementById("startUploadBtn");
  btn.disabled = true;

  const formData = new FormData();
  formData.append("project_name", document.getElementById("projectSelector").value);
  state.selectedFiles.forEach((f) => formData.append("files", f));

  try {
    const res = await fetch("/api/documents/upload", { method: "POST", body: formData });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Upload failed");
    clearSelectedFiles();
    pollJob(data.job_id);
  } catch (e) {
    showToast("Upload failed: " + e.message);
  } finally {
    btn.disabled = false;
  }
}

async function processSampleDocs(force) {
  switchTab("upload");
  try {
    const res = await fetch("/api/documents/process-samples", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        force,
        project_name: document.getElementById("projectSelector").value,
      }),
    });
    const data = await res.json();
    if (data.already_processed) {
      showToast(data.message);
      return;
    }
    if (!res.ok) throw new Error(data.error || "Failed to start sample processing");
    pollJob(data.job_id);
  } catch (e) {
    showToast("Sample processing error: " + e.message);
  }
}

function pollJob(jobId) {
  if (state.pollTimer) clearInterval(state.pollTimer);
  state.activeJobId = jobId;
  const resultsWrap = document.getElementById("jobResultsWrap");
  resultsWrap.classList.add("hidden");
  resultsWrap.innerHTML = "";

  const tick = async () => {
    try {
      const res = await fetch(`/api/jobs/${jobId}`);
      const job = await res.json();
      updatePipelineUI(job);
      if (job.status === "completed") {
        clearInterval(state.pollTimer);
        state.pollTimer = null;
        showToast("Compliance processing completed!");
        await loadAllData();
      }
    } catch (e) {
      console.warn("Job poll error:", e);
    }
  };
  tick();
  state.pollTimer = setInterval(tick, 900);
}

function updatePipelineUI(job) {
  const pct = Math.round((job.pct || 0) * 100);
  document.getElementById("pipelineStatusTitle").textContent =
    job.status === "completed"
      ? `Pipeline Complete (${job.total_files} document${job.total_files > 1 ? "s" : ""})`
      : `Processing ${job.file_index || 1}/${job.total_files}: ${job.current_file || ""}`;
  document.getElementById("pipelineStatusSub").textContent = job.step || "";
  document.getElementById("pipelinePctText").textContent = `${pct}%`;
  document.getElementById("pipelineProgressBar").style.width = `${pct}%`;

  const activeLayer = job.layer || 1;
  document.querySelectorAll("#layersGrid .layer-step").forEach((el) => {
    const l = parseInt(el.dataset.layer, 10);
    el.classList.remove("done", "active");
    if (job.status === "completed" || l < activeLayer) {
      el.classList.add("done");
    } else if (l === activeLayer) {
      el.classList.add("active");
    }
  });

  if (job.results && job.results.length) {
    const wrap = document.getElementById("jobResultsWrap");
    wrap.classList.remove("hidden");
    wrap.innerHTML = job.results
      .map((r) => {
        if (!r.ok) {
          return `<div class="list-item"><div class="list-item-title">❌ ${escapeHtml(r.filename)}</div><span class="flag-badge">${escapeHtml(r.error)}</span></div>`;
        }
        const s = r.summary || {};
        return `
          <div class="list-item">
            <div>
              <div class="list-item-title">✅ ${escapeHtml(r.filename)} <span class="code-badge">${escapeHtml(r.doc_type)}</span></div>
              <div class="list-item-sub">${r.page_count} pages · ${r.processing_time_sec}s · ${r.requirements_count} requirements extracted</div>
            </div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <span class="status-pill status-Completed">${s.Completed || 0} Completed</span>
              <span class="status-pill status-Pending">${s.Pending || 0} Pending</span>
              <span class="status-pill status-Missing">${s.Missing || 0} Missing</span>
              <span class="status-pill status-Expired">${s.Expired || 0} Expired</span>
            </div>
          </div>
        `;
      })
      .join("");
  }
}

/* ── Compliance Tracker ──────────────────────────────────────────────── */
function debounceLoadTracker() {
  if (state.searchDebounce) clearTimeout(state.searchDebounce);
  state.searchDebounce = setTimeout(loadTracker, 250);
}

function populateDocumentFilters(docs) {
  const docSel = document.getElementById("filterDoc");
  const current = docSel.value;
  docSel.innerHTML = `<option value="all">All Documents (${docs.length})</option>` +
    docs.map((d) => `<option value="${d.id}">${escapeHtml(d.filename)}</option>`).join("");
  if ([...docSel.options].some((o) => o.value === current)) docSel.value = current;
}

async function loadTracker() {
  const params = new URLSearchParams({
    doc_id: document.getElementById("filterDoc").value,
    status: document.getElementById("filterStatus").value,
    category: document.getElementById("filterCategory").value,
    search: document.getElementById("filterSearch").value,
    flagged_only: document.getElementById("filterFlagged").checked ? "true" : "false",
  });

  try {
    const res = await fetch(`/api/requirements?${params.toString()}`);
    const data = await res.json();
    state.requirements = data.requirements || [];
    populateCategoryFilter(state.requirements);
    renderTrackerSummary(data.summary, data.total_unfiltered);
    renderTrackerTable(state.requirements);
    if (state.dashboard) renderSampleBanner(state.dashboard);
  } catch (e) {
    showToast("Failed to load requirements: " + e.message);
  }
}

function populateCategoryFilter(reqs) {
  const sel = document.getElementById("filterCategory");
  if (sel.options.length > 1) return;
  const cats = [...new Set(reqs.map((r) => r.document_category).filter(Boolean))].sort();
  sel.innerHTML = `<option value="all">All Categories</option>` +
    cats.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join("");
}

function renderTrackerSummary(sum, totalUnfiltered) {
  const strip = document.getElementById("trackerSummaryStrip");
  strip.innerHTML = `
    <span class="chip">Showing ${sum.Total || 0} of ${totalUnfiltered || 0} Requirements</span>
    <span class="status-pill status-Completed">Completed: ${sum.Completed || 0}</span>
    <span class="status-pill status-Pending">Pending: ${sum.Pending || 0}</span>
    <span class="status-pill status-Missing">Missing: ${sum.Missing || 0}</span>
    <span class="status-pill status-Expired">Expired: ${sum.Expired || 0}</span>
  `;
}

function renderTrackerTable(reqs) {
  const tbody = document.getElementById("trackerTableBody");
  if (!reqs.length) {
    tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;padding:2rem;color:#6B7280;">No compliance requirements found matching your filters. Upload PDFs or run sample ingestion.</td></tr>`;
    return;
  }

  tbody.innerHTML = reqs
    .map((r) => {
      const st = r.status || "Pending";
      const code = r.req_code || `REQ-${String(r.id).padStart(4, "0")}`;
      const party = r.responsible_person || r.responsible_dept || r.responsible_party || "—";
      const dates = [
        r.issue_date ? `Issue: ${escapeHtml(r.issue_date)}` : "",
        r.expiry_date ? `Expiry: ${escapeHtml(r.expiry_date)}` : "",
        r.due_date ? `Due: ${escapeHtml(r.due_date)}` : "",
      ]
        .filter(Boolean)
        .join("<br>") || "—";
      const evSource = r.evidence_doc
        ? `<div style="margin-top:4px;font-size:0.72rem;color:#059669;">🔗 Matched: ${escapeHtml(truncate(r.evidence_doc, 22))} (p.${r.evidence_page || 1})</div>`
        : "";
      const flagged = r.flagged_for_review ? `<span class="flag-badge">Review</span>` : "";
      const verified = r.verification_status === "Verified" ? `<span class="verified-badge">Verified</span>` : "";

      return `
        <tr>
          <td>
            <div style="display:flex;gap:4px;align-items:center;margin-bottom:3px;flex-wrap:wrap;">
              <span class="code-badge">${escapeHtml(code)}</span> ${flagged} ${verified}
            </div>
            <div class="req-main-title">${escapeHtml(r.requirement || "Untitled")}</div>
            <div class="req-sub-desc">${escapeHtml(truncate(r.description || "", 115))}</div>
          </td>
          <td>
            <div><strong>${escapeHtml(r.document_category || "—")}</strong></div>
            <div class="list-item-sub">${escapeHtml(r.clause_number || "No clause")}</div>
            <div class="list-item-sub">${escapeHtml(truncate(r.section_heading || "", 36))}</div>
          </td>
          <td>
            <div><strong>${escapeHtml(truncate(r.filename || "—", 26))}</strong></div>
            <div class="list-item-sub">Page ${r.source_page || 1}</div>
            <button class="btn btn-link" style="padding:0;font-size:0.74rem;" onclick="openPdfModal(${r.document_id}, '${escapeJs(r.filename || "Document")}', ${r.source_page || 1})">View PDF p.${r.source_page || 1}</button>
          </td>
          <td style="white-space:nowrap;">${dates}</td>
          <td>${escapeHtml(truncate(party, 40))}</td>
          <td>
            <div style="max-width:210px;font-size:0.75rem;">${escapeHtml(truncate(r.supporting_evidence || "—", 85))}</div>
            ${evSource}
          </td>
          <td><span class="status-pill status-${escapeHtml(st)}">${escapeHtml(st)}</span></td>
          <td>
            <button class="btn btn-outline btn-sm" onclick="openReqModal(${r.id})">Inspect / Verify</button>
          </td>
        </tr>
      `;
    })
    .join("");
}

/* ── Requirement Detail & Human Verification Modal ───────────────────── */
function openReqModal(reqId) {
  const r = state.requirements.find((x) => x.id === reqId);
  if (!r) return;
  document.getElementById("modalReqCode").textContent = r.req_code || `REQ-${r.id}`;
  document.getElementById("modalReqTitle").textContent = r.requirement || "Compliance Requirement";

  const body = document.getElementById("modalReqBody");
  body.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
      <span class="status-pill status-${escapeHtml(r.status || "Pending")}">${escapeHtml(r.status || "Pending")}</span>
      <button class="btn btn-outline btn-sm" onclick="openPdfModal(${r.document_id}, '${escapeJs(r.filename || "Document")}', ${r.source_page || 1})">
        Open Source PDF (${escapeHtml(r.filename || "")} · Page ${r.source_page || 1})
      </button>
    </div>

    <div class="detail-grid">
      <div><strong>Category:</strong> ${escapeHtml(r.document_category || "—")}</div>
      <div><strong>Clause / Section:</strong> ${escapeHtml(r.clause_number || "—")} · ${escapeHtml(r.section_heading || "—")}</div>
      <div><strong>Issue Date:</strong> ${escapeHtml(r.issue_date || "—")}</div>
      <div><strong>Expiry / Due Date:</strong> ${escapeHtml(r.expiry_date || r.due_date || "—")}</div>
      <div><strong>Responsible Party:</strong> ${escapeHtml(r.responsible_party || "—")}</div>
      <div><strong>Department / Person:</strong> ${escapeHtml(r.responsible_dept || "—")} / ${escapeHtml(r.responsible_person || "—")}</div>
    </div>

    <div>
      <h4 class="sub-heading">Obligation Description</h4>
      <p style="font-size:0.86rem;color:#374151;">${escapeHtml(r.description || "—")}</p>
    </div>

    <div class="detail-box">
      <strong>Required Supporting Evidence:</strong> ${escapeHtml(r.supporting_evidence || "Not specified")}<br/>
      <strong>Conditions &amp; Obligations:</strong> ${escapeHtml(r.conditions || "None stated")}
    </div>

    <div class="card" style="background:#F8FAFC;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
        <h4 class="sub-heading" style="margin:0;">Layer 5 · Cross-Document Matched Evidence</h4>
        <button class="btn btn-navy btn-sm" onclick="matchSingleEvidence(${r.id})">Find Best Evidence Across Repo</button>
      </div>
      <div id="modalEvidenceBox" style="font-size:0.8rem;color:#374151;">
        ${
          r.matched_evidence
            ? `<strong>Source:</strong> ${escapeHtml(r.evidence_doc || "")} (Page ${r.evidence_page || 1}, distance ${r.evidence_score || 0})<p style="margin-top:4px;">${escapeHtml(r.matched_evidence)}</p>`
            : "No matched evidence snippet cached yet. Click 'Find Best Evidence Across Repo'."
        }
      </div>
    </div>

    <div class="card">
      <h4 class="sub-heading">Human Verification &amp; Status Override</h4>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:0.75rem;margin-bottom:0.75rem;">
        <div>
          <label class="muted-sm">Compliance Status</label>
          <select id="editStatus" class="select" style="width:100%;">
            ${["Completed", "Pending", "Missing", "Expired"]
              .map((s) => `<option value="${s}" ${r.status === s ? "selected" : ""}>${s}</option>`)
              .join("")}
          </select>
        </div>
        <div>
          <label class="muted-sm">Verification State</label>
          <select id="editVerification" class="select" style="width:100%;">
            ${["Unverified", "Verified", "Needs Follow-up"]
              .map((v) => `<option value="${v}" ${r.verification_status === v ? "selected" : ""}>${v}</option>`)
              .join("")}
          </select>
        </div>
      </div>
      <label class="checkbox-pill" style="margin-bottom:0.75rem;">
        <input type="checkbox" id="editFlagged" ${r.flagged_for_review ? "checked" : ""} />
        <span>Keep flagged for review</span>
      </label>
      <textarea id="editNotes" class="input" style="width:100%;min-height:70px;margin-bottom:0.75rem;" placeholder="Reviewer audit notes…">${escapeHtml(r.verification_notes || "")}</textarea>
      <div style="display:flex;justify-content:flex-end;gap:0.5rem;">
        <button class="btn btn-outline" onclick="closeModal('reqModal')">Cancel</button>
        <button class="btn btn-gold" onclick="saveRequirementReview(${r.id})">Save Verification</button>
      </div>
    </div>
  `;

  document.getElementById("reqModal").classList.remove("hidden");
}

async function saveRequirementReview(reqId) {
  const payload = {
    status: document.getElementById("editStatus").value,
    verification_status: document.getElementById("editVerification").value,
    flagged_for_review: document.getElementById("editFlagged").checked,
    verification_notes: document.getElementById("editNotes").value,
  };
  try {
    const res = await fetch(`/api/requirements/${reqId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error("Save failed");
    closeModal("reqModal");
    showToast("Requirement verification saved.");
    await loadAllData();
  } catch (e) {
    showToast("Error saving verification: " + e.message);
  }
}

async function matchSingleEvidence(reqId) {
  const box = document.getElementById("modalEvidenceBox");
  box.textContent = "Searching FAISS vector indices across repository…";
  try {
    const res = await fetch(`/api/requirements/${reqId}/match-evidence`, { method: "POST" });
    const data = await res.json();
    if (!data.candidates || !data.candidates.length) {
      box.textContent = "No matching passage found in repository.";
      return;
    }
    box.innerHTML = data.candidates
      .slice(0, 3)
      .map(
        (c, i) => `
        <div style="padding:6px 8px;background:#fff;border:1px solid #E5E7EB;border-radius:8px;margin-top:6px;">
          <strong>#${i + 1} · ${escapeHtml(c.filename)} (Page ${c.page_number})</strong>
          <div style="color:#4B5563;margin-top:2px;">${escapeHtml(c.text)}</div>
        </div>`
      )
      .join("");
    await loadTracker();
  } catch (e) {
    box.textContent = "Evidence matching failed: " + e.message;
  }
}

async function rematchAllEvidence() {
  showToast("Running cross-document evidence matching…");
  try {
    const res = await fetch("/api/evidence/match-all", { method: "POST" });
    const data = await res.json();
    showToast(`Matched evidence for ${data.updated} of ${data.total} requirements.`);
    await loadAllData();
  } catch (e) {
    showToast("Cross-doc match error: " + e.message);
  }
}

/* ── RAG Q&A ─────────────────────────────────────────────────────────── */
function renderQADocScope(docs) {
  const wrap = document.getElementById("qaDocList");
  if (!docs || !docs.length) {
    wrap.innerHTML = `<div class="muted-sm">No documents uploaded yet.</div>`;
    return;
  }
  wrap.innerHTML = docs
    .map(
      (d) => `
      <label class="qa-doc-item">
        <input type="checkbox" class="qa-doc-cb" value="${d.id}" checked />
        <span><strong>${escapeHtml(truncate(d.filename, 30))}</strong> (${d.page_count}p)</span>
      </label>`
    )
    .join("");
}

function askSuggested(question) {
  document.getElementById("qaInput").value = question;
  submitQuestion(new Event("submit"));
}

async function submitQuestion(e) {
  e.preventDefault();
  const input = document.getElementById("qaInput");
  const q = input.value.trim();
  if (!q) return;

  const docIds = Array.from(document.querySelectorAll(".qa-doc-cb:checked")).map((cb) => parseInt(cb.value, 10));
  input.value = "";

  state.chatHistory.push({ role: "user", text: q });
  renderChat();

  const btn = document.getElementById("qaSendBtn");
  btn.disabled = true;
  btn.textContent = "Retrieving…";

  try {
    const res = await fetch("/api/qa", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: q, doc_ids: docIds }),
    });
    const data = await res.json();
    state.chatHistory.push({ role: "assistant", answer: data.answer, sources: data.sources || [] });
    renderChat();
  } catch (err) {
    state.chatHistory.push({ role: "assistant", answer: "Error: " + err.message, sources: [] });
    renderChat();
  } finally {
    btn.disabled = false;
    btn.textContent = "Ask Agent";
  }
}

function renderChat() {
  const container = document.getElementById("chatMessages");
  if (!state.chatHistory.length) {
    container.innerHTML = `
      <div class="chat-empty">
        <div class="chat-empty-icon">🏛️</div>
        <h4>Ask the Puravankara Compliance Agent</h4>
        <p>Responses are generated strictly from FAISS-retrieved passages with exact document filenames and page citations.</p>
      </div>`;
    return;
  }

  container.innerHTML = state.chatHistory
    .map((m) => {
      if (m.role === "user") {
        return `<div class="bubble-user">${escapeHtml(m.text)}</div>`;
      }
      const srcs = (m.sources || [])
        .slice(0, 4)
        .map(
          (s, idx) => `
          <div class="source-card">
            <div class="source-card-head">
              <span>[Source ${idx + 1}] ${escapeHtml(truncate(s.filename || "Doc", 22))}</span>
              <button class="btn btn-link" style="padding:0;font-size:0.72rem;" onclick="openPdfModal(${s.doc_id}, '${escapeJs(s.filename || "Document")}', ${s.page_number || 1})">p.${s.page_number}</button>
            </div>
            <div style="color:#4B5563;">${escapeHtml(s.text)}</div>
          </div>`
        )
        .join("");
      return `
        <div class="bubble-ai">
          <div class="bubble-ai-answer">${escapeHtml(m.answer || "")}</div>
          ${srcs ? `<div class="sources-grid">${srcs}</div>` : ""}
        </div>
      `;
    })
    .join("");
  container.scrollTop = container.scrollHeight;
}

function clearChat() {
  state.chatHistory = [];
  renderChat();
}

/* ── Repository Table ────────────────────────────────────────────────── */
function renderRepositoryTable(docs) {
  const tbody = document.getElementById("repoTableBody");
  if (!docs || !docs.length) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;padding:1.5rem;color:#6B7280;">No documents in repository.</td></tr>`;
    return;
  }
  tbody.innerHTML = docs
    .map((d) => {
      const s = d.summary || {};
      return `
        <tr>
          <td><strong>${escapeHtml(d.filename)}</strong><div class="list-item-sub">${escapeHtml((d.upload_time || "").slice(0, 16).replace("T", " "))}</div></td>
          <td><span class="code-badge">${escapeHtml(d.doc_type || "Compliance")}</span></td>
          <td>${d.page_count} pages · ${d.ocr_used ? "Tesseract OCR" : "PyMuPDF Digital"}</td>
          <td>${d.processing_time_sec ? d.processing_time_sec + " s" : "—"}</td>
          <td>${s.Total || 0} (✅ ${s.Completed || 0} · ⏳ ${s.Pending || 0} · ❌ ${s.Missing || 0} · 🔴 ${s.Expired || 0})</td>
          <td><strong>${d.compliance_pct}%</strong></td>
          <td style="white-space:nowrap;">
            <button class="btn btn-outline btn-sm" onclick="openPdfModal(${d.id}, '${escapeJs(d.filename)}', 1)">View PDF</button>
            <button class="btn btn-danger btn-sm" onclick="deleteDoc(${d.id}, '${escapeJs(d.filename)}')">Delete</button>
          </td>
        </tr>
      `;
    })
    .join("");
}

async function deleteDoc(docId, fname) {
  if (!confirm(`Delete ${fname} and all its extracted requirements & FAISS index?`)) return;
  try {
    const res = await fetch(`/api/documents/${docId}`, { method: "DELETE" });
    if (!res.ok) throw new Error("Delete failed");
    showToast(`Deleted ${fname}`);
    await loadAllData();
  } catch (e) {
    showToast("Delete error: " + e.message);
  }
}

/* ── Modals & Helpers ────────────────────────────────────────────────── */
function openPdfModal(docId, filename, page) {
  document.getElementById("pdfModalTitle").textContent = `${filename} — Page ${page || 1}`;
  document.getElementById("pdfFrame").src = `/api/documents/${docId}/pdf#page=${page || 1}`;
  document.getElementById("pdfModal").classList.remove("hidden");
}

function closeModal(id) {
  document.getElementById(id).classList.add("hidden");
  if (id === "pdfModal") document.getElementById("pdfFrame").src = "";
}

function closeModalOnBackdrop(e, id) {
  if (e.target.id === id) closeModal(id);
}

function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  setTimeout(() => t.classList.add("hidden"), 4000);
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function escapeJs(str) {
  return String(str ?? "").replace(/\\/g, "\\\\").replace(/'/g, "\\'");
}

function truncate(str, n) {
  const s = String(str ?? "");
  return s.length > n ? s.slice(0, n) + "…" : s;
}
