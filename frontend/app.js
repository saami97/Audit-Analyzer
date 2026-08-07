const state = {
  sessionId: sessionStorage.getItem("auditlens_session") || crypto.randomUUID(),
  documents: [],
  selectedDocIds: new Set(),
  viewerDocId: null,
};
sessionStorage.setItem("auditlens_session", state.sessionId);

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

// ---------- Icons (Feather-style, stroke=currentColor) ----------
const ICON_PATHS = {
  shieldCheck: '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6l7-3z"/><path d="M9 12l2 2 4-4"/>',
  chat: '<path d="M21 11.5a8.38 8.38 0 01-.9 3.8 8.5 8.5 0 01-7.6 4.7 8.38 8.38 0 01-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 01-.9-3.8 8.5 8.5 0 014.7-7.6 8.38 8.38 0 013.8-.9h.5a8.48 8.48 0 018 8v.5z"/>',
  clipboardCheck: '<rect x="6" y="4" width="12" height="16" rx="2"/><path d="M9 4V3a1 1 0 011-1h4a1 1 0 011 1v1"/><path d="M9 12l2 2 4-4"/>',
  barChart: '<path d="M4 19V10"/><path d="M12 19V4"/><path d="M20 19v-7"/>',
  uploadCloud: '<path d="M17.5 19a4.5 4.5 0 000-9 6 6 0 00-11.6 1.6A4 4 0 007 19h10.5z"/><path d="M12 12v6"/><path d="M9 15l3-3 3 3"/>',
  trash: '<path d="M3 6h18"/><path d="M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2"/><path d="M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/>',
  eye: '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>',
  send: '<path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/>',
  download: '<path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><path d="M7 10l5 5 5-5"/><path d="M12 15V3"/>',
  checkCircle: '<path d="M22 11.08V12a10 10 0 11-5.93-9.14"/><path d="M22 4L12 14.01l-3-3"/>',
  xCircle: '<circle cx="12" cy="12" r="10"/><path d="M15 9l-6 6"/><path d="M9 9l6 6"/>',
  alertTriangle: '<path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
  alertCircle: '<circle cx="12" cy="12" r="10"/><path d="M12 8v4"/><path d="M12 16h.01"/>',
  minusCircle: '<circle cx="12" cy="12" r="10"/><path d="M8 12h8"/>',
  fileText: '<path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/><path d="M16 13H8"/><path d="M16 17H8"/><path d="M10 9H8"/>',
  bookOpen: '<path d="M2 3h6a4 4 0 014 4v14a3 3 0 00-3-3H2z"/><path d="M22 3h-6a4 4 0 00-4 4v14a3 3 0 013-3h7z"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  zap: '<path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/>',
  inbox: '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.45 5.11L2 12v6a2 2 0 002 2h16a2 2 0 002-2v-6l-3.45-6.89A2 2 0 0016.76 4H7.24a2 2 0 00-1.79 1.11z"/>',
  // Deliberately distinct from checkCircle/xCircle: those denote the grounding
  // verdict in the same meta row, and reusing them for the rating control made
  // the two read as the same thing.
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  moon: '<path d="M21 12.8A9 9 0 1111.2 3a7 7 0 009.8 9.8z"/>',
  thumbsUp: '<path d="M14 9V5a3 3 0 00-3-3l-4 9v11h11.28a2 2 0 002-1.7l1.38-9A2 2 0 0019.7 9z"/><path d="M7 22H4a2 2 0 01-2-2v-7a2 2 0 012-2h3"/>',
  thumbsDown: '<path d="M10 15v4a3 3 0 003 3l4-9V2H5.72a2 2 0 00-2 1.7l-1.38 9A2 2 0 004.3 15z"/><path d="M17 2h3a2 2 0 012 2v7a2 2 0 01-2 2h-3"/>',
};

function icon(name, cls = "icon") {
  return `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICON_PATHS[name] || ""}</svg>`;
}

