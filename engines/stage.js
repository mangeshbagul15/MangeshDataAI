/* MangeshDataAI — ClayReel Studio Unified Progressive Stage Engine */
(function () {
  const project = window.__PROJECT__ || {};
  const palette = project.palette_tokens || {
    bg: "linear-gradient(165deg, #0D3344 0%, #146B78 52%, #24A982 100%)",
    sub_text: "#B9F4E5",
  };
  const logos = project.logos || {};
  const beats = project.beats || [];
  const totalDur = Math.max(parseFloat(project.target_duration || 10), 1);
  const karaokeStyle = project.karaoke_style || "pill";

  document.body.style.background = palette.bg;
  document.getElementById("headSub").style.color = palette.sub_text || "#E2F4FF";

  function esc(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function logoTile(brandKey, size = 92) {
    const key = String(brandKey || "").toLowerCase();
    const meta = logos[key];
    const tint = meta?.tint || "#FFFFFF";
    const inner = meta?.svg
      ? meta.svg
      : `<div class="monogram">${esc((key || "DE").slice(0, 3).toUpperCase())}</div>`;
    return `<div class="logo-tile" style="width:${size}px;height:${size}px;background:${tint}">${inner}</div>`;
  }

  function getBeatAt(t) {
    for (let i = 0; i < beats.length; i++) {
      const b = beats[i];
      if (t >= b.start && t < b.end) return { beat: b, index: i, progress: Math.min(1, (t - b.start) / Math.max(b.end - b.start, 0.1)) };
    }
    const last = beats[beats.length - 1] || { id: "b0", engine: "vertical_stack", start: 0, end: totalDur, spoken_text: "", data: {} };
    return { beat: last, index: Math.max(0, beats.length - 1), progress: 1 };
  }

  function renderKaraoke(t, beat) {
    const container = document.getElementById("karaoke");
    const text = beat.spoken_text || "";
    const words = text.split(/\s+/).filter(Boolean);
    if (!words.length) {
      container.innerHTML = "";
      return;
    }

    // Use real Edge-TTS word timings inside beat window when available
    let activeIdx = Math.floor(((t - (beat.start || 0)) / Math.max((beat.end || totalDur) - (beat.start || 0), 0.2)) * words.length);
    activeIdx = Math.max(0, Math.min(words.length - 1, activeIdx));

    const cls = karaokeStyle === "bounce" ? "k-bounce-active" : (karaokeStyle === "glow" ? "k-glow-active" : "k-pill-active");
    container.innerHTML = words
      .map((w, i) => `<span class="k-word ${i === activeIdx ? cls : ""}">${esc(w)}</span>`)
      .join("");
  }

  /* ---- ENGINE: VERTICAL STACK ---- */
  function renderVerticalStack(data, p) {
    const nodes = (data.nodes || []).slice(0, 4);
    const active = Math.min(nodes.length - 1, data.active_step ?? Math.floor(p * nodes.length));
    const pkt = data.packet || "12,400 rows/s";
    const items = nodes.map((n, i) => {
      const stateCls = i === active ? "clay-gold" : (i < active ? "clay-white" : "clay-dim");
      const badgeBg = i === active ? "background:#241D06;color:#FFE169" : (i < active ? "background:#1E9E75;color:#fff" : "background:rgba(0,0,0,0.22);color:#fff");
      const badgeTxt = i === active ? "● ACTIVE" : (i < active ? "✓ DONE" : "⏳ NEXT");
      const scale = i === active ? "transform:scale(1.04);" : "";
      const pipe = i < nodes.length - 1
        ? `<div style="position:relative;height:76px;display:flex;align-items:center;justify-content:center;">
             <div style="width:14px;height:100%;border-radius:99px;background:${i < active ? "linear-gradient(#7CF5D0,#FFE066)" : "rgba(255,255,255,0.26)"};"></div>
             ${i === Math.max(0, active - 1) ? `<div style="position:absolute;background:#fff;color:#152D47;font-family:Consolas,monospace;font-size:21px;font-weight:900;padding:8px 20px;border-radius:999px;box-shadow:0 10px 22px rgba(0,0,0,0.34);">${esc(pkt)}</div>` : ""}
           </div>`
        : "";
      return `
        <div class="clay-card ${stateCls}" style="width:860px;padding:28px 36px;display:flex;align-items:center;gap:24px;${scale}">
          ${logoTile(n.brand, 92)}
          <div style="flex:1;min-width:0;">
            <div style="font-size:35px;font-weight:900;">${esc(n.title)}</div>
            <div style="font-size:22px;font-weight:600;opacity:0.78;margin-top:4px;">${esc(n.desc || "")}</div>
          </div>
          <div style="padding:10px 22px;border-radius:999px;font-size:21px;font-weight:900;${badgeBg}">${badgeTxt}</div>
        </div>${pipe}`;
    }).join("");
    return `<div style="display:flex;flex-direction:column;align-items:center;">${items}</div>`;
  }

  /* ---- ENGINE: FORK-JOIN (LAMBDA / DUAL PATH) ---- */
  function renderForkJoin(data) {
    const b = data.brands || ["kafka", "flink", "spark", "snowflake", "redis"];
    return `
      <div style="position:relative;width:960px;height:1180px;">
        <svg viewBox="0 0 960 1180" style="position:absolute;inset:0;width:960px;height:1180px;">
          <path d="M480 260 C480 370, 225 320, 225 435" fill="none" stroke="#FFE066" stroke-width="14" stroke-linecap="round"/>
          <path d="M480 260 C480 370, 735 320, 735 435" fill="none" stroke="#7FC2FF" stroke-width="14" stroke-linecap="round" stroke-dasharray="22 14"/>
          <path d="M225 660 L225 730" fill="none" stroke="#FFE066" stroke-width="14"/>
          <path d="M735 660 L735 730" fill="none" stroke="#7FC2FF" stroke-width="14"/>
          <path d="M225 910 C225 995, 480 940, 480 1005" fill="none" stroke="#FFE066" stroke-width="14"/>
          <path d="M735 910 C735 995, 480 940, 480 1005" fill="none" stroke="#7FC2FF" stroke-width="14"/>
        </svg>
        <div class="clay-card clay-white" style="position:absolute;left:180px;top:35px;width:600px;padding:28px 34px;display:flex;align-items:center;gap:24px;">
          ${logoTile(b[1] || "kafka", 96)}
          <div><div style="font-size:34px;font-weight:900;">${esc((b[1] || "Kafka").toUpperCase())} Hub</div><div style="font-size:22px;opacity:0.76;">Real-time fan-out split</div></div>
        </div>
        <div class="clay-card clay-gold" style="position:absolute;left:20px;top:430px;width:410px;padding:26px;text-align:center;">
          <div style="font-size:19px;font-weight:900;opacity:0.72;">⚡ SPEED PATH</div>
          <div style="display:flex;justify-content:center;margin:12px 0;">${logoTile("flink", 82)}</div>
          <div style="font-size:30px;font-weight:900;">Flink Stream</div>
          <div style="font-size:20px;font-weight:700;">&lt; 100ms alerts</div>
        </div>
        <div class="clay-card clay-gold" style="position:absolute;left:50px;top:725px;width:350px;padding:22px;display:flex;align-items:center;justify-content:center;gap:16px;">
          ${logoTile("redis", 66)}
          <div style="text-align:left;"><div style="font-size:28px;font-weight:900;">Redis</div><div style="font-size:19px;font-weight:700;">4 ms cache</div></div>
        </div>
        <div class="clay-card clay-sky" style="position:absolute;left:530px;top:430px;width:410px;padding:26px;text-align:center;">
          <div style="font-size:19px;font-weight:900;opacity:0.72;">🧊 BATCH PATH</div>
          <div style="display:flex;justify-content:center;margin:12px 0;">${logoTile(b[2] || "spark", 82)}</div>
          <div style="font-size:30px;font-weight:900;">Spark Job</div>
          <div style="font-size:20px;font-weight:700;">Hourly aggregates</div>
        </div>
        <div class="clay-card clay-sky" style="position:absolute;left:560px;top:725px;width:350px;padding:22px;display:flex;align-items:center;justify-content:center;gap:16px;">
          ${logoTile(b[3] || "snowflake", 66)}
          <div style="text-align:left;"><div style="font-size:28px;font-weight:900;">Snowflake</div><div style="font-size:19px;font-weight:700;">History DWH</div></div>
        </div>
        <div class="clay-card clay-mint" style="position:absolute;left:210px;top:995px;width:540px;padding:26px;text-align:center;">
          <div style="font-size:32px;font-weight:900;">📊 Unified Dashboard</div>
          <div style="font-size:21px;font-weight:700;">Live + Historical merged ✓</div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: S-CURVE (ZIG-ZAG) ---- */
  function renderSCurve(data, p) {
    const nodes = (data.nodes || []).slice(0, 4);
    const active = Math.min(nodes.length - 1, data.active_step ?? Math.floor(p * nodes.length));
    const coords = [
      { left: 10, top: 40 },
      { left: 460, top: 315 },
      { left: 10, top: 605 },
      { left: 460, top: 895 },
    ];
    const cards = nodes.map((n, i) => {
      const cls = i === active ? "clay-gold" : (i < active ? "clay-mint" : "clay-dim");
      return `
        <div class="clay-card ${cls}" style="position:absolute;left:${coords[i].left}px;top:${coords[i].top}px;width:490px;padding:28px 30px;display:flex;align-items:center;gap:20px;">
          ${logoTile(n.brand, 82)}
          <div>
            <div style="font-size:18px;font-weight:900;opacity:0.68;">0${i + 1} • ${i === active ? "ACTIVE" : (i < active ? "DONE" : "NEXT")}</div>
            <div style="font-size:31px;font-weight:900;">${esc(n.title)}</div>
            <div style="font-size:20px;font-weight:600;opacity:0.82;">${esc(n.desc || "")}</div>
          </div>
        </div>`;
    }).join("");
    return `
      <div style="position:relative;width:960px;height:1180px;">
        <svg viewBox="0 0 960 1180" style="position:absolute;inset:0;width:960px;height:1180px;">
          <path d="M500 135 C760 135, 760 230, 710 315" fill="none" stroke="#7CF5D0" stroke-width="14" stroke-linecap="round"/>
          <path d="M460 415 C180 415, 180 520, 240 605" fill="none" stroke="#FFE066" stroke-width="14" stroke-linecap="round"/>
          <path d="M500 715 C760 715, 760 820, 710 895" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="12" stroke-dasharray="20 14"/>
        </svg>
        ${cards}
      </div>`;
  }

  /* ---- ENGINE: SQL TABLE SIM (FULL SCAN vs PARTITION PRUNING) ---- */
  function renderSqlTableSim(data, p) {
    const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const isPruned = data.mode === "pruned";
    const activeBlock = data.active_block || "Dec";
    const beamTop = 6 + (Math.sin(p * Math.PI * 2) * 0.5 + 0.5) * 78;

    const grid = months.map((m) => {
      if (!isPruned) {
        return `<div style="border-radius:20px;padding:34px 0;background:linear-gradient(145deg,#FF7A66,#D84330);font-size:32px;font-weight:900;box-shadow:inset 2px 3px 6px rgba(255,255,255,0.35);">${m}</div>`;
      }
      if (m === activeBlock) {
        return `<div style="border-radius:20px;padding:34px 0;background:linear-gradient(145deg,#5CE6BC,#1FA87E);color:#082D21;font-size:34px;font-weight:900;transform:scale(1.1);box-shadow:0 0 38px rgba(92,230,188,0.8);">${m} ✓</div>`;
      }
      return `<div style="border-radius:20px;padding:34px 0;background:rgba(255,255,255,0.1);color:rgba(255,255,255,0.34);font-size:28px;font-weight:700;text-decoration:line-through;">${m}</div>`;
    }).join("");

    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:28px;">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span style="font-size:34px;font-weight:900;color:${isPruned ? "#8CF5D3" : "#FFD0C7"};">
            ${isPruned ? "Partition Pruning ✅" : "Full Table Scan ❌"}
          </span>
          <span style="padding:10px 24px;border-radius:999px;font-size:26px;font-weight:900;background:${isPruned ? "#24A982" : "#E04836"};">
            ${esc(data.size || (isPruned ? "2 GB" : "100 GB"))}
          </span>
        </div>
        <div style="position:relative;background:rgba(22,18,38,0.78);padding:28px;border-radius:36px;border:3px solid ${isPruned ? "rgba(92,230,188,0.55)" : "rgba(255,107,82,0.55)"};box-shadow:0 26px 50px rgba(0,0,0,0.45);">
          <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:18px;text-align:center;">
            ${grid}
          </div>
          ${!isPruned ? `<div style="position:absolute;left:18px;right:18px;top:${beamTop}%;height:12px;border-radius:99px;background:#FFD84D;box-shadow:0 0 28px #FF5A42;"></div>` : ""}
        </div>
        <div style="display:flex;justify-content:space-between;background:rgba(0,0,0,0.34);padding:22px 34px;border-radius:26px;font-size:30px;font-weight:900;color:${isPruned ? "#8CF5D3" : "#FFC2B8"};">
          <span>${esc(data.stat_left || "")}</span>
          <span>${esc(data.stat_right || "")}</span>
        </div>
      </div>`;
  }

  /* ---- ENGINE: DATA TABLE ---- */
  function renderDataTable(data) {
    const headers = data.headers || ["id", "user", "amount"];
    const rows = data.rows || [];
    const cols = `grid-template-columns:repeat(${headers.length}, 1fr);`;
    const headHtml = `<div class="dtable-row" style="${cols}background:rgba(255,255,255,0.14);color:#BFD4FF;">${headers.map(h => `<span>${esc(h)}</span>`).join("")}</div>`;
    const bodyHtml = rows.map(r => {
      const cls = r.state === "bad" ? "row-bad" : (r.state === "good" ? "row-good" : "");
      return `<div class="dtable-row ${cls}" style="${cols}">${(r.cells || []).map(c => `<span>${esc(c)}</span>`).join("")}</div>`;
    }).join("");
    return `
      <div class="dtable">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
          <span style="font-size:34px;font-weight:900;color:#fff;">${esc(data.title || "table")}</span>
          <span style="font-size:24px;font-weight:900;padding:8px 20px;border-radius:999px;background:#FFD84D;color:#231D08;">${esc(data.status || "")}</span>
        </div>
        ${headHtml}${bodyHtml}
      </div>`;
  }

  /* ---- ENGINE: CODE (SQL / PYTHON) + INPUT/OUTPUT ---- */
  function renderCode(data, p) {
    const lines = data.lines || [];
    const active = data.active_line ?? Math.min(lines.length - 1, Math.floor(p * lines.length));
    const codeHtml = lines.map((ln, i) => `<div class="code-line ${i === active ? "active" : ""}">${esc(ln)}</div>`).join("");
    const inRows = (data.input_rows || []).map(r => `<div style="display:grid;grid-template-columns:repeat(${r.length},1fr);font-size:23px;font-weight:700;padding:8px 0;">${r.map(c => `<span>${esc(c)}</span>`).join("")}</div>`).join("");
    const outRows = (data.output_rows || []).map(r => `<div style="display:grid;grid-template-columns:repeat(${r.length},1fr);font-size:23px;font-weight:800;padding:8px 0;color:#8CF5D3;">${r.map(c => `<span>${esc(c)}</span>`).join("")}</div>`).join("");
    return `
      <div style="display:flex;flex-direction:column;align-items:center;gap:24px;">
        ${inRows ? `<div style="width:900px;background:rgba(20,17,34,0.82);border-radius:26px;padding:20px 30px;border:2px solid rgba(255,255,255,0.14);"><div style="font-size:22px;font-weight:900;color:#9EB8FF;margin-bottom:6px;">${esc(data.input_title || "INPUT")}</div>${inRows}</div>` : ""}
        <div class="code-card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;padding-bottom:12px;border-bottom:2px solid rgba(255,255,255,0.1);">
            <span style="font-size:24px;font-weight:900;color:#A494FF;">${esc(data.file || "query.sql")}</span>
            <span style="font-size:20px;font-weight:800;color:#7CF5D0;">● ACTIVE LINE</span>
          </div>
          ${codeHtml}
        </div>
        ${outRows ? `<div style="width:900px;background:rgba(15,60,47,0.9);border-radius:26px;padding:20px 30px;border:2px solid rgba(92,230,188,0.55);"><div style="font-size:22px;font-weight:900;color:#7CF5D0;margin-bottom:6px;">${esc(data.output_title || "OUTPUT")}</div>${outRows}</div>` : ""}
      </div>`;
  }

  /* ---- ENGINE: METRIC DUEL (BEFORE vs AFTER) ---- */
  function renderMetricDuel(data) {
    const lh = Math.max(80, Math.round(((data.left_pct ?? 90) / 100) * 440));
    const rh = Math.max(80, Math.round(((data.right_pct ?? 20) / 100) * 440));
    return `
      <div style="width:880px;display:flex;flex-direction:column;align-items:center;gap:48px;">
        <div class="clay-card clay-gold" style="padding:26px 56px;font-size:52px;font-weight:900;text-align:center;">
          ${esc(data.headline || "10× FASTER ⚡")}
        </div>
        <div style="display:flex;align-items:flex-end;justify-content:center;gap:90px;height:560px;width:100%;">
          <div style="display:flex;flex-direction:column;align-items:center;gap:16px;">
            <div style="font-size:44px;font-weight:900;color:#FFD0C7;">${esc(data.left_val || "₹500")}</div>
            <div class="clay-card" style="width:230px;height:${lh}px;background:linear-gradient(to top,#D84330,#FF8A70);display:flex;align-items:center;justify-content:center;font-size:28px;font-weight:900;">${esc(data.left_sub || "")}</div>
            <div style="font-size:30px;font-weight:800;">${esc(data.left_label || "Before")}</div>
          </div>
          <div style="display:flex;flex-direction:column;align-items:center;gap:16px;">
            <div style="font-size:44px;font-weight:900;color:#8CF5D3;">${esc(data.right_val || "₹10")}</div>
            <div class="clay-card clay-mint" style="width:230px;height:${rh}px;display:flex;align-items:center;justify-content:center;font-size:28px;font-weight:900;">${esc(data.right_sub || "")}</div>
            <div style="font-size:30px;font-weight:800;color:#8CF5D3;">${esc(data.right_label || "After ✓")}</div>
          </div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: PORTAL WALKTHROUGH (100% ORIGINAL REAL SITE SCREENSHOT) ---- */
  function renderPortalWalkthrough(data) {
    const imgSrc = data.image_data_url || (data.image_file ? `/assets/captures/${data.image_file}` : "");
    const urlLabel = data.url_label || "official site";
    const rx = data.ring_x ?? 29.5;
    const ry = data.ring_y ?? 80.5;
    const rw = data.ring_w ?? 41.5;
    const rh = data.ring_h ?? 8.6;
    const callout = data.callout || "↑ Yahan click karo!";
    return `
      <div style="width:940px;border-radius:44px;background:#1C1A26;padding:18px;box-shadow:0 34px 70px rgba(10,6,30,0.55),inset 3px 4px 10px rgba(255,255,255,0.22);">
        <div style="background:#F4F1F8;border-radius:28px 28px 14px 14px;padding:16px 24px;display:flex;align-items:center;gap:12px;margin-bottom:12px;">
          <span style="width:18px;height:18px;border-radius:50%;background:#FF6E59;display:inline-block;"></span>
          <span style="width:18px;height:18px;border-radius:50%;background:#FFD257;display:inline-block;"></span>
          <span style="width:18px;height:18px;border-radius:50%;background:#48D9A5;display:inline-block;"></span>
          <div style="margin-left:10px;flex:1;background:#fff;border-radius:14px;padding:9px 20px;color:#2B2640;font-size:24px;font-weight:700;">🔒 ${esc(urlLabel)}</div>
        </div>
        <div style="position:relative;width:100%;height:1060px;border-radius:18px 18px 30px 30px;overflow:hidden;background:#0F0D18;">
          ${imgSrc ? `<img src="${imgSrc}" style="width:104%;height:100%;object-fit:cover;object-position:left top;display:block;" />` : `<div style="height:100%;display:flex;align-items:center;justify-content:center;font-size:32px;color:#AAA4BD;">Upload real portal screenshot in Studio</div>`}
          ${data.show_guide !== false && imgSrc ? `
            <div style="position:absolute;left:${rx}%;top:${ry}%;width:${rw}%;height:${rh}%;border-radius:999px;border:8px solid #FFD84D;box-shadow:0 0 34px rgba(255,216,77,0.9);"></div>
            <div style="position:absolute;left:${rx + rw - 8}%;top:${ry + 3}%;font-size:66px;filter:drop-shadow(0 10px 14px rgba(0,0,0,0.6));">👆</div>
            <div style="position:absolute;left:${rx + rw / 2}%;top:${Math.min(91, ry + rh + 2)}%;transform:translateX(-50%);background:#FFD84D;color:#231D08;font-size:28px;font-weight:900;padding:12px 26px;border-radius:20px;white-space:nowrap;box-shadow:0 14px 28px rgba(0,0,0,0.4);">${esc(callout)}</div>
          ` : ""}
        </div>
      </div>`;
  }

  function renderBeat(beat, idx, p) {
    document.getElementById("topTag").textContent = `● ${(beat.data?.tag || beat.engine || "REEL").toUpperCase().replace(/_/g, " ")}`;
    document.getElementById("topStep").textContent = `STEP ${idx + 1} / ${beats.length || 1}`;
    document.getElementById("headTitle").textContent = project.title || "ClayReel Studio";
    document.getElementById("headSub").textContent = beat.label || project.subtitle || "";

    const canvas = document.getElementById("canvas");
    const d = beat.data || {};
    switch (beat.engine) {
      case "fork_join": canvas.innerHTML = renderForkJoin(d, p); break;
      case "s_curve": canvas.innerHTML = renderSCurve(d, p); break;
      case "sql_table_sim": canvas.innerHTML = renderSqlTableSim(d, p); break;
      case "data_table": canvas.innerHTML = renderDataTable(d, p); break;
      case "code_sql":
      case "code_python": canvas.innerHTML = renderCode(d, p); break;
      case "metric_duel": canvas.innerHTML = renderMetricDuel(d, p); break;
      case "portal_walkthrough": canvas.innerHTML = renderPortalWalkthrough(d, p); break;
      default: canvas.innerHTML = renderVerticalStack(d, p); break;
    }
  }

  window.seekToFrame = function (t) {
    const clamped = Math.max(0, Math.min(totalDur, Number(t) || 0));
    const pct = (clamped / totalDur) * 100;
    document.getElementById("progressFill").style.width = pct.toFixed(2) + "%";
    const { beat, index, progress } = getBeatAt(clamped);
    renderBeat(beat, index, progress);
    renderKaraoke(clamped, beat);
  };

  // Render frame 0 immediately
  window.seekToFrame(0);
})();
