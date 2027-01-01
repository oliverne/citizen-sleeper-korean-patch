#!/usr/bin/env python3
"""Local web UI server for reviewing and approving AI translation proposals."""

from __future__ import annotations

import argparse
import json
import sys
import threading
import webbrowser
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DEFAULT_DECISIONS_PATH,
    DEFAULT_MANIFEST,
    DEFAULT_PROPOSALS_DIR,
    VALID_DECISIONS,
    find_unsupported_chars,
    load_decisions,
    load_manifest,
    load_proposals,
    save_json_atomic,
)

HTML_PAGE = r"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Citizen Sleeper KR — 번역 검수·승인</title>
<style>
  :root {
    --bg: #0f1216;
    --surface: #171b22;
    --surface-2: #1f252e;
    --border: #2c3542;
    --text: #e6ebf2;
    --muted: #92a0b3;
    --accent: #58a6ff;
    --high: #2ea043;
    --med: #d29922;
    --low: #f85149;
    --warn-bg: #3b1d1d;
    --ok-bg: #152f1e;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Pretendard", sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }
  header {
    position: sticky;
    top: 0;
    z-index: 10;
    background: rgba(15, 18, 22, 0.94);
    backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
    padding: 12px 20px;
  }
  .header-top {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 10px;
  }
  h1 { margin: 0; font-size: 16px; font-weight: 700; }
  .stats {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 12px;
    color: var(--muted);
  }
  .stats strong { color: var(--text); }
  .toolbar {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }
  .tabs { display: flex; flex-wrap: wrap; gap: 6px; }
  button, select, input[type="search"], textarea {
    font: inherit;
    color: var(--text);
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 6px;
  }
  button {
    padding: 5px 10px;
    font-size: 12px;
    cursor: pointer;
  }
  button:hover { border-color: var(--accent); }
  button.active {
    background: var(--accent);
    color: #0b1016;
    border-color: var(--accent);
    font-weight: 600;
  }
  button.primary {
    background: var(--high);
    color: #fff;
    border-color: var(--high);
    font-weight: 600;
  }
  button.danger {
    background: #3d1f23;
    border-color: var(--low);
    color: #ffb3b0;
  }
  select, input[type="search"] {
    padding: 5px 9px;
    font-size: 12px;
  }
  input[type="search"] { min-width: 220px; }
  main {
    max-width: 1120px;
    margin: 0 auto;
    padding: 16px 20px 64px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px 16px;
  }
  .card.selected {
    border-color: var(--accent);
    box-shadow: 0 0 0 1px var(--accent);
  }
  .card.decided-accept, .card.decided-alt, .card.decided-custom {
    border-left: 4px solid var(--high);
  }
  .card.decided-reject {
    border-left: 4px solid var(--muted);
    opacity: 0.85;
  }
  .card-head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 10px;
    font-size: 12px;
    color: var(--muted);
  }
  .badges { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .badge {
    display: inline-block;
    padding: 2px 7px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
  }
  .conf-high { background: rgba(46, 160, 67, 0.2); color: #7ee787; }
  .conf-medium { background: rgba(210, 153, 34, 0.22); color: #e3b341; }
  .conf-low { background: rgba(248, 81, 73, 0.22); color: #ffa198; }
  .cat { background: var(--surface-2); color: var(--muted); }
  .status-pill { background: var(--ok-bg); color: #7ee787; }
  .status-reject { background: #262c36; color: var(--muted); }
  .grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
  }
  @media (max-width: 900px) {
    .grid { grid-template-columns: 1fr; }
  }
  .box {
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 8px 10px;
    font-size: 13px;
    white-space: pre-wrap;
    word-break: break-word;
  }
  .box-label {
    display: block;
    font-size: 11px;
    color: var(--muted);
    margin-bottom: 4px;
    font-weight: 600;
  }
  .reason {
    margin-top: 8px;
    font-size: 12px;
    color: #c7d1de;
  }
  .alts {
    margin-top: 8px;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .glyph-warn {
    margin-top: 8px;
    padding: 6px 10px;
    border-radius: 6px;
    background: var(--warn-bg);
    border: 1px solid var(--low);
    color: #ffb3b0;
    font-size: 12px;
  }
  .editor {
    margin-top: 10px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  textarea {
    width: 100%;
    min-height: 54px;
    padding: 7px 9px;
    font-size: 13px;
    resize: vertical;
  }
  .actions {
    margin-top: 10px;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
  }
  .empty {
    text-align: center;
    padding: 48px 16px;
    color: var(--muted);
    border: 1px dashed var(--border);
    border-radius: 10px;
  }
  .hint {
    font-size: 11px;
    color: var(--muted);
    margin-left: auto;
  }
  .toast {
    position: fixed;
    right: 20px;
    bottom: 20px;
    background: #1f2937;
    border: 1px solid var(--accent);
    color: var(--text);
    padding: 8px 14px;
    border-radius: 8px;
    font-size: 12px;
    display: none;
  }
</style>
</head>
<body>
<header>
  <div class="header-top">
    <h1>Citizen Sleeper KR — 번역 검수·승인</h1>
    <div class="stats" id="stats">불러오는 중...</div>
    <button class="primary" id="bulkHighBtn">High 미결정 일괄 승인</button>
  </div>
  <div class="toolbar">
    <div class="tabs" id="tabs">
      <button data-filter="ambiguous" class="active">애매함 (Medium/Low)</button>
      <button data-filter="low">Low</button>
      <button data-filter="mistranslation">오역 (mistranslation)</button>
      <button data-filter="pending">미결정</button>
      <button data-filter="high">High</button>
      <button data-filter="glyph">글리프 경고</button>
      <button data-filter="accepted">승인됨</button>
      <button data-filter="rejected">거절됨</button>
      <button data-filter="all">전체</button>
    </div>
    <select id="batchFilter"><option value="">모든 배치</option></select>
    <input type="search" id="searchInput" placeholder="원문 / 번역 / UID / 사유 검색..." />
    <span class="hint">단축키: j/k 이동 · a 승인 · r 거절 · 1-3 대안</span>
  </div>
</header>
<main id="list"></main>
<div class="toast" id="toast"></div>

<script>
const state = {
  items: [],
  decisions: {},
  charsetSet: new Set(),
  stats: {},
  filter: "ambiguous",
  batch: "",
  query: "",
  selectedUid: null,
};

const IGNORED = new Set(["\n", "\r", "\t"]);

function findMissingGlyphs(text) {
  const out = [];
  const seen = new Set();
  for (const ch of (text || "")) {
    if (IGNORED.has(ch) || state.charsetSet.has(ch) || seen.has(ch)) continue;
    seen.add(ch);
    out.push(ch);
  }
  return out;
}

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.style.display = "block";
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => { el.style.display = "none"; }, 2200);
}

async function fetchState() {
  const res = await fetch("/api/state");
  const data = await res.json();
  state.items = data.items || [];
  state.decisions = data.decisions || {};
  state.charsetSet = new Set(Array.from(data.charset || ""));
  state.stats = data.stats || {};
  populateBatchFilter();
  render();
}

function populateBatchFilter() {
  const sel = document.getElementById("batchFilter");
  const cur = state.batch;
  const batches = Array.from(new Set(state.items.map(i => i.batch_id))).sort();
  sel.innerHTML = '<option value="">모든 배치</option>' +
    batches.map(b => `<option value="${escapeHtml(b)}">${escapeHtml(b)}</option>`).join("");
  sel.value = cur;
}

function escapeHtml(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function filteredItems() {
  const q = state.query.trim().toLowerCase();
  return state.items.filter(item => {
    const dec = state.decisions[item.uid];
    const hasGlyphIssue = findMissingGlyphs(item.proposed).length > 0 ||
      (dec && dec.decision !== "reject" && findMissingGlyphs(dec.text).length > 0);
    if (state.batch && item.batch_id !== state.batch) return false;
    if (state.filter === "ambiguous" && item.confidence === "high") return false;
    if (state.filter === "low" && item.confidence !== "low") return false;
    if (state.filter === "mistranslation" && !(item.categories || []).includes("mistranslation")) return false;
    if (state.filter === "pending" && dec) return false;
    if (state.filter === "high" && item.confidence !== "high") return false;
    if (state.filter === "glyph" && !hasGlyphIssue) return false;
    if (state.filter === "accepted" && !(dec && ["accept", "alt", "custom"].includes(dec.decision))) return false;
    if (state.filter === "rejected" && !(dec && dec.decision === "reject")) return false;
    if (q) {
      const hay = [item.uid, item.batch_id, item.en, item.ko_orig, item.proposed, item.reason, ...(item.alternatives || [])]
        .join("\n").toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function renderStats() {
  const s = state.stats;
  document.getElementById("stats").innerHTML =
    `전체 <strong>${s.total || 0}</strong> · ` +
    `미결정 <strong>${s.pending || 0}</strong> · ` +
    `High <strong>${s.high || 0}</strong> · ` +
    `애매함 <strong>${s.ambiguous || 0}</strong> · ` +
    `Low 미결정 <strong>${s.low_pending || 0}</strong> · ` +
    `미결정 오역 <strong>${s.mistranslation_pending || 0}</strong> · ` +
    `승인 <strong>${s.accepted || 0}</strong> · ` +
    `거절 <strong>${s.rejected || 0}</strong> · ` +
    `폰트 ${state.charsetSet.size}자`;
}

function render() {
  renderStats();
  const list = document.getElementById("list");
  const rows = filteredItems();
  if (rows.length === 0) {
    list.innerHTML = `<div class="empty">표시할 항목이 없습니다. (${state.items.length === 0 ? "translations/proposals/에 AI 제안 파일을 추가하세요." : "다른 필터를 선택해 보세요."})</div>`;
    return;
  }
  if (!state.selectedUid || !rows.some(r => r.uid === state.selectedUid)) {
    state.selectedUid = rows[0].uid;
  }

  list.innerHTML = rows.map(item => {
    const dec = state.decisions[item.uid];
    const decCls = dec ? `decided-${dec.decision}` : "";
    const selCls = item.uid === state.selectedUid ? "selected" : "";
    const missingProp = findMissingGlyphs(item.proposed);
    const currentText = dec && dec.text ? dec.text : item.proposed;
    const missingCur = findMissingGlyphs(currentText);
    const cats = (item.categories || []).map(c => `<span class="badge cat">${escapeHtml(c)}</span>`).join("");
    let statusBadge = "";
    if (dec) {
      if (dec.decision === "reject") statusBadge = `<span class="badge status-reject">거절(원본유지)</span>`;
      else statusBadge = `<span class="badge status-pill">승인 (${escapeHtml(dec.decision)})</span>`;
    }
    const alts = (item.alternatives || []).map((a, idx) =>
      `<button data-action="alt" data-uid="${escapeHtml(item.uid)}" data-alt-idx="${idx}">[${idx + 1}] ${escapeHtml(a)}</button>`
    ).join("");
    const glyphWarn = (missingProp.length || missingCur.length)
      ? `<div class="glyph-warn">⚠ 폰트 미수록 문자 발견: ${escapeHtml(Array.from(new Set([...missingProp, ...missingCur])).join(" "))}</div>`
      : "";

    return `
      <section class="card ${decCls} ${selCls}" data-uid="${escapeHtml(item.uid)}">
        <div class="card-head">
          <div class="badges">
            <span class="badge conf-${escapeHtml(item.confidence)}">${escapeHtml(item.confidence.toUpperCase())}</span>
            ${cats}
            ${statusBadge}
            <span>${escapeHtml(item.batch_id)} · ${escapeHtml(item.uid)}</span>
          </div>
        </div>
        <div class="grid">
          <div class="box"><span class="box-label">원문 (EN)</span>${escapeHtml(item.en)}</div>
          <div class="box"><span class="box-label">기존 v1.0</span>${escapeHtml(item.ko_orig)}</div>
          <div class="box"><span class="box-label">AI 추천안</span>${escapeHtml(item.proposed)}</div>
        </div>
        <div class="reason"><strong>사유:</strong> ${escapeHtml(item.reason || "-")}</div>
        ${glyphWarn}
        ${alts ? `<div class="alts"><span style="font-size:12px;color:var(--muted);align-self:center;">대안:</span>${alts}</div>` : ""}
        <div class="editor">
          <textarea data-editor-uid="${escapeHtml(item.uid)}" placeholder="직접 수정 문구를 입력하세요...">${escapeHtml(currentText)}</textarea>
          <div class="glyph-live" data-glyph-uid="${escapeHtml(item.uid)}" style="font-size:12px;color:#ffb3b0;"></div>
        </div>
        <div class="actions">
          <button class="primary" data-action="accept" data-uid="${escapeHtml(item.uid)}">추천안 승인 (a)</button>
          <button data-action="custom" data-uid="${escapeHtml(item.uid)}">입력값으로 저장</button>
          <button class="danger" data-action="reject" data-uid="${escapeHtml(item.uid)}">기존 유지/거절 (r)</button>
          ${dec ? `<button data-action="clear" data-uid="${escapeHtml(item.uid)}">결정 취소</button>` : ""}
        </div>
      </section>
    `;
  }).join("");

  list.querySelectorAll("textarea[data-editor-uid]").forEach(ta => {
    ta.addEventListener("input", () => {
      const uid = ta.getAttribute("data-editor-uid");
      const missing = findMissingGlyphs(ta.value);
      const hint = list.querySelector(`[data-glyph-uid="${CSS.escape(uid)}"]`);
      if (hint) {
        hint.textContent = missing.length ? `⚠ 미수록 문자: ${missing.join(" ")}` : "";
      }
    });
  });

  list.querySelectorAll(".card").forEach(card => {
    card.addEventListener("click", () => {
      state.selectedUid = card.getAttribute("data-uid");
      list.querySelectorAll(".card").forEach(c => c.classList.toggle("selected", c === card));
    });
  });

  list.querySelectorAll("button[data-action]").forEach(btn => {
    btn.addEventListener("click", async e => {
      e.stopPropagation();
      const uid = btn.getAttribute("data-uid");
      const action = btn.getAttribute("data-action");
      const item = state.items.find(i => i.uid === uid);
      if (!item) return;
      let text = "";
      if (action === "accept") text = item.proposed;
      else if (action === "alt") text = item.alternatives[Number(btn.getAttribute("data-alt-idx"))];
      else if (action === "custom") {
        const ta = list.querySelector(`textarea[data-editor-uid="${CSS.escape(uid)}"]`);
        text = ta ? ta.value : item.proposed;
      }
      await sendDecision(uid, action, text);
    });
  });
}

async function sendDecision(uid, decision, text) {
  const res = await fetch("/api/decide", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ uid, decision, text }),
  });
  const data = await res.json();
  if (!res.ok) {
    showToast(`오류: ${data.error || res.status}`);
    return;
  }
  state.decisions = data.decisions;
  state.stats = data.stats;
  showToast(decision === "clear" ? "결정을 취소했습니다." : `저장됨 (${decision})`);
  render();
}

document.getElementById("tabs").addEventListener("click", e => {
  const btn = e.target.closest("button[data-filter]");
  if (!btn) return;
  state.filter = btn.getAttribute("data-filter");
  document.querySelectorAll("#tabs button").forEach(b => b.classList.toggle("active", b === btn));
  render();
});

document.getElementById("batchFilter").addEventListener("change", e => {
  state.batch = e.target.value;
  render();
});

document.getElementById("searchInput").addEventListener("input", e => {
  state.query = e.target.value;
  render();
});

document.getElementById("bulkHighBtn").addEventListener("click", async () => {
  const res = await fetch("/api/bulk-accept-high", { method: "POST" });
  const data = await res.json();
  if (!res.ok) {
    showToast(`오류: ${data.error || res.status}`);
    return;
  }
  state.decisions = data.decisions;
  state.stats = data.stats;
  showToast(`High ${data.accepted_count}건 일괄 승인 (글리프 경고 ${data.skipped_glyph_count}건 제외)`);
  render();
});

document.addEventListener("keydown", async e => {
  const tag = (e.target && e.target.tagName || "").toLowerCase();
  if (tag === "textarea" || tag === "input" || tag === "select") return;
  const rows = filteredItems();
  if (!rows.length) return;
  let idx = rows.findIndex(r => r.uid === state.selectedUid);
  if (idx < 0) idx = 0;
  const cur = rows[idx];

  if (e.key === "j") {
    state.selectedUid = rows[Math.min(idx + 1, rows.length - 1)].uid;
    render();
  } else if (e.key === "k") {
    state.selectedUid = rows[Math.max(idx - 1, 0)].uid;
    render();
  } else if (e.key === "a") {
    await sendDecision(cur.uid, "accept", cur.proposed);
  } else if (e.key === "r") {
    await sendDecision(cur.uid, "reject", "");
  } else if (["1", "2", "3"].includes(e.key)) {
    const aIdx = Number(e.key) - 1;
    if (cur.alternatives && cur.alternatives[aIdx]) {
      await sendDecision(cur.uid, "alt", cur.alternatives[aIdx]);
    }
  }
});

fetchState();
</script>
</body>
</html>
"""


class ReviewState:
    def __init__(self, manifest_path: Path, proposals_dir: Path, decisions_path: Path) -> None:
        self.manifest_path = manifest_path
        self.proposals_dir = proposals_dir
        self.decisions_path = decisions_path
        self.lock = threading.Lock()
        manifest = load_manifest(manifest_path)
        self.charset = manifest.get("charset", "")
        self.charset_set = set(self.charset)

    def load_items(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for batch in load_proposals(self.proposals_dir):
            batch_id = batch.get("batch_id", "unknown")
            for item in batch.get("items", []):
                row = dict(item)
                row["batch_id"] = batch_id
                items.append(row)
        return items

    def compute_stats(self, items: list[dict[str, Any]], decisions: dict[str, Any]) -> dict[str, int]:
        stats = {
            "total": len(items),
            "pending": 0,
            "high": 0,
            "ambiguous": 0,
            "low_pending": 0,
            "mistranslation_pending": 0,
            "accepted": 0,
            "rejected": 0,
        }
        for item in items:
            if item.get("confidence") == "high":
                stats["high"] += 1
            else:
                stats["ambiguous"] += 1
            dec = decisions.get(item["uid"])
            if not dec:
                stats["pending"] += 1
                if item.get("confidence") == "low":
                    stats["low_pending"] += 1
                if "mistranslation" in (item.get("categories") or []):
                    stats["mistranslation_pending"] += 1
            elif dec.get("decision") == "reject":
                stats["rejected"] += 1
            else:
                stats["accepted"] += 1
        return stats

    def get_state(self) -> dict[str, Any]:
        with self.lock:
            items = self.load_items()
            decisions_doc = load_decisions(self.decisions_path)
            decisions = decisions_doc["decisions"]
            return {
                "items": items,
                "decisions": decisions,
                "charset": self.charset,
                "stats": self.compute_stats(items, decisions),
            }

    def decide(self, uid: str, decision: str, text: str = "", note: str = "") -> dict[str, Any]:
        if decision not in VALID_DECISIONS:
            raise ValueError(f"Invalid decision: {decision}")
        with self.lock:
            items = self.load_items()
            known = {i["uid"] for i in items}
            if uid not in known:
                raise KeyError(f"UID not found in proposals: {uid}")
            decisions_doc = load_decisions(self.decisions_path)
            decisions = decisions_doc["decisions"]
            if decision == "clear":
                decisions.pop(uid, None)
            else:
                if decision in ("accept", "alt", "custom") and not text:
                    raise ValueError("Decision requires non-empty text")
                decisions[uid] = {
                    "decision": decision,
                    "text": text if decision != "reject" else "",
                    "note": note,
                    "decided_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
            save_json_atomic(self.decisions_path, decisions_doc)
            return {
                "decisions": decisions,
                "stats": self.compute_stats(items, decisions),
            }

    def bulk_accept_high(self) -> dict[str, Any]:
        with self.lock:
            items = self.load_items()
            decisions_doc = load_decisions(self.decisions_path)
            decisions = decisions_doc["decisions"]
            accepted_count = 0
            skipped_glyph_count = 0
            now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            for item in items:
                uid = item["uid"]
                if uid in decisions or item.get("confidence") != "high":
                    continue
                proposed = item.get("proposed", "")
                if not proposed or find_unsupported_chars(proposed, self.charset_set):
                    skipped_glyph_count += 1
                    continue
                decisions[uid] = {
                    "decision": "accept",
                    "text": proposed,
                    "note": "bulk_accept_high",
                    "decided_at": now,
                }
                accepted_count += 1
            save_json_atomic(self.decisions_path, decisions_doc)
            return {
                "accepted_count": accepted_count,
                "skipped_glyph_count": skipped_glyph_count,
                "decisions": decisions,
                "stats": self.compute_stats(items, decisions),
            }


def make_handler(review_state: ReviewState):
    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, code: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(body.decode("utf-8"))

        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path == "/":
                raw = HTML_PAGE.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            if path == "/api/state":
                self._send_json(HTTPStatus.OK, review_state.get_state())
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            try:
                if path == "/api/decide":
                    data = self._read_json()
                    result = review_state.decide(
                        uid=str(data.get("uid", "")),
                        decision=str(data.get("decision", "")),
                        text=str(data.get("text", "")),
                        note=str(data.get("note", "")),
                    )
                    self._send_json(HTTPStatus.OK, result)
                    return
                if path == "/api/bulk-accept-high":
                    result = review_state.bulk_accept_high()
                    self._send_json(HTTPStatus.OK, result)
                    return
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            except KeyError as exc:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
            except (ValueError, json.JSONDecodeError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description="Run local translation review/approval web UI.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true", help="Open browser automatically")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--proposals", type=Path, default=DEFAULT_PROPOSALS_DIR)
    parser.add_argument("--decisions", type=Path, default=DEFAULT_DECISIONS_PATH)
    args = parser.parse_args()

    state = ReviewState(args.manifest, args.proposals, args.decisions)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(state))
    url = f"http://{args.host}:{args.port}/"
    print(f"=== Citizen Sleeper KR 번역 검수 서버 ===\n주소: {url} (종료: Ctrl+C)")
    if args.open:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n서버를 종료합니다.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