async function api(path, opts = {}) {
  const res = await fetch(path, opts);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || JSON.stringify(body);
    } catch (_) {}
    throw new Error(detail);
  }
  const ct = res.headers.get("content-type") || "";
  return ct.includes("application/json") ? res.json() : res;
}

// ---------- Theme ----------
// Both themes are pure token swaps -- no component has a light or dark variant,
// which is what --on-brand buys us: the button paints the accent gradient and
// --on-brand text in either theme without knowing which one is active.
function applyTheme(name) {
  document.documentElement.dataset.theme = name;
  localStorage.setItem("auditlens_theme", name);
  const btn = $("#themeToggle");
  if (btn) {
    btn.innerHTML = icon(name === "dark" ? "sun" : "moon", "icon-sm");
    btn.title = name === "dark" ? "Switch to light theme" : "Switch to dark theme";
  }
}

function initTheme() {
  applyTheme(localStorage.getItem("auditlens_theme") || "dark");
  $("#themeToggle").addEventListener("click", () =>
    applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark")
  );
}

// ---------- Tabs ----------
function initTabs() {
  $$(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      $$(".tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      $$(".tab-panel").forEach((p) => p.classList.add("hidden"));
      $(`#panel-${btn.dataset.tab}`).classList.remove("hidden");
      if (btn.dataset.tab === "metrics") loadMetrics();
      if (btn.dataset.tab === "gap") populateGapSelects();
    });
  });
}

// ---------- Health ----------
async function checkHealth() {
  const pill = $("#apiStatus");
  try {
    const h = await api("/api/health");
    if (h.llm_configured) {
      pill.className = "status-pill status-ok";
      pill.innerHTML = `<span class="status-dot"></span> ${escapeHtml(h.generation_model || "Connected")}`;
    } else {
      pill.className = "status-pill status-warn";
      pill.innerHTML = '<span class="status-dot pulse-dot"></span> API key not set';
    }
  } catch (e) {
    pill.className = "status-pill status-error";
    pill.innerHTML = '<span class="status-dot"></span> API unreachable';
  }
}

// ---------- Documents ----------
async function loadDocuments() {
  state.documents = await api("/api/documents");
  if (state.selectedDocIds.size === 0) {
    state.documents.forEach((d) => state.selectedDocIds.add(d.doc_id));
  }
  renderDocList();
  renderViewerDocSelect();
}

function badgeClass(type) {
  return { policy: "badge-policy", regulation: "badge-regulation", other: "badge-other" }[type] || "badge-other";
}

