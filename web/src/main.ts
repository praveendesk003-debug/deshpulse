import "./style.css";

type BriefItem = {
  number?: number; title: string; url: string; summary?: string; source: string;
  region: string; topic: string; score: number; reasons: string[];
  published_at?: string | null; date_kind?: string; also_reported_by?: string[];
};
type Briefing = {
  version: number; language: string; profile: { id: string; name: string };
  generated_at: string; window_hours: number; items: BriefItem[];
};

const app = document.querySelector<HTMLDivElement>("#app")!;
let briefing: Briefing | null = null;
let query = "";
let topicFilter = "all";
let regionFilter = "all";

app.innerHTML = `<a class="skip" href="#stories">Skip to briefing</a>
  <div class="page-shell">
    <header class="topbar"><a class="wordmark" href="#" aria-label="DeshPulse home"><span class="sun-mark" aria-hidden="true">✳</span><span>Desh<span class="pulse-word">Pulse</span></span></a><div class="edition"><span class="edition-dot"></span> INDIA · ENGLISH EDITION</div><a class="repo-link" href="https://github.com/praveendesk003-debug/deshpulse">Open source <span aria-hidden="true">↗</span></a></header>
    <main>
      <section class="intro"><div class="intro-art" aria-hidden="true"><span class="orbit orbit-one"></span><span class="orbit orbit-two"></span><span class="sun-core">D</span></div>
        <div class="intro-copy"><div class="eyebrow">THE COUNTRY, IN CONTEXT</div><h1>A wider view<br />of <em>India.</em></h1><p>Fresh public-interest headlines, with short English notes and a direct link to each publisher. The briefing refreshes every six hours.</p>
          <div class="intro-actions"><button id="refresh-button" class="primary-action" type="button">↻ &nbsp; Refresh latest news</button><label class="text-action file-action" for="briefing-file">Load a briefing file <span aria-hidden="true">↗</span></label><input id="briefing-file" type="file" accept="application/json,.json" /></div>
          <p class="privacy-note"><span aria-hidden="true">◉</span> News is ranked by your open profile. Check each publisher link for full context.</p>
        </div>
      </section>
      <section class="briefing" id="stories" aria-live="polite"><div class="briefing-head"><div><div class="eyebrow">LATEST PUBLIC STORIES</div><h2 id="brief-title">Checking public sources</h2><p class="brief-meta" id="brief-meta">Updates are collected every six hours.</p></div><div class="brief-count" id="brief-count">—</div></div>
        <div class="filters"><label class="search-box"><span aria-hidden="true">⌕</span><input id="search" type="search" placeholder="Search stories, sources, regions…" aria-label="Search briefing" /></label><label class="select-wrap"><span>Topic</span><select id="topic-filter" aria-label="Filter by topic"><option value="all">All topics</option></select></label><label class="select-wrap"><span>Region</span><select id="region-filter" aria-label="Filter by region"><option value="all">All India</option></select></label><button id="clear-filters" class="clear-action" type="button">Clear</button></div>
        <div id="message" class="message" role="status" hidden></div>
        <div id="story-list" class="story-grid"><div class="loading-card">Preparing the board…</div></div>
      </section>
      <section class="how"><div class="eyebrow">DESIGNED TO BE CLEAR</div><div class="how-grid"><div><span class="step-no">01</span><h3>Fresh throughout the day</h3><p>Public feeds are checked every six hours. Use Refresh latest news to load the newest published briefing.</p></div><div><span class="step-no">02</span><h3>Plain English at a glance</h3><p>Short source notes use everyday wording where possible and keep the original publisher one click away.</p></div><div><span class="step-no">03</span><h3>See how stories were picked</h3><p>Each story shows its topic, region, score, and the terms that matched the open profile.</p></div></div></section>
    </main>
    <footer><a class="wordmark footer-mark" href="#"><span class="sun-mark" aria-hidden="true">✳</span>Desh<span class="pulse-word">Pulse</span></a><span>GDELT coverage metadata · PIB releases · publisher links</span><a href="https://github.com/praveendesk003-debug/deshpulse">Code, profiles & contribution guide ↗</a></footer>
  </div>`;

const escapeHTML = (value: unknown): string => String(value ?? "").replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]!));
const safeLink = (value: string): string => { try { const url = new URL(value); return ["https:","http:"].includes(url.protocol) ? url.href : "#"; } catch { return "#"; } };
const list = document.querySelector<HTMLElement>("#story-list")!;
const message = document.querySelector<HTMLElement>("#message")!;