function renderDocList() {
  const container = $("#docList");
  container.innerHTML = "";
  if (state.documents.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">${icon("inbox", "icon-lg")}</div>
        <div class="empty-title">No documents yet</div>
        <div class="empty-body">Upload a policy — and a regulation, to unlock gap analysis.</div>
      </div>`;
    return;
  }
  state.documents.forEach((doc) => {
    const el = document.createElement("div");
    el.className = "doc-card animate-in";
    el.innerHTML = `
      <div class="flex items-start gap-2.5">
        <input type="checkbox" class="mt-1 doc-check w-3.5 h-3.5" data-id="${doc.doc_id}" ${state.selectedDocIds.has(doc.doc_id) ? "checked" : ""}/>
        <div class="w-7 h-7 doc-icon flex items-center justify-center shrink-0 mt-0.5">
          ${icon("fileText", "icon-sm")}
        </div>
        <div class="flex-1 min-w-0">
          <div class="text-[12.5px] font-medium truncate strong" title="${doc.filename}">${doc.filename}</div>
          <div class="flex items-center gap-1.5 mt-1">
            <span class="badge ${badgeClass(doc.doc_type)}">${doc.doc_type}</span>
            <span class="text-[10.5px] subtle">${doc.num_chunks} chunks${doc.num_pages ? " · " + doc.num_pages + "p" : ""}</span>
          </div>
          ${
            doc.redacted_pii_count > 0
              ? `<div class="pii-note mt-1" title="Redacted before indexing — the value never reached the vector store or the model">
                   ${icon("alertCircle", "icon-sm")}
                   <span>${escapeHtml(doc.redacted_pii_summary || `${doc.redacted_pii_count} PII pattern(s)`)} redacted</span>
                 </div>`
              : ""
          }
          <div class="flex gap-1 mt-1.5 -ml-1">
            <button class="icon-btn view-doc" data-id="${doc.doc_id}" title="View source">${icon("eye", "icon-sm")}</button>
            <button class="icon-btn danger del-doc" data-id="${doc.doc_id}" title="Delete">${icon("trash", "icon-sm")}</button>
          </div>
        </div>
      </div>`;
    container.appendChild(el);
  });

  $$(".doc-check").forEach((cb) =>
    cb.addEventListener("change", (e) => {
      const id = e.target.dataset.id;
      e.target.checked ? state.selectedDocIds.add(id) : state.selectedDocIds.delete(id);
    })
  );
  $$(".view-doc").forEach((btn) => btn.addEventListener("click", (e) => loadDocContent(btn.dataset.id)));
  $$(".del-doc").forEach((btn) =>
    btn.addEventListener("click", async (e) => {
      if (!confirm("Delete this document?")) return;
      await api(`/api/documents/${btn.dataset.id}`, { method: "DELETE" });
      state.selectedDocIds.delete(btn.dataset.id);
      await loadDocuments();
    })
  );
}

async function uploadFile(file, docType) {
  $("#uploadProgress").classList.remove("hidden");
  $("#dropzone").classList.add("hidden");
  try {
    const form = new FormData();
    form.append("file", file);
    form.append("doc_type", docType);
    const doc = await api("/api/documents/upload", { method: "POST", body: form });
    state.selectedDocIds.add(doc.doc_id);
    await loadDocuments();
  } catch (e) {
    alert("Upload failed: " + e.message);
  } finally {
    $("#uploadProgress").classList.add("hidden");
    $("#dropzone").classList.remove("hidden");
  }
}

function initDropzone() {
  const zone = $("#dropzone");
  ["dragenter", "dragover"].forEach((evt) =>
    zone.addEventListener(evt, (e) => {
      e.preventDefault();
      zone.classList.add("dragover");
    })
  );
  ["dragleave", "drop"].forEach((evt) =>
    zone.addEventListener(evt, (e) => {
      e.preventDefault();
      zone.classList.remove("dragover");
    })
  );
  zone.addEventListener("drop", (e) => {
    const file = e.dataTransfer.files[0];
    if (file) uploadFile(file, $("#uploadType").value);
  });
}

// ---------- Source viewer ----------
function renderViewerDocSelect() {
  const sel = $("#viewerDocSelect");
  sel.innerHTML = '<option value="">Select document…</option>';
  state.documents.forEach((d) => {
    const opt = document.createElement("option");
    opt.value = d.doc_id;
    opt.textContent = d.filename;
    sel.appendChild(opt);
  });
  sel.onchange = () => sel.value && loadDocContent(sel.value);
}

function renderViewerEmptyState() {
  $("#viewerContent").innerHTML = `
    <div class="empty-state">
      <div class="empty-icon">${icon("bookOpen", "icon-lg")}</div>
      <div class="empty-title">No source open</div>
      <div class="empty-body">
        Click a citation chip on any answer, or pick a document above, to see the
        exact clause it came from — highlighted in place.
      </div>
    </div>`;
}

async function loadDocContent(docId, highlightChunkId = null) {
  const container = $("#viewerContent");
  container.innerHTML = `<div class="flex items-center gap-2 subtle text-[12px] p-2"><span class="spinner"></span> Loading…</div>`;
  const data = await api(`/api/documents/${docId}/content`);
  state.viewerDocId = docId;
  $("#viewerDocSelect").value = docId;
  container.innerHTML = "";
  data.chunks.forEach((c) => {
    const block = document.createElement("div");
    block.className = "chunk-block";
    block.dataset.chunkId = c.chunk_id;
    const pageLabel = c.page ? ` · p.${c.page}` : "";
    // Make the redaction placeholders stand out so an auditor can see at a glance
    // what was scrubbed and exactly where, without the value ever being stored.
    const body = escapeHtml(c.text).replace(
      /\[REDACTED_([A-Z]+)\]/g,
      (_m, kind) => `<span class="redacted" title="A ${kind.toLowerCase()} was removed here before indexing">${icon("alertCircle", "icon-sm")}${kind}</span>`
    );
    block.innerHTML = `<div class="heading">${escapeHtml(c.heading_path)}${pageLabel}</div><div>${body}</div>`;
    container.appendChild(block);
  });
  if (highlightChunkId) highlightChunk(highlightChunkId);
}

function highlightChunk(chunkId) {
  $$(".chunk-block").forEach((b) => b.classList.remove("highlighted"));
  const target = document.querySelector(`.chunk-block[data-chunk-id="${cssEscape(chunkId)}"]`);
  if (target) {
    target.classList.add("highlighted");
    target.scrollIntoView({ behavior: "smooth", block: "center" });
  }
}

function cssEscape(s) {
  return s.replace(/[^a-zA-Z0-9_-]/g, (c) => "\\" + c);
}

async function showCitation(citation) {
  if (state.viewerDocId !== citation.doc_id) {
    await loadDocContent(citation.doc_id, citation.chunk_id);
  } else {
    highlightChunk(citation.chunk_id);
  }
}

// ---------- Chat ----------
function escapeHtml(s) {
  const div = document.createElement("div");
  div.textContent = s;
  return div.innerHTML;
}

// Minimal Markdown renderer. Models format answers with headings, bold and bullets;
// without this the UI shows the raw ## and ** characters. Input is HTML-escaped
// first, so every pattern below operates on inert text and can't inject markup.
function renderMarkdown(text) {
  let h = escapeHtml(text);
  h = h.replace(/`([^`\n]+)`/g, '<code class="md-code">$1</code>');
  h = h.replace(/^\s*#{1,6}\s+(.+)$/gm, '<div class="md-h">$1</div>');
  h = h.replace(/^\s*(?:-{3,}|\*{3,}|_{3,})\s*$/gm, '<div class="md-hr"></div>');
  h = h.replace(/^\s*&gt;\s?(.*)$/gm, '<div class="md-quote">$1</div>');
  h = h.replace(/^\s*(?:[-*•])\s+(.+)$/gm, '<div class="md-li">$1</div>');
  h = h.replace(/^\s*(\d+)\.\s+(.+)$/gm, '<div class="md-li md-num"><span>$1.</span>$2</div>');
  h = h.replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
  h = h.replace(/(^|[^*\w])\*([^*\n]+)\*/g, "$1<em>$2</em>");
  // Block elements already break the line; drop the newline that followed them so
  // the <br> pass below doesn't add a second blank line.
  h = h.replace(/<\/div>\n+/g, "</div>");
  h = h.replace(/\n{2,}/g, '<div class="md-gap"></div>').replace(/\n/g, "<br/>");
  return h;
}

function confidenceClass(conf) {
  if (conf >= 0.75) return "high";
  if (conf >= 0.55) return "med";
  return "low";
}

function appendUserMessage(text) {
  const row = document.createElement("div");
  row.className = "msg-row user animate-in";
  row.innerHTML = `
    <div class="avatar avatar-user">
      <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
    </div>
    <div class="msg-bubble bubble-user px-4 py-2.5 text-[13.5px]"></div>`;
  row.querySelector(".msg-bubble").textContent = text;
  $("#chatMessages").appendChild(row);
  row.scrollIntoView({ behavior: "smooth", block: "end" });
}

function appendAssistantMessage(result) {
  const row = document.createElement("div");
  row.className = "msg-row animate-in";

  const answerHtml = renderMarkdown(result.answer).replace(/\[(\d+)\]/g, (m, n) => {
    const idx = parseInt(n, 10) - 1;
    return result.citations[idx]
      ? `<button class="citation-chip cite-ref" data-idx="${idx}" style="padding:1px 6px;font-size:10.5px;">[${n}]</button>`
      : m;
  });

  const chips = result.citations
    .map(
      (c, i) =>
        `<button class="citation-chip cite-chip" data-idx="${i}">${icon("fileText", "icon-sm")}<span class="chip-label">${escapeHtml(c.filename)} › ${escapeHtml(c.heading_path)}${c.page ? " p." + c.page : ""}</span></button>`
    )
    .join(" ");

  const cc = confidenceClass(result.confidence);
  const isWelcome = result.qa_id === "welcome";

  const bubble = document.createElement("div");
  bubble.className = "msg-bubble bubble-assistant px-4 py-3 text-[13.5px]";
  bubble.innerHTML = `
    <div class="md leading-relaxed">${answerHtml}</div>
    ${chips ? `<div class="flex flex-wrap gap-1.5 mt-2.5">${chips}</div>` : ""}
    <div class="flex items-center gap-2.5 mt-2.5 pt-2 border-t hairline text-[11px] subtle">
      <span class="flex items-center gap-1.5" title="Confidence: ${(result.confidence * 100).toFixed(0)}%">
        <span class="confidence-bar-track"><span class="confidence-bar-fill conf-${cc}" style="width:${Math.round(result.confidence * 100)}%"></span></span>
        ${(result.confidence * 100).toFixed(0)}%
      </span>
      <span class="flex items-center gap-1 text-conf-${result.grounded ? "high" : "low"}">${icon(result.grounded ? "checkCircle" : "xCircle", "icon-sm")}${result.grounded ? "Grounded" : "Not grounded"}</span>
      <span>${result.latency_ms}ms</span>
      ${
        !isWelcome
          ? `<span class="ml-auto flex items-center gap-1">
        <span class="fb-label">Helpful?</span>
        <button class="fb-btn" data-rating="up" title="Yes — this answer was helpful" aria-label="Rate helpful">${icon("thumbsUp", "icon-sm")}</button>
        <button class="fb-btn" data-rating="down" title="No — this answer was not helpful" aria-label="Rate not helpful">${icon("thumbsDown", "icon-sm")}</button>
      </span>`
          : ""
      }
    </div>
    ${result.escalate ? `<div class="escalate-banner">${icon("alertTriangle", "icon-sm shrink-0 mt-0.5")}<span><strong>Needs compliance officer review</strong><br/>${escapeHtml(result.escalate_reason || "")}</span></div>` : ""}
  `;

  bubble.querySelectorAll(".cite-ref, .cite-chip").forEach((btn) =>
    btn.addEventListener("click", () => showCitation(result.citations[parseInt(btn.dataset.idx, 10)]))
  );
  bubble.querySelectorAll(".fb-btn").forEach((btn) =>
    btn.addEventListener("click", async () => {
      const group = btn.parentElement;
      try {
        await api("/api/chat/feedback", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ qa_id: result.qa_id, rating: btn.dataset.rating }),
        });
      } catch (e) {
        // Without this the promise rejected silently and the button simply did
        // nothing, which is indistinguishable from the feature being broken.
        const label = group.querySelector(".fb-label");
        if (label) {
          label.textContent = "Couldn't save";
          label.classList.add("fb-error");
        }
        return;
      }
      bubble.querySelectorAll(".fb-btn").forEach((b) => b.classList.remove("selected-up", "selected-down"));
      btn.classList.add(btn.dataset.rating === "up" ? "selected-up" : "selected-down");
      const label = group.querySelector(".fb-label");
      if (label) label.textContent = "Thanks";
      // Keep the dashboard truthful if it's already on screen.
      if (!$("#panel-metrics").classList.contains("hidden")) loadMetrics();
    })
  );

  row.innerHTML = `<div class="avatar avatar-assistant">${icon("shieldCheck", "icon-sm")}</div>`;
  row.appendChild(bubble);
  $("#chatMessages").appendChild(row);
  row.scrollIntoView({ behavior: "smooth", block: "end" });
}

function appendThinking() {
  const row = document.createElement("div");
  row.id = "thinkingBubble";
  row.className = "msg-row animate-in";
  row.innerHTML = `
    <div class="avatar avatar-assistant">${icon("shieldCheck", "icon-sm")}</div>
    <div class="msg-bubble bubble-assistant px-4 py-2.5 text-[13px] flex items-center gap-2 subtle">
      <span class="spinner"></span> retrieving &amp; reasoning…
    </div>`;
  $("#chatMessages").appendChild(row);
  row.scrollIntoView({ behavior: "smooth", block: "end" });
}

async function sendMessage() {
  const input = $("#chatInput");
  const message = input.value.trim();
  if (!message) return;
  input.value = "";
  appendUserMessage(message);
  appendThinking();
  try {
    const result = await api("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        message,
        doc_ids: Array.from(state.selectedDocIds),
      }),
    });
    $("#thinkingBubble")?.remove();
    appendAssistantMessage(result);
  } catch (e) {
    $("#thinkingBubble")?.remove();
    const row = document.createElement("div");
    row.className = "msg-row animate-in";
    row.innerHTML = `<div class="avatar avatar-assistant">${icon("shieldCheck", "icon-sm")}</div>
      <div class="msg-bubble px-4 py-2.5 text-[13px] error-bubble">${icon("alertTriangle", "icon-sm inline mr-1")}${escapeHtml(e.message)}</div>`;
    $("#chatMessages").appendChild(row);
    row.scrollIntoView({ behavior: "smooth", block: "end" });
  }
}