function setMessage(text: string) { message.textContent = text; message.hidden = !text; }
function dateLabel(value?: string | null, kind?: string): string {
  if (!value) return "Date not supplied";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Date not supplied";
  const prefix = kind === "indexed" ? "Indexed" : kind === "updated" ? "Updated" : "Published";
  return `${prefix} ${new Intl.DateTimeFormat("en-IN", {day:"numeric",month:"short",hour:"numeric",minute:"2-digit",timeZone:"Asia/Kolkata"}).format(date)}`;
}
function populateFilters(items: BriefItem[]) {
  const topics = [...new Set(items.map(item => item.topic).filter(Boolean))].sort();
  const regions = [...new Set(items.map(item => item.region).filter(Boolean))].sort();
  document.querySelector<HTMLSelectElement>("#topic-filter")!.innerHTML = `<option value="all">All topics</option>${topics.map(t=>`<option value="${escapeHTML(t)}">${escapeHTML(t)}</option>`).join("")}`;
  document.querySelector<HTMLSelectElement>("#region-filter")!.innerHTML = `<option value="all">All India</option>${regions.map(r=>`<option value="${escapeHTML(r)}">${escapeHTML(r)}</option>`).join("")}`;
}
function render() {
  if (!briefing) return;
  const q = query.toLowerCase();
  const items = briefing.items.filter(item => item.topic && (topicFilter === "all" || item.topic === topicFilter) && (regionFilter === "all" || item.region === regionFilter) && [item.title,item.summary,item.source,item.region,item.topic].join(" ").toLowerCase().includes(q)).sort((a,b)=>Number(b.score)-Number(a.score));
  document.querySelector("#brief-title")!.textContent = briefing.profile.name;
  document.querySelector("#brief-meta")!.textContent = `${briefing.window_hours}-hour window · ${dateLabel(briefing.generated_at, "updated")} India time · refreshes every 6 hours`;
  document.querySelector("#brief-count")!.innerHTML = `<strong>${items.length.toString().padStart(2,"0")}</strong><span>STORIES</span>`;
  if (!items.length) { list.innerHTML = `<div class="empty-card"><span class="empty-symbol">∅</span><h3>No stories in this view</h3><p>Clear a filter or try a different search.</p></div>`; return; }
  list.innerHTML = items.map((item,index) => {
    const score = Math.max(0,Math.min(100,Number(item.score)||0));
    const url = escapeHTML(safeLink(item.url));
    const title = escapeHTML(item.title);
    return `<article class="story-card"><div class="story-top"><span class="story-index">${String(index+1).padStart(2,"0")}</span><div class="story-tags"><span class="topic-tag">${escapeHTML(item.topic)}</span><span class="region-tag">${escapeHTML(item.region)}</span></div><div class="score"><strong>${score}</strong><span> / 100</span></div></div>
      <h3><a href="${url}" target="_blank" rel="noreferrer">${title} <span aria-hidden="true">↗</span></a></h3>
      <p class="summary"><span class="summary-label">${item.summary ? "SHORT SOURCE NOTE" : "QUICK CONTEXT"}</span>${escapeHTML(item.summary || "This is a publisher headline. Open the source for the full report.")}</p>
      <details><summary>Why this surfaced <span aria-hidden="true">＋</span></summary><ul>${item.reasons.map(reason=>`<li>${escapeHTML(reason)}</li>`).join("")}</ul>${item.also_reported_by?.length?`<p class="also-seen">Also seen in ${escapeHTML(item.also_reported_by.join(", "))}</p>`:""}</details>
      <div class="story-foot"><span class="publisher"><i></i>${escapeHTML(item.source)}</span><span>${escapeHTML(dateLabel(item.published_at, item.date_kind))}</span></div></article>`;
  }).join("");
}
function loadBriefing(raw: string) {
  const data = JSON.parse(raw) as Briefing;
  if (data.version !== 1 || data.language !== "en" || !data.profile?.name || !Array.isArray(data.items)) throw new Error("This is not a supported DeshPulse English briefing (version 1).");
  briefing = data;
  populateFilters(data.items);
  topicFilter = "all"; regionFilter = "all";
  document.querySelector<HTMLSelectElement>("#topic-filter")!.value = "all";
  document.querySelector<HTMLSelectElement>("#region-filter")!.value = "all";
  setMessage(""); render();
}

document.querySelector<HTMLInputElement>("#briefing-file")!.addEventListener("change", async event => {
  const file=(event.currentTarget as HTMLInputElement).files?.[0]; if(!file)return;
  try { loadBriefing(await file.text()); } catch(error) { setMessage(error instanceof Error?error.message:"Could not read that file."); }
});
async function refreshLatest() {
  const button = document.querySelector<HTMLButtonElement>("#refresh-button")!;
  button.disabled = true;
  button.textContent = "Checking for updates…";
  try {
    const response = await fetch(`./briefing.json?refresh=${Date.now()}`, {cache:"no-store"});
    if (!response.ok) throw new Error("The live briefing is not available yet. Try again shortly.");
    loadBriefing(await response.text());
  } catch (error) {
    setMessage(error instanceof Error ? error.message : "Could not load the latest news.");
    if (!briefing) {
      document.querySelector("#brief-title")!.textContent = "Waiting for the first update";
      document.querySelector("#brief-meta")!.textContent = "Public sources are checked every six hours.";
      document.querySelector("#brief-count")!.innerHTML = "<strong>00</strong><span>STORIES</span>";
      list.innerHTML = `<div class="empty-card"><span class="empty-symbol">◌</span><h3>The first briefing is still being prepared</h3><p>The automatic collector will publish current stories after the sources respond.</p></div>`;
    }
  } finally {
    button.disabled = false;
    button.innerHTML = "↻ &nbsp; Refresh latest news";
  }
}
document.querySelector<HTMLButtonElement>("#refresh-button")!.addEventListener("click", () => { void refreshLatest(); });
document.querySelector<HTMLInputElement>("#search")!.addEventListener("input",event=>{query=(event.currentTarget as HTMLInputElement).value;render();});
document.querySelector<HTMLSelectElement>("#topic-filter")!.addEventListener("change",event=>{topicFilter=(event.currentTarget as HTMLSelectElement).value;render();});
document.querySelector<HTMLSelectElement>("#region-filter")!.addEventListener("change",event=>{regionFilter=(event.currentTarget as HTMLSelectElement).value;render();});
document.querySelector<HTMLButtonElement>("#clear-filters")!.addEventListener("click",()=>{query="";topicFilter="all";regionFilter="all";document.querySelector<HTMLInputElement>("#search")!.value="";document.querySelector<HTMLSelectElement>("#topic-filter")!.value="all";document.querySelector<HTMLSelectElement>("#region-filter")!.value="all";render();});
void refreshLatest();