// ---------- Gap analysis ----------
function populateGapSelects() {
  const policySel = $("#gapPolicySelect");
  const regSel = $("#gapRegSelect");
  const fill = (sel, filterType) => {
    sel.innerHTML = "";
    const docs = state.documents.filter((d) => d.doc_type === filterType);
    const list = docs.length ? docs : state.documents;
    if (list.length === 0) sel.innerHTML = '<option value="">No documents uploaded</option>';
    list.forEach((d) => {
      const opt = document.createElement("option");
      opt.value = d.doc_id;
      opt.textContent = `${d.filename} (${d.doc_type})`;
      sel.appendChild(opt);
    });
  };
  fill(policySel, "policy");
  fill(regSel, "regulation");
}

const SEVERITY_META = {
  conflict: { label: "Conflict", icon: "alertTriangle" },
  gap: { label: "Gap", icon: "alertCircle" },
  partial: { label: "Partial", icon: "minusCircle" },
  aligned: { label: "Aligned", icon: "checkCircle" },
};

async function runGapAnalysis() {
  const policyId = $("#gapPolicySelect").value;
  const regId = $("#gapRegSelect").value;
  const focus = $("#gapFocus").value.trim();
  if (!policyId || !regId) {
    alert("Upload and select both a policy and a regulation document.");
    return;
  }
  const btn = $("#runGapBtn");
  const originalHtml = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Running…';
  $("#gapResults").innerHTML = "";
  $("#gapSummary").classList.add("hidden");
  try {
    const result = await api("/api/gap-analysis", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ policy_doc_id: policyId, regulation_doc_id: regId, focus_question: focus || null }),
    });
    $("#gapSummaryText").textContent = result.summary;
    $("#gapSummary").classList.remove("hidden");
    const container = $("#gapResults");
    result.findings.forEach((f, fi) => {
      const meta = SEVERITY_META[f.severity] || SEVERITY_META.gap;
      const el = document.createElement("div");
      el.className = `severity-card severity-${f.severity} animate-in`;
      const chips = f.citations
        .map(
          (c, i) =>
            `<button class="citation-chip gap-cite" data-fi="${fi}" data-idx="${i}">${icon("fileText", "icon-sm")}<span class="chip-label">${escapeHtml(c.filename)} › ${escapeHtml(c.heading_path)}</span></button>`
        )
        .join(" ");
      el.innerHTML = `
        <div class="flex items-center justify-between mb-1.5">
          <span class="severity-badge">${icon(meta.icon, "icon-sm")}${meta.label}</span>
          <span class="text-[11px] subtle">${escapeHtml(f.regulation_clause)}</span>
        </div>
        <div class="text-[13px] muted">${escapeHtml(f.explanation)}</div>
        ${f.policy_clause ? `<div class="text-[11.5px] muted mt-1.5">Matched policy section: <span class="font-medium">${escapeHtml(f.policy_clause)}</span></div>` : ""}
        <div class="flex flex-wrap gap-1.5 mt-2.5">${chips}</div>
      `;
      container.appendChild(el);
    });
    container.querySelectorAll(".gap-cite").forEach((btn2) => {
      const finding = result.findings[parseInt(btn2.dataset.fi, 10)];
      const citation = finding.citations[parseInt(btn2.dataset.idx, 10)];
      btn2.addEventListener("click", () => showCitation(citation));
    });
  } catch (e) {
    $("#gapResults").innerHTML = `<div class="text-[13px] error-text flex items-center gap-1.5">${icon("alertTriangle", "icon-sm")}${escapeHtml(e.message)}</div>`;
  } finally {
    btn.disabled = false;
    btn.innerHTML = originalHtml;
  }
}

// ---------- Metrics ----------
function statTile(label, value, sub, iconName) {
  return `
    <div class="stat-tile">
      <div class="flex items-start justify-between mb-2">
        <div class="stat-icon">${icon(iconName, "icon")}</div>
      </div>
      <div class="text-2xl font-bold strong">${value}</div>
      <div class="text-[11.5px] muted mt-0.5">${label}</div>
      ${sub ? `<div class="text-[10.5px] subtle mt-1">${sub}</div>` : ""}
    </div>`;
}

async function loadMetrics() {
  const m = await api("/api/metrics");
  const rated = m.thumbs_up + m.thumbs_down;
  const acc = m.accuracy_rate === null ? "—" : (m.accuracy_rate * 100).toFixed(0) + "%";
  // "—" on its own reads as broken; say what populates it.
  const accSub = rated
    ? `${m.thumbs_up} helpful / ${m.thumbs_down} not helpful · ${rated} of ${m.total_questions} rated`
    : "Rate an answer with 👍 / 👎 to populate this";
  $("#metricsGrid").innerHTML = [
    statTile("Questions answered", m.total_questions, null, "chat"),
    statTile("Answer accuracy", acc, accSub, "thumbsUp"),
    statTile("Avg. response time", (m.avg_latency_ms / 1000).toFixed(1) + "s", null, "clock"),
    statTile("Escalation rate", (m.escalation_rate * 100).toFixed(0) + "%", "flagged for compliance review", "alertTriangle"),
    // Headline the cumulative figure, but attribute the assumption in the subtitle
    // rather than presenting an unqualified number as if it were measured.
    statTile(
      "Est. review time saved",
      m.total_time_saved_minutes >= 60
        ? (m.total_time_saved_minutes / 60).toFixed(1) + " hrs"
        : m.total_time_saved_minutes.toFixed(0) + " min",
      `${m.avg_time_saved_minutes.toFixed(1)} min/query · assumes ${m.manual_baseline_minutes} min manual lookup, less measured response time`,
      "zap"
    ),
  ].join("");
}

// ---------- Wiring ----------
function init() {
  initTheme();
  initTabs();
  initDropzone();
  checkHealth();
  loadDocuments();
  renderViewerEmptyState();

  $("#fileInput").addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (file) uploadFile(file, $("#uploadType").value);
    e.target.value = "";
  });

  $("#sendBtn").addEventListener("click", sendMessage);
  $("#chatInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  $("#exportBtn").addEventListener("click", () => {
    window.open(`/api/export/${state.sessionId}?format=pdf`, "_blank");
  });

  $("#runGapBtn").addEventListener("click", runGapAnalysis);

  appendAssistantMessage({
    answer:
      "Welcome to AuditLens. Upload a policy document (and optionally a regulation) on the left, then ask a question. I only answer from the uploaded text and cite my sources — I don't provide legal advice, and I'll flag anything that needs a compliance officer's review.",
    citations: [],
    confidence: 1,
    grounded: true,
    escalate: false,
    latency_ms: 0,
    qa_id: "welcome",
  });
}

document.addEventListener("DOMContentLoaded", init);
