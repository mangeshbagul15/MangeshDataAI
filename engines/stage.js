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

  /* Subtle living motion & 3D VFX helpers */
  function easeOutCubic(x) {
    const t = Math.max(0, Math.min(1, x));
    return 1 - Math.pow(1 - t, 3);
  }
  function easeOutBack(x) {
    const t = Math.max(0, Math.min(1, x));
    const c1 = 1.70158;
    const c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  }
  function detectSemanticMood(beat, progress) {
    const blob = `${beat?.title || ""} ${beat?.spoken_text || ""} ${JSON.stringify(beat?.data || {})}`.toLowerCase();
    const errHits = /(oom|429|500|502|503|blocked|fraud|crash|deadlock|error|fail|timeout|denied|breach|stale|leak|spaghetti)/i.test(blob);
    const okHits = /(200 ok|pass|commit|safe|pruned|clean|fast|verified|success|zero copy|o\(1\)|saved)/i.test(blob);
    if (errHits && progress >= 0.42 && progress <= 0.78) return "error";
    if (okHits && progress >= 0.55) return "success";
    return "flow";
  }
  function flowPacketSVG(p, color = "#5CE6BC", label = "") {
    const pct = Math.max(0, Math.min(1, p));
    const dashOffset = ((1 - pct) * 320).toFixed(1);
    const pkts = [0, -0.14, -0.28].map((off, idx) => {
      const q = (pct + off + 1) % 1;
      const cx = (24 + q * 892).toFixed(1);
      const r = idx === 0 ? 12 : idx === 1 ? 8 : 5.5;
      const op = idx === 0 ? 1 : idx === 1 ? 0.65 : 0.38;
      return `
        <circle cx="${cx}" cy="24" r="${r + 6}" fill="${color}" opacity="${(op * 0.25).toFixed(2)}"/>
        <circle cx="${cx}" cy="24" r="${r}" fill="${color}" opacity="${op}" filter="url(#fxGlow)"/>
        <circle cx="${cx}" cy="24" r="${(r * 0.42).toFixed(1)}" fill="#FFFFFF" opacity="${op}"/>`;
    }).join("");
    const leadX = (24 + pct * 892).toFixed(1);
    return `
      <svg viewBox="0 0 940 48" style="width:100%;height:48px;overflow:visible;display:block;">
        <defs>
          <filter id="fxGlow" x="-60%" y="-60%" width="220%" height="220%">
            <feGaussianBlur stdDeviation="5" result="b"/>
            <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
          </filter>
        </defs>
        <line x1="24" y1="24" x2="916" y2="24" stroke="rgba(255,255,255,0.14)" stroke-width="7" stroke-linecap="round"/>
        <line x1="24" y1="24" x2="916" y2="24" stroke="${color}" stroke-width="6" stroke-linecap="round"
              stroke-dasharray="26 20" stroke-dashoffset="${dashOffset}" opacity="0.78"/>
        ${pkts}
        ${label ? `<rect x="${(Number(leadX) - 28).toFixed(1)}" y="-4" width="56" height="19" rx="9" fill="${color}"/><text x="${leadX}" y="9" text-anchor="middle" fill="#071324" font-size="11" font-weight="900" font-family="Inter,sans-serif">${esc(label)}</text>` : ""}
      </svg>`;
  }
  function ensureVfxLayer() {
    let layer = document.getElementById("mangeshVfxLayer");
    if (!layer) {
      layer = document.createElement("div");
      layer.id = "mangeshVfxLayer";
      layer.style.cssText = "position:fixed;inset:0;pointer-events:none;z-index:1;overflow:hidden;transition:box-shadow 120ms linear;";
      const particles = Array.from({ length: 10 }, (_, i) => {
        const left = (8 + i * 9) % 96;
        const size = 4 + (i % 3) * 2.5;
        return `<div class="vfx-dot" data-i="${i}" style="position:absolute;left:${left}%;bottom:0;width:${size}px;height:${size}px;border-radius:50%;background:rgba(165,243,252,0.55);box-shadow:0 0 10px rgba(56,189,248,0.65);"></div>`;
      }).join("");
      layer.innerHTML = `<div id="vfxGrid" style="position:absolute;inset:-40px;opacity:0.035;background-image:linear-gradient(rgba(255,255,255,0.28) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,0.28) 1px,transparent 1px);background-size:64px 64px;transform:perspective(900px) rotateX(28deg);"></div>
        <div id="vfxParticles" style="position:absolute;inset:0;">${particles}</div>
        <div id="vfxSheen" style="display:none;opacity:0;"></div>
        <div id="vfxScanner" style="position:absolute;left:0;right:0;height:2px;background:linear-gradient(90deg,transparent,#5CE6BC,transparent);opacity:0.28;"></div>`;
      document.body.prepend(layer);
    }
    return layer;
  }
  function popStyle(p, delay = 0, span = 0.28) {
    const local = easeOutCubic((p - delay) / Math.max(span, 0.05));
    const y = Math.round((1 - local) * 44);
    const sc = (0.88 + 0.12 * local).toFixed(3);
    const op = Math.max(0, Math.min(1, local * 1.15)).toFixed(3);
    return `opacity:${op};transform:translateY(${y}px) scale(${sc});`;
  }
  // Pool of topic-matched 3D Clay / UI Widget / Brand SVGs so ZERO nodes fall back to dull text monograms!
  const rec3dPool = (Array.isArray(project.recommended_3d_assets) ? project.recommended_3d_assets : []).filter((k) => logos[k] && logos[k].svg);
  const allSvgKeys = Object.keys(logos).filter((k) => logos[k] && logos[k].svg);
  const clay3dFallbackKeys = rec3dPool.length ? rec3dPool : allSvgKeys.filter((k) => k.startsWith("clay_") || k.startsWith("s3d_") || k.startsWith("uiw_"));

  function _hashKey(str) {
    let h = 0;
    const s = String(str || "");
    for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
    return h;
  }

  function resolveBrand(n) {
    const title = String(n?.title || "").toLowerCase();
    const raw = String(n?.brand || "").toLowerCase();
    if (raw && logos[raw]) {
      // Override if title explicitly names a different cached official logo
      for (const k of allSvgKeys) {
        if (k.length >= 3 && !k.startsWith("s3d_") && !k.startsWith("uiw_") && title.includes(k) && k !== raw) return k;
      }
      return raw;
    }
    // 1) Try exact match inside official brand & clay base keys
    for (const k of allSvgKeys) {
      if (k.length >= 3 && !k.startsWith("s3d_") && !k.startsWith("uiw_") && title.includes(k)) return k;
    }
    // 2) Try token overlap across ALL 1,500 assets (including s3d_* and uiw_* 3D SVGs!)
    const tokens = (title + " " + raw).split(/[^a-z0-9]+/).filter((w) => w.length >= 3);
    if (tokens.length) {
      let bestK = "";
      let bestSc = 0;
      for (const k of allSvgKeys) {
        let sc = 0;
        for (const tk of tokens) {
          if (k.includes(tk)) sc += tk.length;
        }
        if (sc > bestSc) {
          bestSc = sc;
          bestK = k;
        }
      }
      if (bestK && bestSc >= 3) return bestK;
    }
    // 3) Topic-matched 3D Clay / UI Widget asset fallback (100% live 1,500 SVG pool!)
    if (clay3dFallbackKeys.length) {
      return clay3dFallbackKeys[_hashKey(title || raw || "de") % clay3dFallbackKeys.length];
    }
    return raw;
  }

  function logoTile(brandKey, size = 92) {
    let key = String(brandKey || "").toLowerCase();
    let meta = logos[key];
    // Auto-upgrade any unmatched key to a topic-matched 3D Clay / UI Widget SVG!
    if (!meta?.svg && clay3dFallbackKeys.length) {
      const autoKey = resolveBrand({ brand: key, title: key });
      if (logos[autoKey]?.svg) {
        key = autoKey;
        meta = logos[autoKey];
      } else {
        key = clay3dFallbackKeys[_hashKey(key || "clay") % clay3dFallbackKeys.length];
        meta = logos[key];
      }
    }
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

    // Use real Edge-TTS WordBoundary timings when available for 0.00s karaoke precision
    const allTimings = Array.isArray(project.words) && project.words.length
      ? project.words
      : (Array.isArray(project.word_timings) && project.word_timings.length ? project.word_timings : []);
    let activeIdx = -1;
    const _kMode = String(project.karaoke_lead_mode || "auto").toLowerCase();
    const _spd = Number(project.speed || 1.0);
    const _autoLead = (hasTimings) => {
      if (hasTimings) return 0.08;
      if (_spd <= 0.90) return 0.08;
      if (_spd <= 1.05) return 0.12;
      if (_spd <= 1.15) return 0.16;
      return 0.20;
    };
    const hasWordTs = allTimings.length > 0;
    const kLead = _kMode === "manual" ? Number(project.karaoke_offset ?? 0.12) : _autoLead(hasWordTs);
    const probeT = t + kLead;
    if (allTimings.length) {
      const bStart = Number(beat.start || 0) - 0.08;
      const bEnd = Number(beat.end || totalDur) + 0.08;
      const beatTimings = allTimings.filter((wt) => Number(wt.start) >= bStart && Number(wt.start) <= bEnd);
      if (beatTimings.length >= 2) {
        let localIdx = 0;
        for (let i = 0; i < beatTimings.length; i++) {
          if (probeT >= Number(beatTimings[i].start)) localIdx = i;
        }
        activeIdx = Math.round((localIdx / Math.max(1, beatTimings.length - 1)) * (words.length - 1));
      }
    }
    if (activeIdx < 0) {
      activeIdx = Math.floor(((probeT - (beat.start || 0)) / Math.max((beat.end || totalDur) - (beat.start || 0), 0.2)) * words.length);
    }
    activeIdx = Math.max(0, Math.min(words.length - 1, activeIdx));

    const kMap = {
      bounce: "k-bounce-active",
      glow: "k-glow-active",
      underline: "k-underline-active",
      gradient: "k-gradient-active",
      neon: "k-neon-active",
      mint: "k-mint-active",
      sticker: "k-sticker-active",
    };
    const cls = kMap[karaokeStyle] || "k-pill-active";
    // Show a punchy 4-word rolling chunk (Shorts/Reels style) instead of dumping the full sentence
    const CHUNK_SIZE = 4;
    const chunkStart = Math.floor(activeIdx / CHUNK_SIZE) * CHUNK_SIZE;
    const visibleWords = words.slice(chunkStart, chunkStart + CHUNK_SIZE);
    const _powerRe = /^(\d+%?|10x|zero|fast|faster|error|spike|alert|crash|fail|free|fix|save|sql|acid|kafka|snowflake|lakehouse|parquet|elt|etl)$/i;
    container.innerHTML = visibleWords
      .map((w, j) => {
        const realIdx = chunkStart + j;
        if (realIdx === activeIdx) {
          const cleanW = String(w || "").replace(/[^A-Za-z0-9%]/g, "");
          const boost = _powerRe.test(cleanW) ? ' style="transform:scale(1.16);box-shadow:0 0 28px rgba(250,204,21,0.68);"' : "";
          return `<span class="k-word ${cls}"${boost}>${esc(w)}</span>`;
        }
        return `<span class="k-word">${esc(w)}</span>`;
      })
      .join("");
  }

  /* ---- ENGINE: VERTICAL STACK (Progressive Active Step + Traveling Packet!) ---- */
  function renderVerticalStack(data, p) {
    const c = dynCtx(data);
    const rawNodes = (data.nodes || []).slice(0, 4);
    const nodes = rawNodes.length ? rawNodes : [
      { brand: "database", title: "1. Input Source", desc: c.title.slice(0, 28) },
      { brand: "server", title: "2. Core Step", desc: c.label },
      { brand: "zap", title: "3. Process & Check", desc: "Validate & transform" },
      { brand: "check", title: "4. Final Output", desc: "Clean & ready ✓" },
    ];
    // Animate active node progressively across the beat window
    const active = Math.min(nodes.length - 1, Math.floor(p * nodes.length * 0.999));
    const pkt = data.packet || c.label.slice(0, 18);
    const pktPct = Math.round(((p * nodes.length) % 1) * 76);
    const items = nodes.map((n, i) => {
      const stateCls = i === active ? "clay-gold" : (i < active ? "clay-white" : "clay-dim");
      const badgeBg = i === active ? "background:#241D06;color:#FFE169" : (i < active ? "background:#1E9E75;color:#fff" : "background:rgba(0,0,0,0.22);color:#fff");
      const badgeTxt = i === active ? "● ACTIVE" : (i < active ? "✓ DONE" : "⏳ NEXT");
      const scale = i === active ? 1.04 : 1.0;
      const entry = easeOutCubic((p - i * 0.08) / 0.28);
      const ty = Math.round((1 - entry) * 40);
      const op = Math.max(0.1, Math.min(1, entry * 1.2)).toFixed(3);
      const pipe = i < nodes.length - 1
        ? `<div style="position:relative;height:78px;display:flex;align-items:center;justify-content:center;">
             <div style="width:14px;height:100%;border-radius:99px;background:${i < active ? "linear-gradient(#7CF5D0,#FFE066)" : "rgba(255,255,255,0.26)"};"></div>
             ${i === active ? `<div style="position:absolute;top:${pktPct}%;background:#fff;color:#152D47;font-family:Consolas,monospace;font-size:21px;font-weight:900;padding:8px 22px;border-radius:999px;white-space:nowrap;box-shadow:0 10px 22px rgba(0,0,0,0.34);">${esc(pkt)}</div>` : ""}
           </div>`
        : "";
      return `
        <div class="clay-card ${stateCls}" style="width:860px;padding:28px 36px;display:flex;align-items:center;gap:24px;opacity:${op};transform:translateY(${ty}px) scale(${(scale * (0.9 + 0.1 * entry)).toFixed(3)});">
          ${logoTile(resolveBrand(n), 92)}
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

  /* ---- ENGINE: S-CURVE (ZIG-ZAG PROGRESSIVE) ---- */
  function renderSCurve(data, p) {
    const c = dynCtx(data);
    const rawNodes = (data.nodes || []).slice(0, 4);
    const nodes = rawNodes.length ? rawNodes : [
      { brand: "database", title: "1. Source", desc: c.title.slice(0, 24) },
      { brand: "layers", title: "2. Stage", desc: "Ingest & normalize" },
      { brand: "zap", title: "3. Transform", desc: c.label.slice(0, 24) },
      { brand: "check", title: "4. Output ✓", desc: "Verified result" },
    ];
    const active = Math.min(nodes.length - 1, Math.floor(p * nodes.length * 0.999));
    const coords = [
      { left: 10, top: 40 },
      { left: 460, top: 315 },
      { left: 10, top: 605 },
      { left: 460, top: 895 },
    ];
    const cards = nodes.map((n, i) => {
      const cls = i === active ? "clay-gold" : (i < active ? "clay-mint" : "clay-dim");
      return `
        <div class="clay-card ${cls}" style="position:absolute;left:${coords[i].left}px;top:${coords[i].top}px;width:490px;padding:28px 30px;display:flex;align-items:center;gap:20px;${popStyle(p, i * 0.08, 0.25)}">
          ${logoTile(resolveBrand(n), 82)}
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
            ${isPruned ? "Partition Pruning ✓" : "Full Table Scan ✕"}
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
    const rows = (data.rows && data.rows.length) ? data.rows : [
      { cells: ["101", "Amit", "₹500"], state: "ok" },
      { cells: ["101", "Amit", "₹500 dup"], state: "bad" },
      { cells: ["102", "Neha", "₹900 ✓"], state: "good" },
    ];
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
  /* ---- SYNTAX HIGHLIGHTER FOR PREMIUM CLAY IDE WINDOW (SQL & Python) ---- */
  function _highlightCode(rawLine, isPy) {
    const raw = String(rawLine ?? "");
    const escStr = esc(raw);
    const commentRe = isPy ? /^(.*?)(#.*)$/ : /^(.*?)(\-\-.*)$/;
    const cm = escStr.match(commentRe);
    let codePart = cm ? cm[1] : escStr;
    const commentPart = cm ? `<span style="color:#64748B;font-style:italic;">${cm[2]}</span>` : "";

    // Stash strings first so keywords inside quotes never get tinted
    const strs = [];
    codePart = codePart.replace(/('(?:[^'\\]|\\.)*'|&quot;(?:[^&]|&(?!quot;))*&quot;|"(?:[^"\\]|\\.)*")/g, (m) => {
      strs.push(`<span style="color:#7CF5D0;font-weight:700;">${m}</span>`);
      return `__STR_${strs.length - 1}__`;
    });

    // Numbers
    codePart = codePart.replace(/\b(\d+(?:\.\d+)?)\b/g, '<span style="color:#FF9E8A;font-weight:800;">$1</span>');

    // Keywords & Functions
    if (isPy) {
      codePart = codePart.replace(/\b(from|import|def|return|if|else|elif|for|in|with|as|True|False|None|try|except|async|await|lambda|class|and|or|not)\b/g, '<span style="color:#C4B5FD;font-weight:900;">$1</span>');
      codePart = codePart.replace(/\b([A-Za-z_][A-Za-z0-9_]*)(?=\s*\()/g, '<span style="color:#7DD3FC;font-weight:800;">$1</span>');
    } else {
      codePart = codePart.replace(/\b(SELECT|FROM|JOIN|LEFT|RIGHT|INNER|FULL|OUTER|CROSS|ON|WHERE|AND|OR|NOT|AS|GROUP|BY|ORDER|HAVING|LIMIT|OFFSET|DISTINCT|CASE|WHEN|THEN|ELSE|END|WITH|UNION|ALL|COPY|INTO|MERGE|USING|DELETE|INSERT|UPDATE|VALUES|SET|CREATE|TABLE|DATE|INTERVAL|ASC|DESC|OVER|PARTITION|NULL|TRUE|FALSE)\b/gi, (m) => `<span style="color:#7DD3FC;font-weight:900;">${m.toUpperCase()}</span>`);
      codePart = codePart.replace(/\b(ROW_NUMBER|DENSE_RANK|RANK|COUNT|SUM|AVG|MIN|MAX|COALESCE|DATEADD|DATEDIFF|LAG|LEAD|CONCAT|CAST|FORMAT)\b/gi, '<span style="color:#FFD84D;font-weight:900;">$1</span>');
    }

    // Restore strings
    codePart = codePart.replace(/__STR_(\d+)__/g, (_, idx) => strs[Number(idx)] || "");
    return codePart + commentPart;
  }

  function renderCode(data, p, engineName) {
    const isPy = engineName === "code_python";
    const lines = (data.lines && data.lines.length) ? data.lines : (
      isPy
        ? ['from pyspark.sql import functions as F', 'df = df.withColumn("salt", (F.rand()*4).cast("int"))', 'p1 = df.groupBy("user_id", "salt").sum("amt")', 'final = p1.groupBy("user_id").sum("sum(amt)")']
        : ['SELECT a.team AS team_a, b.team AS team_b,', "  DATE '2025-11-20' + (ROW_NUMBER()", '    OVER (ORDER BY a.team, b.team) - 1) * 2 AS dt', 'FROM teams a', 'JOIN teams b ON a.team < b.team', 'ORDER BY a.team, b.team;']
    );
    const fileName = data.file || (isPy ? "pipeline.py" : "query.sql");
    const langTag = isPy ? "PYTHON" : "SQL";
    const langIco = isPy ? "🐍" : "🗄";
    const active = Math.min(lines.length - 1, Math.floor(p * lines.length * 0.999));
    const isDone = p >= 0.85;

    const codeHtml = lines.map((ln, i) => {
      const isNow = i === active;
      const num = String(i + 1).padStart(2, "0");
      const bg = isNow
        ? "background:linear-gradient(90deg,rgba(255,216,77,0.22),rgba(255,216,77,0.06));border-left:6px solid #FFD84D;box-shadow:inset 0 0 18px rgba(255,216,77,0.12);"
        : "border-left:6px solid transparent;";
      const lineOp = i <= active ? "1" : "0.42";
      return `
        <div style="display:grid;grid-template-columns:56px 1fr;gap:14px;align-items:baseline;padding:10px 14px;border-radius:14px;${bg}opacity:${lineOp};${popStyle(p, i * 0.04, 0.22)}">
          <span style="font-size:20px;font-weight:800;color:${isNow ? "#FFD84D" : "#475569"};user-select:none;">${isNow ? "▸" : num}</span>
          <span style="font-size:24px;line-height:1.45;font-family:Consolas,'JetBrains Mono','Courier New',monospace;color:#F1F5F9;white-space:pre-wrap;word-break:break-word;">${_highlightCode(ln, isPy)}</span>
        </div>`;
    }).join("");

    const inRows = (data.input_rows || []).map(r => `<div style="display:grid;grid-template-columns:repeat(${r.length},1fr);font-size:21px;font-weight:700;padding:6px 0;color:#E2E8F0;">${r.map(c => `<span>${esc(c)}</span>`).join("")}</div>`).join("");
    const outRows = (data.output_rows || []).map(r => `<div style="display:grid;grid-template-columns:repeat(${r.length},1fr);font-size:22px;font-weight:800;padding:6px 0;color:#7CF5D0;">${r.map(c => `<span>${esc(c)}</span>`).join("")}</div>`).join("");
    const outLit = p >= 0.55;

    return `
      <div style="width:930px;display:flex;flex-direction:column;align-items:center;gap:20px;">
        ${inRows ? `<div class="clay-card" style="width:100%;background:linear-gradient(145deg,#1A2034,#111525);border-radius:24px;padding:16px 26px;border:2px solid rgba(255,255,255,0.12);"><div style="font-size:19px;font-weight:900;color:#9EB8FF;letter-spacing:0.6px;margin-bottom:4px;">📥 ${esc(data.input_title || "INPUT")}</div>${inRows}</div>` : ""}

        <div class="clay-card" style="width:100%;background:linear-gradient(155deg,#161B2E,#0C0F1B);border-radius:32px;border:2.5px solid rgba(164,148,255,0.38);overflow:hidden;box-shadow:0 28px 56px rgba(0,0,0,0.58),inset 2px 3px 8px rgba(255,255,255,0.14);">
          <!-- macOS 3-Dot Dark Clay IDE Titlebar -->
          <div style="background:linear-gradient(180deg,#232942,#1A1F34);padding:16px 24px;display:flex;align-items:center;justify-content:space-between;border-bottom:2px solid rgba(255,255,255,0.08);">
            <div style="display:flex;align-items:center;gap:10px;">
              <span style="width:16px;height:16px;border-radius:50%;background:#FF5F56;box-shadow:inset 1px 1px 3px rgba(255,255,255,0.5);display:inline-block;"></span>
              <span style="width:16px;height:16px;border-radius:50%;background:#FFBD2E;box-shadow:inset 1px 1px 3px rgba(255,255,255,0.5);display:inline-block;"></span>
              <span style="width:16px;height:16px;border-radius:50%;background:#27C93F;box-shadow:inset 1px 1px 3px rgba(255,255,255,0.5);display:inline-block;"></span>
              <span style="margin-left:14px;background:#101424;color:#C4B5FD;padding:6px 16px;border-radius:12px;font-size:20px;font-weight:800;font-family:Consolas,monospace;border:1px solid rgba(164,148,255,0.28);">${langIco} ${esc(fileName)}</span>
            </div>
            <div style="display:flex;align-items:center;gap:10px;">
              <span style="font-size:17px;font-weight:900;color:#94A3B8;background:rgba(255,255,255,0.06);padding:6px 12px;border-radius:999px;">${langTag}</span>
              <span style="font-size:17px;font-weight:900;padding:6px 14px;border-radius:999px;background:${isDone ? "#5CE6BC" : "rgba(255,216,77,0.18)"};color:${isDone ? "#05281C" : "#FFD84D"};border:1px solid ${isDone ? "#5CE6BC" : "rgba(255,216,77,0.45)"};">${isDone ? "✓ COPIED" : "● RUNNING"}</span>
            </div>
          </div>
          <!-- Code Body -->
          <div style="padding:20px 18px 24px 18px;display:flex;flex-direction:column;gap:4px;">
            ${codeHtml}
          </div>
        </div>

        ${outRows ? `<div class="clay-card" style="width:100%;background:${outLit ? "linear-gradient(145deg,#0E3A2F,#08251E)" : "rgba(15,45,37,0.55)"};border-radius:24px;padding:16px 26px;border:2.5px solid ${outLit ? "#5CE6BC" : "rgba(92,230,188,0.25)"};box-shadow:${outLit ? "0 0 28px rgba(92,230,188,0.28)" : "none"};opacity:${outLit ? 1 : 0.45};"><div style="font-size:19px;font-weight:900;color:#7CF5D0;letter-spacing:0.6px;margin-bottom:4px;">📤 ${esc(data.output_title || "OUTPUT")}</div>${outRows}</div>` : ""}
      </div>`;
  }

  /* ---- ENGINE: METRIC DUEL (ANIMATED GROWING BARS — ZERO OVERFLOW) ---- */
  function renderMetricDuel(data, p) {
    const grow = easeOutCubic(p / 0.55);
    const lMin = data.left_sub ? 108 : 56;
    const rMin = data.right_sub ? 108 : 56;
    const lh = Math.max(lMin, Math.round((((data.left_pct ?? 85) / 100) * 400) * grow));
    const rh = Math.max(rMin, Math.round((((data.right_pct ?? 35) / 100) * 400) * grow));
    return `
      <div style="width:880px;display:flex;flex-direction:column;align-items:center;gap:42px;">
        <div class="clay-card clay-gold" style="padding:24px 52px;font-size:48px;font-weight:900;text-align:center;${popStyle(p, 0, 0.3)}">
          ${esc(data.headline || data.title || "10× FASTER")}
        </div>
        <div style="display:flex;align-items:flex-end;justify-content:center;gap:80px;height:520px;width:100%;">
          <div style="display:flex;flex-direction:column;align-items:center;gap:16px;">
            <div style="font-size:42px;font-weight:900;color:#FFD0C7;text-align:center;">${esc(data.left_val || "Before")}</div>
            <div class="clay-card" style="width:260px;height:${lh}px;padding:12px 16px;text-align:center;line-height:1.25;background:linear-gradient(to top,#D84330,#FF8A70);display:flex;align-items:center;justify-content:center;font-size:26px;font-weight:900;">${esc(data.left_sub || "")}</div>
            <div style="font-size:28px;font-weight:800;text-align:center;">${esc(data.left_label || "Before")}</div>
          </div>
          <div style="display:flex;flex-direction:column;align-items:center;gap:16px;">
            <div style="font-size:42px;font-weight:900;color:#8CF5D3;text-align:center;">${esc(data.right_val || "After")}</div>
            <div class="clay-card clay-mint" style="width:260px;height:${rh}px;padding:12px 16px;text-align:center;line-height:1.25;display:flex;align-items:center;justify-content:center;font-size:26px;font-weight:900;">${esc(data.right_sub || "")}</div>
            <div style="font-size:28px;font-weight:800;color:#8CF5D3;text-align:center;">${esc(data.right_label || "After ✓")}</div>
          </div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: ANIMATED PORTAL WALKTHROUGH (SMOOTH SCROLL + ZOOM + GLOW RING + GLIDING CURSOR) ---- */
  function renderPortalWalkthrough(data, p = 0.5) {
    const imgSrc = data.image_data_url || (data.image_file ? `/assets/captures/${data.image_file}` : "");
    const urlLabel = data.url_label || "official.site/docs";

    // Optional multi-step walkthrough sequence
    const steps = Array.isArray(data.steps) && data.steps.length ? data.steps : [
      {
        x: data.ring_x ?? 22,
        y: data.ring_y ?? 58,
        w: data.ring_w ?? 56,
        h: data.ring_h ?? 11,
        callout: data.callout || "↑ Yahan click karo!",
        scroll: data.scroll_pct ?? 28,
      },
    ];
    const sIdx = Math.min(steps.length - 1, Math.floor(p * steps.length * 0.999));
    const localP = Math.max(0, Math.min(1, (p * steps.length) - sIdx));
    const st = steps[sIdx];

    const rx = st.x ?? 22;
    const ry = st.y ?? 58;
    const rw = st.w ?? 56;
    const rh = st.h ?? 11;
    const callout = st.callout || "↑ Yahan click karo!";

    // Smooth scroll + gentle Ken Burns zoom toward active target
    const scrollMax = Number(data.scroll_pan === false ? 0 : (st.scroll ?? 24));
    const easeScroll = easeOutCubic(Math.min(1, localP / 0.65));
    const scrollY = (scrollMax * easeScroll).toFixed(2);
    const zoomPhase = easeOutCubic(Math.max(0, (localP - 0.18) / 0.55));
    const zoomScale = (1 + (data.zoom !== false ? 0.14 : 0) * zoomPhase).toFixed(3);

    // Gliding cursor easing from bottom-right to target ring + tap bounce
    const moveT = easeOutCubic(Math.min(1, localP / 0.55));
    const startX = 82, startY = 88;
    const targetX = rx + rw * 0.62;
    const targetY = ry + rh * 0.45;
    const curX = (startX + (targetX - startX) * moveT).toFixed(2);
    const curY = (startY + (targetY - startY) * moveT).toFixed(2);
    const tapBounce = localP > 0.55 ? (1 - Math.abs(Math.sin((localP - 0.55) * 14)) * 0.18).toFixed(3) : "1.000";

    // Pulsing glow ring
    const ringOp = easeOutCubic(Math.min(1, (localP - 0.25) / 0.25)).toFixed(3);
    const ringPulse = (1 + Math.sin(localP * Math.PI * 6) * 0.045).toFixed(3);

    return `
      <div style="width:940px;border-radius:44px;background:linear-gradient(155deg,#272336,#171522);padding:18px;box-shadow:0 36px 76px rgba(6,4,22,0.62),inset 3px 4px 10px rgba(255,255,255,0.2);">
        <div style="background:#F4F1F8;border-radius:28px 28px 14px 14px;padding:15px 22px;display:flex;align-items:center;gap:12px;margin-bottom:12px;">
          <span style="width:17px;height:17px;border-radius:50%;background:#FF6E59;display:inline-block;"></span>
          <span style="width:17px;height:17px;border-radius:50%;background:#FFD257;display:inline-block;"></span>
          <span style="width:17px;height:17px;border-radius:50%;background:#48D9A5;display:inline-block;"></span>
          <div style="margin-left:8px;flex:1;background:#fff;border-radius:14px;padding:8px 18px;color:#2B2640;font-size:23px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">🔒 ${esc(urlLabel)}</div>
          <div style="background:#1F1B2E;color:#5CE6BC;font-size:18px;font-weight:900;padding:8px 14px;border-radius:999px;white-space:nowrap;">● WALK ${sIdx + 1}/${steps.length}</div>
        </div>
        <div style="position:relative;width:100%;height:1050px;border-radius:18px 18px 30px 30px;overflow:hidden;background:#0F0D18;">
          ${imgSrc
            ? `<div style="width:100%;height:100%;transform-origin:${targetX.toFixed(1)}% ${targetY.toFixed(1)}%;transform:scale(${zoomScale});">
                 <img src="${imgSrc}" style="width:100%;min-height:140%;object-fit:cover;object-position:left top;display:block;transform:translateY(-${scrollY}%);" />
               </div>`
            : `<div style="height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:20px;padding:50px;text-align:center;">
                 <div style="font-size:90px;">🌐</div>
                 <div style="font-size:36px;font-weight:900;color:#fff;">Animated Portal Walkthrough</div>
                 <div style="font-size:26px;color:#AAA4BD;max-width:650px;">Capture any public official URL or upload a screenshot in the left Asset panel to animate smooth scroll + zoom + Clay highlight ring!</div>
               </div>`}
          ${data.show_guide !== false ? `
            <div style="position:absolute;left:${rx}%;top:${ry}%;width:${rw}%;height:${rh}%;border-radius:999px;border:8px solid #FFD84D;box-shadow:0 0 38px rgba(255,216,77,0.95),inset 0 0 18px rgba(255,216,77,0.35);opacity:${ringOp};transform:scale(${ringPulse});pointer-events:none;"></div>
            <div style="position:absolute;left:${curX}%;top:${curY}%;font-size:70px;filter:drop-shadow(0 12px 18px rgba(0,0,0,0.65));transform:scale(${tapBounce});pointer-events:none;">👆</div>
            <div style="position:absolute;left:${Math.max(18, Math.min(82, rx + rw / 2))}%;top:${Math.min(90, ry + rh + 2.5)}%;transform:translateX(-50%) scale(${ringPulse});background:linear-gradient(145deg,#FFE472,#F5B824);color:#231D08;font-size:27px;font-weight:900;padding:12px 26px;border-radius:20px;white-space:nowrap;opacity:${ringOp};box-shadow:0 16px 32px rgba(0,0,0,0.48);">${esc(callout)}</div>
          ` : ""}
        </div>
      </div>`;
  }

  /* ---- ENGINE: SEQUENCE DIAGRAM (SYSTEM DESIGN) ---- */
  function renderSequence(data, p) {
    const actors = (data.actors || ["App", "API", "Redis"]).slice(0, 3);
    const messages = data.messages || [
      { from: 0, to: 1, text: "1. GET /user/42", badge: "REQ", state: "normal" },
      { from: 1, to: 2, text: "2. Lookup key", badge: "CHECK", state: "normal" },
      { from: 2, to: 1, text: "← HIT (4ms!)", badge: "⚡ FAST", state: "hit" },
      { from: 1, to: 0, text: "← 200 JSON (12ms)", badge: "✓ OK", state: "ok" },
    ];
    const visibleCount = Math.max(1, Math.min(messages.length, data.visible_steps ?? Math.ceil(p * (messages.length + 0.2))));
    const actorColors = ["#FF8E72", "#A494FF", "#56E0B5"];
    const actorText = ["#FFFFFF", "#FFFFFF", "#0A2B21"];
    const header = actors.map((a, i) =>
      `<div class="clay-card" style="padding:20px 10px;text-align:center;font-size:30px;font-weight:900;background:${actorColors[i % 3]};color:${actorText[i % 3]};border-radius:24px;">${esc(a)}</div>`
    ).join("");
    const rows = messages.slice(0, visibleCount).map((m) => {
      const bg = m.state === "hit" ? "#FFD84D" : (m.state === "ok" ? "#5CE6BC" : "rgba(255,255,255,0.14)");
      const fg = m.state === "hit" ? "#231D08" : (m.state === "ok" ? "#092B20" : "#FFFFFF");
      const padL = m.from === 1 || m.to === 2 ? "margin-left:140px;" : "";
      const padR = m.to === 0 && m.from === 1 ? "margin-right:100px;" : "";
      return `
        <div class="clay-card" style="${padL}${padR}padding:24px 30px;border-radius:24px;background:${bg};color:${fg};display:flex;align-items:center;justify-content:space-between;font-size:28px;font-weight:900;">
          <span>${esc(m.text)}</span>
          <span style="font-size:22px;padding:6px 18px;border-radius:999px;background:rgba(0,0,0,0.14);">${esc(m.badge || "")}</span>
        </div>`;
    }).join("");
    return `
      <div style="width:910px;background:rgba(20,17,34,0.78);border-radius:36px;padding:36px;border:2px solid rgba(255,255,255,0.14);display:flex;flex-direction:column;gap:34px;box-shadow:0 26px 50px rgba(0,0,0,0.45);">
        <div style="display:grid;grid-template-columns:repeat(${actors.length},1fr);gap:24px;">${header}</div>
        <div style="display:flex;flex-direction:column;gap:26px;">${rows}</div>
        <div style="text-align:center;font-size:25px;font-weight:800;color:#8CF5D3;">${esc(data.footer || "DB load skipped — 0 SQL queries!")}</div>
      </div>`;
  }

  /* ---- ENGINE: ER / STAR SCHEMA ---- */
  function renderErSchema(data) {
    const fact = data.fact || { name: "fact_orders", cols: "FK user_id • FK prod_id\nFK date_id • amount" };
    const dims = data.dims || [
      { name: "dim_user", cols: "PK user_id • city", color: "#5B47C7" },
      { name: "dim_product", cols: "PK prod_id • category", color: "#1A8A64" },
      { name: "dim_date", cols: "PK date_id • month", color: "#D9502F" },
    ];
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:24px;">
        <div class="clay-card clay-white" style="width:520px;padding:30px 34px;text-align:center;">
          <div style="font-size:32px;font-weight:900;color:${dims[0]?.color || "#5B47C7"};">${esc(dims[0]?.name || "dim_user")}</div>
          <div style="font-family:Consolas,monospace;font-size:23px;font-weight:700;color:#4E4960;margin-top:8px;">${esc(dims[0]?.cols || "")}</div>
        </div>
        <div style="font-size:28px;font-weight:900;color:#FFD84D;">│ 1 : N (PK → FK)</div>
        <div class="clay-card clay-gold" style="width:700px;padding:38px 40px;text-align:center;transform:scale(1.04);">
          <div style="font-size:40px;font-weight:900;">⭐ ${esc(fact.name)}</div>
          <div style="font-family:Consolas,monospace;font-size:25px;font-weight:800;margin-top:12px;white-space:pre-line;line-height:1.5;">${esc(fact.cols)}</div>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:34px;width:100%;margin-top:6px;">
          ${dims.slice(1, 3).map((d) => `
            <div style="display:flex;flex-direction:column;align-items:center;gap:14px;">
              <div style="font-size:24px;font-weight:900;color:#FFD84D;">1 : N ↓</div>
              <div class="clay-card clay-white" style="width:100%;padding:28px 22px;text-align:center;">
                <div style="font-size:30px;font-weight:900;color:${d.color || "#1A8A64"};">${esc(d.name)}</div>
                <div style="font-family:Consolas,monospace;font-size:21px;font-weight:700;color:#4E4960;margin-top:8px;">${esc(d.cols)}</div>
              </div>
            </div>`).join("")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: AIRFLOW / DBT DAG GRAPH ---- */
  function renderDagGraph(data) {
    const tasks = data.tasks || {
      top: "extract_api",
      mid_left: { name: "clean_users", state: "ok" },
      mid_right: { name: "join_orders", state: "retry" },
      bottom: "load_gold_dwh",
    };
    const stColor = (st) => st === "ok" ? "clay-mint" : (st === "retry" ? "clay-gold" : "clay-dim");
    const stIcon = (st) => st === "ok" ? "✓" : (st === "retry" ? "↻" : "⏳");
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:26px;">
        <div class="clay-card clay-mint" style="width:620px;padding:30px;text-align:center;font-size:34px;font-weight:900;">
          ✓ ${esc(tasks.top)}
        </div>
        <div style="font-size:40px;font-weight:900;color:#8CF5D3;">↓</div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:36px;width:100%;">
          <div class="clay-card ${stColor(tasks.mid_left.state)}" style="padding:34px 20px;text-align:center;font-size:30px;font-weight:900;">
            ${stIcon(tasks.mid_left.state)} ${esc(tasks.mid_left.name)}
          </div>
          <div class="clay-card ${stColor(tasks.mid_right.state)}" style="padding:34px 20px;text-align:center;font-size:30px;font-weight:900;">
            ${stIcon(tasks.mid_right.state)} ${esc(tasks.mid_right.name)}
          </div>
        </div>
        <div style="font-size:40px;font-weight:900;color:#FFD84D;">↓</div>
        <div class="clay-card clay-dim" style="width:620px;padding:30px;text-align:center;font-size:34px;font-weight:800;">
          ⏳ ${esc(tasks.bottom)}
        </div>
        <div style="padding:14px 32px;border-radius:999px;background:rgba(0,0,0,0.34);font-size:26px;font-weight:800;color:#FFE28A;">
          ${esc(data.note || "Auto-retry #1 running...")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: STATE MACHINE / LIFECYCLE ---- */
  function renderStateMachine(data) {
    const s = data.states || ["PENDING", "PAID", "SHIPPED", "REFUND"];
    const e = data.events || ["payment_ok", "dispatch", "timeout"];
    return `
      <div style="width:880px;display:flex;flex-direction:column;align-items:center;gap:26px;">
        <div class="clay-card clay-dim" style="width:540px;padding:28px;border-radius:999px;text-align:center;font-size:34px;font-weight:800;">
          ${esc(s[0])}
        </div>
        <div style="font-size:28px;font-weight:900;color:#FFD84D;">↓ ${esc(e[0])}</div>
        <div class="clay-card clay-gold" style="width:640px;padding:36px;border-radius:999px;text-align:center;font-size:42px;font-weight:900;transform:scale(1.06);">
          ● ${esc(s[1])} (ACTIVE)
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:42px;width:100%;margin-top:12px;">
          <div style="display:flex;flex-direction:column;align-items:center;gap:16px;">
            <div style="font-size:26px;font-weight:900;color:#8CF5D3;">${esc(e[1])} ↓</div>
            <div class="clay-card clay-mint" style="width:100%;padding:32px;border-radius:999px;text-align:center;font-size:34px;font-weight:900;">${esc(s[2])}</div>
          </div>
          <div style="display:flex;flex-direction:column;align-items:center;gap:16px;">
            <div style="font-size:26px;font-weight:900;color:#FFB8AB;">${esc(e[2])} ↓</div>
            <div class="clay-card" style="width:100%;padding:32px;border-radius:999px;text-align:center;font-size:34px;font-weight:900;background:linear-gradient(145deg,#FF7E66,#D94330);color:#fff;">${esc(s[3])}</div>
          </div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: QUERY EXECUTION PLAN (BOTTOM-UP) ---- */
  function renderQueryPlan(data, p) {
    const steps = data.steps || [
      { op: "Aggregate (SUM)", rows: "12 rows", cost: "0.01s", state: "ok" },
      { op: "Hash Join", rows: "42K rows", cost: "0.4s", state: "active" },
      { op: "Filter (status='PAID')", rows: "200K rows", cost: "0.8s", state: "done" },
      { op: "Seq Scan (orders)", rows: "10M rows", cost: "11.2s", state: "bad" },
    ];
    const items = steps.map((st, i) => {
      const cls = st.state === "active" ? "clay-gold" : (st.state === "ok" ? "clay-mint" : (st.state === "bad" ? "" : "clay-white"));
      const extra = st.state === "bad" ? "background:linear-gradient(145deg,#FF836B,#D6402E);color:#fff;" : "";
      const w = 520 + i * 115;
      return `
        <div class="clay-card ${cls}" style="width:${Math.min(900, w)}px;padding:26px 34px;display:flex;justify-content:space-between;align-items:center;${extra}">
          <span style="font-size:30px;font-weight:900;">${esc(st.op)}</span>
          <span style="font-family:Consolas,monospace;font-size:24px;font-weight:900;padding:8px 18px;border-radius:999px;background:rgba(0,0,0,0.16);">${esc(st.rows)}</span>
        </div>
        ${i < steps.length - 1 ? `<div style="font-size:32px;font-weight:900;color:#FFD84D;">↑</div>` : ""}`;
    }).join("");
    return `<div style="display:flex;flex-direction:column;align-items:center;gap:12px;">${items}</div>`;
  }

  /* ---- ENGINE: CLUSTER SHARDS / DATA SKEW (ANIMATED BARS) ---- */
  function renderClusterShards(data, p) {
    const grow = easeOutCubic(p / 0.55);
    const workers = data.workers || [
      { name: "Worker 1", load: 22, status: "ok" },
      { name: "Worker 2", load: 96, status: "skew" },
      { name: "Worker 3", load: 18, status: "ok" },
      { name: "Worker 4", load: 20, status: "ok" },
    ];
    const rows = workers.map((w, i) => {
      const isSkew = w.status === "skew" || w.load > 75;
      const barBg = isSkew ? "linear-gradient(90deg,#FF7A66,#E03B28)" : "linear-gradient(90deg,#5CE6BC,#24A982)";
      const curLoad = Math.round(w.load * grow);
      return `
        <div class="clay-card clay-white" style="width:880px;padding:26px 32px;display:flex;flex-direction:column;gap:14px;${popStyle(p, i * 0.08, 0.25)}">
          <div style="display:flex;justify-content:space-between;font-size:28px;font-weight:900;">
            <span>${esc(w.name)}</span>
            <span style="color:${isSkew ? "#D63826" : "#168F68"};">${curLoad}% ${isSkew ? "🔥 SKEW!" : "✓"}</span>
          </div>
          <div style="height:34px;border-radius:999px;background:#E2E8EE;overflow:hidden;box-shadow:inset 2px 3px 6px rgba(0,0,0,0.16);">
            <div style="width:${curLoad}%;height:100%;border-radius:999px;background:${barBg};"></div>
          </div>
        </div>`;
    }).join("");
    return `<div style="display:flex;flex-direction:column;gap:24px;">${rows}</div>`;
  }

  /* ---- ENGINE: MEDALLION STACK (PROGRESSIVE BRONZE -> SILVER -> GOLD) ---- */
  function renderMedallionStack(data, p) {
    const layers = Array.isArray(data.layers) && data.layers.length ? data.layers : [
      { title: "🥇 GOLD LAYER", sub: "BI-Ready Aggregates & KPIs", bg: "linear-gradient(145deg,#FFE472,#F5B824)", fg: "#241D06" },
      { title: "🥈 SILVER LAYER", sub: "Cleaned, Typed & Deduped", bg: "linear-gradient(145deg,#FFFFFF,#DCE4EE)", fg: "#1E2638" },
      { title: "🥉 BRONZE LAYER", sub: "Raw Immutable Ingestion", bg: "linear-gradient(145deg,#F0B086,#C97A4B)", fg: "#FFFFFF" },
    ];
    const active = Number.isInteger(data.active_layer) ? data.active_layer : Math.min(layers.length - 1, Math.floor(p * layers.length * 0.999));
    return `
      <div style="width:880px;display:flex;flex-direction:column;gap:34px;">
        ${layers.map((l, idx) => {
          const isAct = (layers.length - 1 - idx) === active;
          const sc = isAct ? "transform:scale(1.06);box-shadow:0 0 56px rgba(255,216,77,0.55),0 26px 50px rgba(0,0,0,0.42);" : "opacity:0.84;";
          return `
            <div class="clay-card" style="padding:44px 46px;background:${l.bg || "linear-gradient(145deg,#FFFFFF,#DCE4EE)"};color:${l.fg || "#1E2638"};${sc}display:flex;justify-content:space-between;align-items:center;${popStyle(p, (layers.length - 1 - idx) * 0.08, 0.25)}">
              <div>
                <div style="font-size:40px;font-weight:900;">${esc(l.title || "")}</div>
                <div style="font-size:25px;font-weight:700;opacity:0.82;margin-top:8px;">${esc(l.sub || "")}</div>
              </div>
              <div style="font-size:24px;font-weight:900;padding:12px 24px;border-radius:999px;background:rgba(0,0,0,0.16);">${isAct ? "● ACTIVE" : esc(l.badge || "LAYER")}</div>
            </div>`;
        }).join("")}
      </div>`;
  }

  /* ---- ENGINE: FLOWCHART / DECISION TREE ---- */
  function renderFlowchart(data) {
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:28px;">
        <div class="clay-card clay-white" style="width:540px;padding:28px;text-align:center;font-size:32px;font-weight:900;">
          ${esc(data.start || "Incoming Request")}
        </div>
        <div style="font-size:36px;font-weight:900;color:#FFD84D;">↓</div>
        <div class="clay-card clay-gold" style="width:620px;padding:42px 34px;text-align:center;font-size:34px;font-weight:900;border-radius:42px;transform:scale(1.04);">
          ◆ ${esc(data.condition || "is_valid == True ?")}
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:40px;width:100%;margin-top:8px;">
          <div style="display:flex;flex-direction:column;align-items:center;gap:14px;">
            <div style="font-size:26px;font-weight:900;color:#8CF5D3;">TRUE ✓ ↓</div>
            <div class="clay-card clay-mint" style="width:100%;padding:32px 24px;text-align:center;font-size:29px;font-weight:900;">
              ${esc(data.yes || "Load Gold Table")}
            </div>
          </div>
          <div style="display:flex;flex-direction:column;align-items:center;gap:14px;">
            <div style="font-size:26px;font-weight:900;color:#FFB8AB;">FALSE ✕ ↓</div>
            <div class="clay-card" style="width:100%;padding:32px 24px;text-align:center;font-size:29px;font-weight:900;background:linear-gradient(145deg,#FF7E66,#D94330);color:#fff;">
              ${esc(data.no || "Dead Letter Queue")}
            </div>
          </div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: GIT BRANCH / CI-CD FLOW ---- */
  function renderGitFlow(data) {
    const checks = data.checks || [
      { name: "Lint & SQLFluff", ok: true },
      { name: "Unit Tests (24/24)", ok: true },
      { name: "dbt Build (Staging)", ok: true },
      { name: "Deploy Prod ✓", ok: true },
    ];
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:28px;">
        <div class="clay-card clay-white" style="padding:28px 34px;display:flex;align-items:center;gap:24px;">
          ${logoTile("github", 84)}
          <div>
            <div style="font-size:32px;font-weight:900;">${esc(data.branch || "feat/partition-fix → main")}</div>
            <div style="font-size:22px;font-weight:700;color:#524E66;">Pull Request #42 • CI/CD Checks</div>
          </div>
        </div>
        <div style="display:flex;flex-direction:column;gap:18px;">
          ${checks.map((c, i) => `
            <div class="clay-card ${i === checks.length - 1 ? "clay-gold" : "clay-mint"}" style="padding:24px 34px;display:flex;justify-content:space-between;align-items:center;font-size:30px;font-weight:900;">
              <span>${c.ok ? "✓" : "✕"} ${esc(c.name)}</span>
              <span style="font-size:22px;padding:8px 20px;border-radius:999px;background:rgba(0,0,0,0.14);">${i === checks.length - 1 ? "MERGED" : "PASS"}</span>
            </div>`).join("")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: TIMELINE / GANTT RACE ---- */
  function renderTimelineRace(data, p) {
    const prog = Math.max(0.25, Math.min(1, p * 1.25));
    const seqW = Math.round(92 * prog);
    const parW = Math.round(32 * prog);
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:36px;">
        <div class="clay-card clay-white" style="padding:34px;display:flex;flex-direction:column;gap:20px;">
          <div style="display:flex;justify-content:space-between;font-size:30px;font-weight:900;">
            <span>🐢 Sequential Jobs</span>
            <span style="color:#D84330;">${esc(data.seq_time || "12.0 sec")}</span>
          </div>
          <div style="height:56px;border-radius:999px;background:#E5E9EF;overflow:hidden;">
            <div style="width:${seqW}%;height:100%;border-radius:999px;background:linear-gradient(90deg,#FF8A70,#D84330);"></div>
          </div>
        </div>
        <div class="clay-card clay-gold" style="padding:34px;display:flex;flex-direction:column;gap:20px;">
          <div style="display:flex;justify-content:space-between;font-size:30px;font-weight:900;">
            <span>⚡ Parallel / Async</span>
            <span>${esc(data.par_time || "3.0 sec")}</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:10px;">
            <div style="height:26px;border-radius:999px;background:rgba(0,0,0,0.12);overflow:hidden;"><div style="width:${parW}%;height:100%;border-radius:999px;background:#1E9E75;"></div></div>
            <div style="height:26px;border-radius:999px;background:rgba(0,0,0,0.12);overflow:hidden;"><div style="width:${Math.min(100, parW + 8)}%;height:100%;border-radius:999px;background:#2E8EE6;"></div></div>
            <div style="height:26px;border-radius:999px;background:rgba(0,0,0,0.12);overflow:hidden;"><div style="width:${Math.max(18, parW - 4)}%;height:100%;border-radius:999px;background:#7662EC;"></div></div>
          </div>
        </div>
        <div style="text-align:center;font-size:38px;font-weight:900;color:#FFD84D;">
          ${esc(data.headline || "4× FASTER WITH PARALLELISM ⚡")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: LOAD BALANCER ---- */
  function renderLoadBalancer(data) {
    const nodes = data.nodes || [
      { name: "Node A", pct: 48, state: "ok" },
      { name: "Node B", pct: 0, state: "down" },
      { name: "Node C", pct: 52, state: "ok" },
    ];
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:34px;">
        <div class="clay-card clay-gold" style="width:660px;padding:30px;text-align:center;font-size:34px;font-weight:900;">
          ⚖️ Load Balancer • Auto-Route
        </div>
        <div style="font-size:36px;font-weight:900;color:#8CF5D3;">↙ &nbsp;&nbsp; ✕ &nbsp;&nbsp; ↘</div>
        <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:24px;width:100%;">
          ${nodes.map((n) => {
            const down = n.state === "down";
            const cls = down ? "" : "clay-mint";
            const style = down ? "background:linear-gradient(145deg,#FF7E66,#C93828);color:#fff;opacity:0.85;" : "";
            return `
              <div class="clay-card ${cls}" style="padding:34px 18px;text-align:center;${style}">
                <div style="font-size:30px;font-weight:900;">${esc(n.name)}</div>
                <div style="font-size:44px;font-weight:900;margin:14px 0;">${down ? "DOWN" : n.pct + "%"}</div>
                <div style="font-size:21px;font-weight:800;">${down ? "traffic skipped" : "healthy ✓"}</div>
              </div>`;
          }).join("")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: FAN-OUT (1 HUB → 4 CONSUMERS) ---- */
  function renderFanOut(data) {
    const c = dynCtx(data);
    const hub = data.hub || { brand: "zap", title: c.label.slice(0, 22), sub: `1 flow → 4 targets` };
    const targets = data.targets || [
      { brand: "database", title: "Target 1 • Store" },
      { brand: "shield", title: "Target 2 • Check" },
      { brand: "activity", title: "Target 3 • Metrics" },
      { brand: "check", title: "Target 4 • Serve" },
    ];
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:38px;">
        <div class="clay-card clay-gold" style="width:740px;padding:34px 40px;display:flex;align-items:center;gap:26px;">
          ${logoTile(hub.brand, 96)}
          <div>
            <div style="font-size:38px;font-weight:900;">${esc(hub.title)}</div>
            <div style="font-size:24px;font-weight:700;opacity:0.78;">${esc(hub.sub)}</div>
          </div>
        </div>
        <div style="font-size:38px;font-weight:900;color:#8CF5D3;">↙ &nbsp;&nbsp; ↓ &nbsp;&nbsp; ↓ &nbsp;&nbsp; ↘</div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:28px;width:100%;">
          ${targets.slice(0, 4).map((t) => `
            <div class="clay-card clay-white" style="padding:30px 26px;display:flex;align-items:center;gap:20px;">
              ${logoTile(t.brand, 76)}
              <div style="font-size:28px;font-weight:900;">${esc(t.title)}</div>
            </div>`).join("")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: SWIMLANE ARCHITECTURE ---- */
  function renderSwimlane(data) {
    const c = dynCtx(data);
    const lanes = data.lanes || [
      { zone: "INPUT", item: c.title.slice(0, 24), brand: "database", state: "ok" },
      { zone: "PROCESS", item: c.label.slice(0, 24), brand: "zap", state: "active" },
      { zone: "VERIFY", item: "Quality & Guard Check", brand: "shield", state: "next" },
      { zone: "OUTPUT", item: "Final Ready Result ✓", brand: "check", state: "next" },
    ];
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:24px;">
        ${lanes.map((l) => {
          const cls = l.state === "active" ? "clay-gold" : (l.state === "ok" ? "clay-mint" : "clay-white");
          return `
            <div style="display:grid;grid-template-columns:210px 1fr;gap:18px;align-items:center;">
              <div style="padding:26px 16px;border-radius:26px;background:rgba(0,0,0,0.3);text-align:center;font-size:24px;font-weight:900;letter-spacing:1px;color:#FFD84D;">${esc(l.zone)}</div>
              <div class="clay-card ${cls}" style="padding:24px 30px;display:flex;align-items:center;gap:22px;">
                ${logoTile(l.brand, 76)}
                <span style="font-size:32px;font-weight:900;">${esc(l.item)}</span>
              </div>
            </div>`;
        }).join("")}
      </div>`;
  }

  /* ---- ENGINE: HORIZONTAL PAN (WIDE PIPELINE) ---- */
  function renderHorizontalPan(data, p) {
    const c = dynCtx(data);
    const nodes = data.nodes || [
      { brand: "database", title: "1. Input", desc: c.title.slice(0, 18) },
      { brand: "layers", title: "2. Process", desc: c.label.slice(0, 18) },
      { brand: "shield", title: "3. Verify", desc: "Checks pass" },
      { brand: "check", title: "4. Output", desc: "Ready ✓" },
    ];
    const shift = Math.round(p * 620);
    return `
      <div style="width:920px;height:600px;overflow:hidden;border-radius:40px;background:rgba(0,0,0,0.22);border:2px solid rgba(255,255,255,0.16);display:flex;align-items:center;">
        <div style="display:flex;align-items:center;gap:28px;padding:0 60px;transform:translateX(-${shift}px);">
          ${nodes.map((n, i) => `
            <div class="clay-card ${i === Math.min(nodes.length - 1, Math.floor(p * nodes.length)) ? "clay-gold" : "clay-white"}" style="width:360px;flex-shrink:0;padding:36px 28px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:14px;">
              ${logoTile(n.brand, 94)}
              <div style="font-size:34px;font-weight:900;">${esc(n.title)}</div>
              <div style="font-size:22px;font-weight:700;opacity:0.78;">${esc(n.desc)}</div>
            </div>
            ${i < nodes.length - 1 ? `<div style="font-size:48px;font-weight:900;color:#FFD84D;flex-shrink:0;">→</div>` : ""}
          `).join("")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: JSON TREE / API PAYLOAD ---- */
  function renderJsonTree(data) {
    const lines = data.lines || [
      '{',
      '  "event": "order_created",',
      '  "order_id": 9042,',
      '  "amount": 1499,',
      '  "status": "PAID"',
      '}',
    ];
    const active = data.active_line ?? 4;
    return `
      <div class="code-card" style="width:900px;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;padding-bottom:14px;border-bottom:2px solid rgba(255,255,255,0.12);">
          <span style="font-size:26px;font-weight:900;color:#7CF5D0;">{ } ${esc(data.title || "payload.json")}</span>
          <span style="font-size:20px;font-weight:800;color:#FFD84D;">200 OK</span>
        </div>
        ${lines.map((ln, i) => `<div class="code-line ${i === active ? "active" : ""}" style="font-size:32px;">${esc(ln)}</div>`).join("")}
      </div>`;
  }

  /* ---- ENGINE: TERMINAL ERROR → FIX ---- */
  function renderTerminalError(data) {
    const c = dynCtx(data);
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:30px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#3A161A,#240E12);border:3px solid #FF6B52;padding:34px;font-family:Consolas,monospace;color:#FFD0C7;">
          <div style="font-size:24px;font-weight:900;color:#FF7A66;margin-bottom:14px;">✕ ${esc(data.err_title || `ISSUE • ${c.label.slice(0, 26)}`)}</div>
          <div style="font-size:26px;line-height:1.55;">${esc(data.err_body || `Unoptimized step in: ${c.title}\nHigh latency, wasted compute or bad output`)}</div>
        </div>
        <div style="text-align:center;font-size:40px;font-weight:900;color:#7CF5D0;">↓ FIX</div>
        <div class="clay-card clay-mint" style="padding:34px;font-family:Consolas,monospace;">
          <div style="font-size:24px;font-weight:900;margin-bottom:10px;">✓ ${esc(data.fix_title || "SOLVED")}</div>
          <div style="font-size:27px;font-weight:900;line-height:1.5;">${esc(data.fix_body || c.shortSpoken)}</div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: DIFF COMPARE (OLD vs NEW CODE) ---- */
  function renderDiffCompare(data) {
    const c = dynCtx(data);
    const oldLines = data.old_lines || [`- Old: unoptimized ${c.isVs ? c.sideA : "approach"}`, `- Risk: slow or error-prone`];
    const newLines = data.new_lines || [`+ New: clean ${c.isVs ? c.sideB : c.label}`, `+ Fast, safe & production-ready ✓`];
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:28px;font-family:Consolas,monospace;">
        <div class="clay-card" style="background:#3A1B20;border:2px solid #FF6B52;padding:30px;">
          <div style="font-size:22px;font-weight:900;color:#FF9E8A;margin-bottom:12px;">OLD (SLOW ❌)</div>
          ${oldLines.map(l => `<div style="font-size:28px;color:#FFD7CE;padding:8px 0;">${esc(l)}</div>`).join("")}
        </div>
        <div class="clay-card" style="background:#10382C;border:2px solid #5CE6BC;padding:30px;">
          <div style="font-size:22px;font-weight:900;color:#7CF5D0;margin-bottom:12px;">NEW (FAST ✓)</div>
          ${newLines.map(l => `<div style="font-size:28px;color:#B2FFE6;font-weight:800;padding:8px 0;">${esc(l)}</div>`).join("")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: RATE LIMITER / TOKEN BUCKET ---- */
  function renderRateLimiter(data) {
    const fill = data.fill_pct ?? 85;
    const blocked = data.blocked ?? 42;
    return `
      <div style="width:880px;display:flex;flex-direction:column;align-items:center;gap:34px;">
        <div class="clay-card clay-white" style="width:620px;padding:36px;text-align:center;">
          <div style="font-size:26px;font-weight:900;color:#524E66;margin-bottom:20px;">🪣 TOKEN BUCKET (100 req/min)</div>
          <div style="height:260px;width:100%;border-radius:30px;background:#E5E9F0;position:relative;overflow:hidden;box-shadow:inset 4px 6px 14px rgba(0,0,0,0.16);">
            <div style="position:absolute;bottom:0;left:0;right:0;height:${fill}%;background:linear-gradient(to top,#F26341,#FFD84D);"></div>
            <div style="position:relative;z-index:2;padding-top:95px;font-size:56px;font-weight:900;color:#231D08;">${fill}%</div>
          </div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#FF7E66,#D63826);color:#fff;padding:24px 48px;font-size:34px;font-weight:900;">
          🛑 429 TOO MANY REQUESTS (${blocked})
        </div>
      </div>`;
  }

  /* ---- ENGINE: CDC / WAL BINLOG STREAM ---- */
  function renderCdcLog(data) {
    const events = data.events || [
      { op: "INSERT", row: "id=101, amt=500", bg: "#1E9E75", fg: "#fff" },
      { op: "UPDATE", row: "id=101, amt=750", bg: "#FFD84D", fg: "#231D08" },
      { op: "DELETE", row: "id=89, expired", bg: "#E04836", fg: "#fff" },
    ];
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:24px;">
        <div style="text-align:center;font-size:30px;font-weight:900;color:#8CF5D3;">📜 Database WAL / Binlog Stream</div>
        ${events.map((ev) => `
          <div class="clay-card" style="background:${ev.bg};color:${ev.fg};padding:30px 36px;display:flex;justify-content:space-between;align-items:center;font-family:Consolas,monospace;">
            <span style="font-size:30px;font-weight:900;">${esc(ev.op)}</span>
            <span style="font-size:28px;font-weight:800;">${esc(ev.row)}</span>
          </div>`).join("")}
      </div>`;
  }

  /* ---- ENGINE: CHECKLIST / GOLDEN RULES ---- */
  function renderChecklistRules(data, p) {
    const c = dynCtx(data);
    const rules = data.rules || [
      `Understand core goal: ${c.title.slice(0, 26)}`,
      `Apply key step: ${c.label.slice(0, 26)}`,
      "Validate edge cases & data quality",
      "Monitor performance & cost in prod",
    ];
    const active = Math.min(rules.length - 1, data.active_idx ?? Math.floor(p * rules.length));
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:24px;">
        ${rules.map((r, i) => `
          <div class="clay-card ${i === active ? "clay-gold" : (i < active ? "clay-mint" : "clay-white")}" style="padding:30px 34px;display:flex;align-items:center;gap:24px;${i === active ? "transform:scale(1.04);" : ""}">
            <div style="width:68px;height:68px;border-radius:20px;background:rgba(0,0,0,0.14);display:flex;align-items:center;justify-content:center;font-size:32px;font-weight:900;flex-shrink:0;">
              ${i < active ? "✓" : i + 1}
            </div>
            <div style="font-size:30px;font-weight:900;line-height:1.3;">${esc(r)}</div>
          </div>`).join("")}
      </div>`;
  }

  /* ---- ENGINE: RECONCILIATION / DATA QUALITY GATE ---- */
  function renderReconGate(data) {
    const checks = data.checks || [
      { label: "Row Count Match", src: "1,000,450", tgt: "1,000,450", ok: true },
      { label: "Total Amount SUM", src: "₹48.2L", tgt: "₹48.2L", ok: true },
      { label: "Null Primary Keys", src: "0", tgt: "0", ok: true },
    ];
    const allOk = checks.every(c => c.ok);
    const gatePass = data.gate_pass ?? allOk;
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:24px;">
        <div class="clay-card ${gatePass ? "clay-mint" : ""}" style="padding:26px 36px;display:flex;justify-content:space-between;align-items:center;${gatePass ? "" : "background:linear-gradient(145deg,#FF7E66,#D63826);color:#fff;"}">
          <span style="font-size:34px;font-weight:900;">${gatePass ? "🟢 RECON GATE: OPEN" : "🛑 RECON GATE: BLOCKED"}</span>
          <span style="font-size:22px;font-weight:900;padding:8px 20px;border-radius:999px;background:rgba(0,0,0,0.16);">${gatePass ? "PROMOTE ✓" : "STOPPED"}</span>
        </div>
        ${checks.map(c => `
          <div class="clay-card clay-white" style="padding:26px 32px;display:flex;flex-direction:column;gap:12px;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span style="font-size:28px;font-weight:900;color:#1D2436;">${esc(c.label)}</span>
              <span style="font-size:22px;font-weight:900;padding:6px 18px;border-radius:999px;background:${c.ok ? "#D8F7EC" : "#FFE2DD"};color:${c.ok ? "#127A58" : "#C93322"};">${c.ok ? "✓ MATCH" : "✕ MISMATCH"}</span>
            </div>
            <div style="display:flex;justify-content:space-between;font-family:Consolas,monospace;font-size:26px;font-weight:800;color:#454C61;">
              <span>SRC: ${esc(c.src)}</span>
              <span>TGT: ${esc(c.tgt)}</span>
            </div>
          </div>`).join("")}
      </div>`;
  }

  /* ---- ENGINE: COLUMN / TABLE LINEAGE MAP (BLAST RADIUS) ---- */
  function renderLineageMap(data) {
    const c = dynCtx(data);
    const chain = data.chain || [
      { stage: "SOURCE", table: c.title.slice(0, 22), state: "changed" },
      { stage: "PROCESS", table: c.label.slice(0, 22), state: "impact" },
      { stage: "CURATED", table: "Downstream Model", state: "impact" },
      { stage: "OUTPUT", table: "Consumer / Report", state: "alert" },
    ];
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:16px;">
        <div style="padding:12px 28px;border-radius:999px;background:rgba(0,0,0,0.34);font-size:24px;font-weight:900;color:#FFD84D;margin-bottom:6px;">
          ${esc(data.note || "🔍 Column Change Blast Radius")}
        </div>
        ${chain.map((n, i) => {
          const isSrc = n.state === "changed";
          const isAlert = n.state === "alert";
          const cls = isSrc ? "clay-gold" : (isAlert ? "" : "clay-white");
          const extra = isAlert ? "background:linear-gradient(145deg,#FF7E66,#D63826);color:#fff;" : "";
          const badge = isSrc ? "CHANGED" : (isAlert ? "⚠️ IMPACTED" : "DOWNSTREAM");
          return `
            <div class="clay-card ${cls}" style="width:860px;padding:28px 36px;display:flex;justify-content:space-between;align-items:center;${extra}">
              <div>
                <div style="font-size:19px;font-weight:900;opacity:0.7;">${esc(n.stage)}</div>
                <div style="font-family:Consolas,monospace;font-size:32px;font-weight:900;margin-top:4px;">${esc(n.table)}</div>
              </div>
              <div style="padding:10px 22px;border-radius:999px;font-size:20px;font-weight:900;background:rgba(0,0,0,0.14);">${badge}</div>
            </div>
            ${i < chain.length - 1 ? `<div style="font-size:36px;font-weight:900;color:#FFD84D;">↓</div>` : ""}`;
        }).join("")}
      </div>`;
  }

  /* ---- ENGINE: VPC NETWORK & SECURITY BOUNDARIES ---- */
  function renderVpcNetwork(data) {
    return `
      <div style="width:920px;display:flex;flex-direction:column;align-items:center;gap:22px;">
        <div class="clay-card clay-white" style="width:540px;padding:22px 32px;text-align:center;font-size:32px;font-weight:900;">
          🌐 ${esc(data.entry || "Internet / Users")}
        </div>
        <div style="font-size:32px;font-weight:900;color:#7CF5D0;">↓ HTTPS (TLS)</div>
        <div style="width:100%;border-radius:42px;border:4px dashed #7CF5D0;background:rgba(15,45,60,0.58);padding:26px;display:flex;flex-direction:column;gap:22px;">
          <div style="display:flex;justify-content:space-between;align-items:center;padding:0 8px;">
            <span style="font-size:24px;font-weight:900;color:#7CF5D0;">${esc(data.vpc_name || "🔒 CLOUD VPC (10.0.0.0/16)")}</span>
            <span style="font-size:20px;font-weight:800;color:#FFD84D;">SG Firewall ✓</span>
          </div>
          <div class="clay-card clay-sky" style="padding:26px 32px;display:flex;justify-content:space-between;align-items:center;">
            <div>
              <div style="font-size:20px;font-weight:900;opacity:0.76;">PUBLIC SUBNET</div>
              <div style="font-size:31px;font-weight:900;">${esc(data.public_node || "API Gateway / Load Balancer")}</div>
            </div>
            <div style="font-size:34px;">🛡️</div>
          </div>
          <div style="text-align:center;font-size:28px;font-weight:900;color:#FFD84D;">↓ Private Link Only</div>
          <div style="border-radius:32px;border:3px solid #FFD84D;background:rgba(255,216,77,0.12);padding:24px;display:flex;flex-direction:column;gap:18px;">
            <div style="font-size:22px;font-weight:900;color:#FFD84D;">🔐 PRIVATE SUBNET (No Public IP)</div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
              <div class="clay-card clay-gold" style="padding:24px 18px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:10px;">
                ${logoTile(data.app_brand || "spark", 70)}
                <div style="font-size:25px;font-weight:900;">${esc(data.app_node || "Compute")}</div>
              </div>
              <div class="clay-card clay-mint" style="padding:24px 18px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:10px;">
                ${logoTile(data.db_brand || "postgresql", 70)}
                <div style="font-size:25px;font-weight:900;">${esc(data.db_node || "Database")}</div>
              </div>
            </div>
          </div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: TOY-CLAY 3D DIORAMA SIM (Real 3D Clay + Smooth Camera Pan/Zoom + Focus Ring) ---- */
  function renderToyClayDioramaSim(data, p = 0.5) {
    const imgUri = data.image_uri || "";
    const tag = esc(data.tag || "TOY-CLAY 3D");
    const kfs = Array.isArray(data.keyframes) && data.keyframes.length >= 2 ? data.keyframes : [
      { scale: 1.75, tx: 0, ty: 18, rx: 50, ry: 44, label: "STEP 1 • FOCUS", short: "STEP 1", color: "#FF6B57", hx: 50, hy: 22 },
      { scale: 1.75, tx: 0, ty: 0, rx: 50, ry: 48, label: "STEP 2 • PROCESS", short: "STEP 2", color: "#FFD84D", hx: 50, hy: 49 },
      { scale: 1.75, tx: 0, ty: -18, rx: 50, ry: 52, label: "STEP 3 • RESULT ✓", short: "DONE ✓", color: "#5CE6BC", hx: 50, hy: 74 },
    ];
    const lerp = (a, b, t) => a + (b - a) * t;
    const ease = (t) => t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;

    const isHero = p >= 0.80;
    const n = kfs.length;
    let camScale = 1.03, camTx = 0, camTy = 0;
    let activeIdx = Math.min(n - 1, Math.floor((p / 0.80) * n));

    if (!isHero) {
      const segLen = 0.80 / n;
      const segFloat = Math.max(0, Math.min(n - 0.001, p / segLen));
      const idx = Math.floor(segFloat);
      const localT = segFloat - idx;
      const from = kfs[idx];
      // Hold smoothly on active target for 65%, glide to next keyframe during last 35%
      const to = idx < n - 1 && localT > 0.65 ? kfs[idx + 1] : from;
      const blend = idx < n - 1 && localT > 0.65 ? ease((localT - 0.65) / 0.35) : 0;
      const breathe = Math.sin(p * Math.PI * 6) * 0.03;
      camScale = lerp(from.scale || 1.75, to.scale || 1.75, blend) + breathe;
      camTx = lerp(from.tx || 0, to.tx || 0, blend);
      camTy = lerp(from.ty || 0, to.ty || 0, blend);
      activeIdx = idx;
    } else {
      const prev = kfs[n - 1];
      const pull = ease(Math.min(1, (p - 0.80) / 0.16));
      camScale = lerp(prev.scale || 1.75, 1.03, pull);
      camTx = lerp(prev.tx || 0, 0, pull);
      camTy = lerp(prev.ty || 0, 0, pull);
    }

    const active = kfs[activeIdx] || kfs[0];
    const col = active.color || "#FFD84D";
    const ringPulse = (1 + Math.sin(p * Math.PI * 10) * 0.08).toFixed(3);
    const heroPins = kfs.map((kf) => `
      <div style="position:absolute;left:${kf.hx || 50}%;top:${kf.hy || 50}%;transform:translate(-50%,-50%);background:rgba(8,12,22,0.88);border:2.5px solid ${kf.color || "#FFD84D"};color:#FFFFFF;padding:10px 20px;border-radius:999px;font-size:21px;font-weight:900;white-space:nowrap;box-shadow:0 12px 28px rgba(0,0,0,0.55),0 0 22px ${kf.color || "#FFD84D"}55;">
        ${esc(kf.short || kf.label || "")}
      </div>`).join("");

    const videoUri = data.video_uri || data.video_url || "";
    const imgTag = videoUri
      ? `<video id="clayDioramaVid" src="${videoUri}" muted playsinline loop preload="auto" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transform:scale(${(1.0 + Math.sin(p * Math.PI) * 0.04).toFixed(3)});"></video>`
      : imgUri
        ? `<img src="${imgUri}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transform:scale(${camScale.toFixed(3)}) translate(${camTx.toFixed(2)}%, ${camTy.toFixed(2)}%);will-change:transform;"/>`
        : `<div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 45%,#1E293B,#090D16);"></div>`;

    const stripHtml = kfs.map((kf, i) => {
      const done = isHero || i < activeIdx;
      const on = !isHero && i === activeIdx;
      const kCol = kf.color || "#FFD84D";
      const lbl = esc(kf.short || `STEP ${i + 1}`);
      if (on) {
        return `<div style="background:${kCol}26;border:2px solid ${kCol};border-radius:14px;padding:8px 6px;color:${kCol};font-size:16px;font-weight:900;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${lbl} ●</div>`;
      }
      if (done) {
        return `<div style="padding:8px 6px;color:#5CE6BC;font-size:16px;font-weight:900;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${lbl} ✓</div>`;
      }
      return `<div style="padding:8px 6px;color:#64748B;font-size:16px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${lbl}</div>`;
    }).join("");

    return `
      <div style="position:relative;width:960px;max-width:100%;height:1320px;border-radius:42px;overflow:hidden;border:3px solid ${isHero ? "#5CE6BC" : col}88;box-shadow:0 30px 70px rgba(0,0,0,0.65),0 0 44px ${isHero ? "#5CE6BC" : col}33;background:#080B14;">
        ${imgTag}
        <div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,0.42) 0%,transparent 28%,transparent 72%,rgba(0,0,0,0.72) 100%);pointer-events:none;"></div>
        <div style="position:absolute;top:24px;left:24px;background:rgba(6,10,18,0.78);border:2px solid ${isHero ? "#5CE6BC" : col};color:${isHero ? "#5CE6BC" : col};padding:10px 22px;border-radius:999px;font-size:19px;font-weight:900;letter-spacing:1px;">
          ${videoUri ? "● LIVE 3D CLAY MOTION" : isHero ? "● FULL HERO VIEW" : `● STEP ${activeIdx + 1} / ${n} • ${tag}`}
        </div>
        ${isHero ? heroPins : `
          <div style="position:absolute;left:${active.rx || 50}%;top:${active.ry || 48}%;width:154px;height:154px;border-radius:999px;border:5px solid ${col};box-shadow:0 0 44px ${col}CC;transform:translate(-50%,-50%) scale(${ringPulse});pointer-events:none;"></div>
          <div style="position:absolute;left:50%;top:${Math.min(73, (active.ry || 48) + 12)}%;transform:translateX(-50%);background:rgba(6,10,18,0.88);border:3px solid ${col};color:#FFFFFF;padding:15px 32px;border-radius:999px;font-size:28px;font-weight:900;white-space:nowrap;box-shadow:0 16px 36px rgba(0,0,0,0.6),0 0 28px ${col}55;">
            ${esc(active.label || "")}
          </div>
        `}
        <div style="position:absolute;bottom:48px;left:32px;right:32px;display:grid;grid-template-columns:repeat(${n},1fr);gap:8px;background:rgba(6,10,18,0.84);border:2px solid rgba(255,255,255,0.14);border-radius:20px;padding:8px;text-align:center;">
          ${stripHtml}
        </div>
        <div style="position:absolute;bottom:22px;left:36px;right:36px;height:8px;border-radius:999px;background:rgba(255,255,255,0.18);overflow:hidden;">
          <div style="width:${Math.round(p * 100)}%;height:100%;border-radius:999px;background:linear-gradient(90deg,#FF6B57,#FFD84D,#5CE6BC);"></div>
        </div>
      </div>`;
  }

  /* ---- DYNAMIC TOPIC CONTEXT HELPER (Zero hardcoded Kafka/B-Tree/Snowflake fallbacks!) ---- */
  function dynCtx(data) {
    const beat = window.__CUR_BEAT__ || {};
    const title = String(project.title || "System Design").replace(/\s*[—–-]\s*[a-z]+_[a-z0-9_]+\b/i, "").trim();
    const label = String(beat.label || "Key Step").replace(/^\d+\.\s*/, "").trim();
    const spoken = String(beat.spoken_text || "").trim();
    const shortSpoken = spoken.length > 68 ? spoken.slice(0, 65) + "…" : (spoken || title);
    const vsMatch = title.match(/([A-Za-z0-9/+#._ -]{2,22})\s+(?:vs\.?|versus)\s+([A-Za-z0-9/+#._ -]{2,22})/i);
    const sideA = vsMatch ? vsMatch[1].trim() : "Approach A";
    const sideB = vsMatch ? vsMatch[2].trim().split(/[:•—–]/)[0].trim() : "Approach B";
    const idx = (window.__CUR_BEAT_IDX__ || 0) + 1;
    const total = (beats && beats.length) || 4;
    return { title, label, spoken, shortSpoken, sideA, sideB, isVs: !!vsMatch, idx, total };
  }

  /* ---- ENGINE: INFINITE CANVAS ZOOM-PAN (ByteByteGo + Mini-Map + Packets) ---- */
  function renderInfiniteCanvasZoomSim(data, p = 0.5) {
    const c = dynCtx(data);
    const leftTitle = esc(data.left_title || (c.isVs ? c.sideA : "Input Stage"));
    const leftSub = esc(data.left_sub || c.label);
    const leftStat = esc(data.left_stat || `Step ${c.idx}`);
    const leftIco = esc(data.left_ico || "📥");
    const rightTitle = esc(data.right_title || (c.isVs ? c.sideB : "Process Stage"));
    const rightSub = esc(data.right_sub || c.title.slice(0, 26));
    const rightStat = esc(data.right_stat || "Live Flow");
    const rightIco = esc(data.right_ico || "⚡");
    const topLabel = esc(data.top_label || `Source • ${c.title.slice(0, 22)}`);
    const botLabel = esc(data.bot_label || "Target Output • Ready ✓");
    const crumb = esc(data.crumb || `NODE ${c.idx} / ${c.total} • ${leftTitle.toUpperCase()} → ${rightTitle.toUpperCase()}`);
    const zoomNum = (1.15 + Math.min(1, p * 1.4) * 0.65).toFixed(1);
    const pkt1 = 395 + ((p * 260) % 255);
    const pkt2 = 395 + (((p * 260) + 85) % 255);
    const pkt3 = 395 + (((p * 260) + 170) % 255);
    const scaleCard = (0.94 + Math.min(1, p * 1.4) * 0.08).toFixed(3);

    return `
      <div style="position:relative;width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:12px;">
        <div style="position:absolute;top:16px;left:18px;background:rgba(15,23,42,0.92);border:1.5px solid #334155;padding:10px 20px;border-radius:999px;font-size:19px;font-weight:800;color:#7DD3FC;">${crumb}</div>
        <div style="width:360px;padding:18px 24px;border-radius:20px;background:#1E293B;border:2px solid #475569;text-align:center;font-size:22px;font-weight:800;color:#94A3B8;opacity:0.32;filter:blur(1px);">${topLabel}</div>
        <div style="width:4px;height:66px;border-left:4px dashed #475569;opacity:0.55;margin:8px 0;"></div>

        <div style="position:relative;width:930px;max-width:100%;padding:56px 28px;border:2.5px dashed #38BDF8;border-radius:38px;background:rgba(15,23,42,0.72);box-shadow:0 0 60px rgba(56,189,248,0.18);display:flex;align-items:center;justify-content:space-between;gap:18px;transform:scale(${scaleCard});">
          <div style="position:absolute;top:-20px;left:32px;background:#38BDF8;color:#020617;font-size:18px;font-weight:900;padding:6px 18px;border-radius:999px;letter-spacing:0.8px;">● AUTO ZOOM ${zoomNum}×</div>

          <div style="width:296px;padding:30px 20px;border-radius:24px;background:#0F2942;border:3px solid #38BDF8;box-shadow:0 22px 50px rgba(56,189,248,0.24);text-align:center;">
            <div style="font-size:58px;line-height:1;">${leftIco}</div>
            <div style="font-size:34px;font-weight:900;color:#FFFFFF;margin-top:10px;">${leftTitle}</div>
            <div style="font-size:19px;color:#7DD3FC;margin-top:4px;">${leftSub}</div>
            <div style="display:inline-block;margin-top:14px;background:#064E3B;color:#34D399;padding:6px 14px;border-radius:999px;font-family:Consolas,monospace;font-size:17px;font-weight:800;">${leftStat}</div>
          </div>

          <svg width="240" height="60" viewBox="390 920 270 60" style="flex:1;overflow:visible;">
            <defs><marker id="icArr" markerWidth="10" markerHeight="10" refX="7" refY="3.5" orient="auto"><polygon points="0 0, 10 3.5, 0 7" fill="#38BDF8"/></marker></defs>
            <line x1="395" y1="950" x2="650" y2="950" stroke="#38BDF8" stroke-width="7" marker-end="url(#icArr)"/>
            <circle cx="${pkt1.toFixed(0)}" cy="950" r="10" fill="#34D399"/>
            <circle cx="${pkt2.toFixed(0)}" cy="950" r="9" fill="#38BDF8"/>
            <circle cx="${pkt3.toFixed(0)}" cy="950" r="8" fill="#FACC15"/>
          </svg>

          <div style="width:296px;padding:30px 20px;border-radius:24px;background:#0F2942;border:3px solid #38BDF8;box-shadow:0 22px 50px rgba(56,189,248,0.24);text-align:center;">
            <div style="font-size:58px;line-height:1;">${rightIco}</div>
            <div style="font-size:34px;font-weight:900;color:#FFFFFF;margin-top:10px;">${rightTitle}</div>
            <div style="font-size:19px;color:#7DD3FC;margin-top:4px;">${rightSub}</div>
            <div style="display:inline-block;margin-top:14px;background:#451A03;color:#FACC15;padding:6px 14px;border-radius:999px;font-family:Consolas,monospace;font-size:17px;font-weight:800;">${rightStat}</div>
          </div>
        </div>

        <div style="width:4px;height:66px;border-left:4px dashed #475569;opacity:0.55;margin:8px 0;"></div>
        <div style="width:360px;padding:18px 24px;border-radius:20px;background:#1E293B;border:2px solid #475569;text-align:center;font-size:22px;font-weight:800;color:#94A3B8;opacity:0.32;filter:blur(1px);">${botLabel}</div>

        <div style="position:absolute;right:18px;bottom:16px;width:196px;background:rgba(15,23,42,0.92);border:2px solid #334155;border-radius:20px;padding:12px;box-shadow:0 16px 36px rgba(0,0,0,0.5);">
          <div style="font-size:12px;font-weight:900;color:#94A3B8;text-align:center;letter-spacing:1.2px;">MINI-MAP</div>
          <div style="width:34px;height:12px;border-radius:4px;background:#475569;margin:8px auto;"></div>
          <div style="border:2px solid #38BDF8;background:rgba(56,189,248,0.16);border-radius:8px;padding:8px;display:flex;justify-content:center;gap:10px;">
            <div style="width:38px;height:14px;border-radius:4px;background:#38BDF8;"></div>
            <div style="width:38px;height:14px;border-radius:4px;background:#38BDF8;"></div>
          </div>
          <div style="width:34px;height:12px;border-radius:4px;background:#475569;margin:8px auto 2px;"></div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: FIRESHIP-STYLE RAPID KINETIC CUT (Editorial Hook + Terminal + Sticker) ---- */
  function renderKineticCutHookSim(data, p = 0.5) {
    const c = dynCtx(data);
    const line1 = esc(data.line1 || (c.isVs ? c.sideA.toUpperCase() + " VS" : "WATCH OUT"));
    const strike = esc(data.strike || (c.isVs ? "OLD WAY" : c.label.slice(0, 14).toUpperCase()));
    const highlight = esc(data.highlight || (c.isVs ? c.sideB.toUpperCase() : "FIX IT NOW"));
    const cmd = esc(data.cmd || `$ analyze "${c.title.slice(0, 28)}"`);
    const error = esc(data.error || `INSIGHT: ${c.label.toUpperCase()}`);
    const stat1 = esc(data.stat1 || c.shortSpoken.slice(0, 38));
    const stat2 = esc(data.stat2 || `Step ${c.idx} / ${c.total} • Key Takeaway`);
    const sticker = esc(data.sticker || (c.isVs ? "BIG DIFF ⚡" : "MUST KNOW 🔥"));
    const footer = esc(data.footer || "Watch next step →");
    const activeBars = Math.max(1, Math.min(4, Math.ceil(p * 4)));
    const showTerm = p >= 0.22;
    const showSticker = p >= 0.52;
    const slamScale = (0.86 + Math.min(1, p * 4) * 0.14).toFixed(3);
    const bars = [0, 1, 2, 3].map((i) => `<div style="height:12px;border-radius:999px;background:${i < activeBars ? "#FACC15" : "#27272A"};"></div>`).join("");

    return `
      <div style="width:100%;height:100%;display:flex;flex-direction:column;justify-content:space-between;padding:24px 30px;text-align:left;">
        <div style="display:flex;align-items:center;gap:12px;">
          <span style="background:#27272A;border:1.5px solid #FACC15;color:#FACC15;padding:9px 20px;border-radius:999px;font-size:19px;font-weight:900;">🔊 HIT CUT • SNAP</span>
        </div>

        <div style="transform:scale(${slamScale});transform-origin:left center;max-width:100%;overflow:hidden;">
          <div style="font-size:${line1.length > 16 ? 64 : (line1.length > 11 ? 78 : 92)}px;font-weight:900;line-height:0.98;letter-spacing:-2px;color:#FFFFFF;overflow-wrap:break-word;">${line1}</div>
          <div style="font-size:${strike.length > 18 ? 52 : (strike.length > 12 ? 66 : 82)}px;font-weight:900;line-height:1.02;letter-spacing:-1.5px;color:#71717A;text-decoration:line-through;overflow-wrap:break-word;">${strike}</div>
          <div style="display:inline-block;margin-top:10px;background:#FACC15;color:#09090B;font-size:${highlight.length > 18 ? 48 : (highlight.length > 12 ? 64 : 80)}px;font-weight:900;line-height:1.02;letter-spacing:-1.5px;padding:6px 20px;border-radius:14px;transform:rotate(-1.5deg);max-width:100%;overflow-wrap:break-word;">${highlight}</div>
        </div>

        <div style="display:flex;flex-direction:column;opacity:${showTerm ? 1 : 0.18};transform:translateY(${showTerm ? 0 : 28}px);">
          <div style="background:#000000;border:3px solid #EF4444;border-radius:20px;padding:30px 32px;font-family:Consolas,monospace;font-size:26px;line-height:1.55;box-shadow:14px 14px 0 #EF4444;">
            <div style="color:#71717A;">${cmd}</div>
            <div style="color:#EF4444;font-weight:900;margin-top:12px;">${error}</div>
            <div style="color:#E4E4E7;margin-top:8px;">${stat1}</div>
            <div style="color:#FACC15;font-weight:900;">${stat2}</div>
          </div>
          <div style="align-self:flex-end;background:#EF4444;color:#FFFFFF;font-size:34px;font-weight:900;padding:12px 28px;border:4px solid #FFFFFF;transform:rotate(5deg);margin-top:-22px;margin-right:10px;box-shadow:0 16px 32px rgba(0,0,0,0.55);opacity:${showSticker ? 1 : 0};">${sticker}</div>
          <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:26px;">${bars}</div>
        </div>

        <div style="display:flex;justify-content:space-between;align-items:center;border-top:2px solid #27272A;padding-top:18px;font-size:26px;font-weight:800;color:#FFFFFF;">
          <span>${footer}</span>
          <span style="color:#4ADE80;">NEXT</span>
        </div>
      </div>`;
  }

  /* ---- ENGINE: EXCALIDRAW HAND-DRAWN WHITEBOARD SKETCH (Cream Paper + Live Draw!) ---- */
  function renderWhiteboardSketchSim(data, p = 0.5) {
    const c = dynCtx(data);
    const titleLead = esc(data.title_lead || "How");
    const titleMark = esc(data.title_mark || (c.isVs ? `${c.sideA} vs ${c.sideB}` : c.title.slice(0, 20)));
    const titleTail = esc(data.title_tail || "Actually Works");
    const topBox = esc(data.top_box || (c.isVs ? c.sideA : "1. Input Source"));
    const midTitle = esc(data.mid_title || `2. ${c.label.slice(0, 26)}`);
    const note = esc(data.note || c.shortSpoken.slice(0, 44));
    const botTitle = esc(data.bot_title || (c.isVs ? c.sideB : "3. Final Output"));
    const botSub = esc(data.bot_sub || "verified clean result ✓");
    const slots = Array.isArray(data.slots) && data.slots.length ? data.slots.slice(0, 4) : ["S1", "S2", "S3", "✓"];
    const pct = Math.min(100, Math.round(p * 100));
    const showMid = p >= 0.22;
    const showNote = p >= 0.55;
    const showBot = p >= 0.68;
    const slotHtml = slots.map((s, i) => {
      const done = p >= 0.28 + i * 0.14;
      const isActive = !done && p >= 0.2 + i * 0.14;
      const x = 165 + i * 162;
      const fill = i === 2 && done ? "#4ADE80" : done ? "#FDE047" : "none";
      const stroke = isActive ? "#EA580C" : "#0F172A";
      const dash = isActive ? 'stroke-dasharray="14 10"' : "";
      return `<rect x="${x}" y="438" width="130" height="86" rx="14" fill="${fill}" stroke="${stroke}" stroke-width="${isActive ? 5 : 4}" ${dash}/><text x="${x + 65}" y="492" text-anchor="middle" font-size="30" font-weight="900" fill="${isActive ? "#EA580C" : "#0F172A"}">${esc(s)}</text>`;
    }).join("");
    const pencilX = Math.min(790, 220 + Math.round(p * 560));

    return `
      <div style="width:100%;height:100%;border-radius:42px;background:#FAF7F2;color:#0F172A;padding:34px 30px;display:flex;flex-direction:column;justify-content:space-between;font-family:'Segoe Print','Comic Sans MS','Inter',cursive;box-shadow:0 26px 60px rgba(0,0,0,0.45);">
        <div style="display:flex;justify-content:space-between;align-items:center;font-family:'Inter',sans-serif;">
          <span style="background:#0F172A;color:#FDE047;padding:8px 18px;border-radius:999px;font-size:18px;font-weight:900;">✎ LIVE DRAW • ${pct}%</span>
        </div>
        <div style="font-size:52px;font-weight:900;text-align:center;line-height:1.12;">
          ${titleLead} <span style="background:linear-gradient(180deg,transparent 56%,#FDE047 56%);padding:0 10px;">${titleMark}</span> ${titleTail}
        </div>
        <svg width="920" height="890" viewBox="0 0 960 920" style="width:100%;height:auto;margin:auto;">
          <rect x="290" y="20" width="380" height="118" rx="22" fill="#DBEAFE" stroke="#0F172A" stroke-width="6" transform="rotate(-1.2 480 79)"/>
          <text x="480" y="92" text-anchor="middle" font-size="36" font-weight="900" fill="#1E3A8A">${topBox}</text>

          <path d="M480 148 C472 200, 488 238, 480 286" fill="none" stroke="#0F172A" stroke-width="6" stroke-linecap="round" opacity="${p >= 0.12 ? 1 : 0.2}"/>
          <path d="M454 260 L480 292 L506 260" fill="none" stroke="#0F172A" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" opacity="${p >= 0.12 ? 1 : 0.2}"/>

          <g opacity="${showMid ? 1 : 0.22}">
            <rect x="108" y="310" width="744" height="248" rx="26" fill="#FEF9C3" stroke="#0F172A" stroke-width="6" transform="rotate(0.7 480 434)"/>
            <text x="480" y="392" text-anchor="middle" font-size="32" font-weight="900" fill="#713F12">${midTitle}</text>
            ${slotHtml}
            <text x="${pencilX}" y="428" font-size="56">✏️</text>
          </g>

          <g opacity="${showNote ? 1 : 0.15}">
            <rect x="115" y="596" width="730" height="62" rx="16" fill="#FFF7ED" stroke="#EA580C" stroke-width="3" stroke-dasharray="10 8"/>
            <text x="480" y="637" text-anchor="middle" font-size="27" font-weight="900" fill="#C2410C">${note}</text>
          </g>

          <path d="M480 668 L480 728" fill="none" stroke="#16A34A" stroke-width="6" stroke-dasharray="12 8" opacity="${showBot ? 1 : 0.15}"/>

          <g opacity="${showBot ? 1 : 0.2}">
            <rect x="275" y="736" width="410" height="142" rx="22" fill="#DCFCE7" stroke="#0F172A" stroke-width="6" transform="rotate(-1 480 807)"/>
            <text x="480" y="800" text-anchor="middle" font-size="35" font-weight="900" fill="#14532D">${botTitle}</text>
            <text x="480" y="846" text-anchor="middle" font-size="24" font-weight="800" fill="#15803D">${botSub}</text>
          </g>
        </svg>
        <div style="text-align:center;font-family:'Inter',sans-serif;font-size:24px;font-weight:800;color:#475569;">Draws stroke-by-stroke with narration</div>
      </div>`;
  }

  /* ---- ENGINE: LIVE SPLIT-SCREEN RACE (Slow vs Fast High-Retention VS) ---- */
  function renderSplitRaceSim(data, p = 0.5) {
    const c = dynCtx(data);
    const leftTitle = esc(data.left_title || (c.isVs ? c.sideA.toUpperCase() : "BEFORE"));
    const leftTime = esc(data.left_time || "SLOW");
    const leftSub = esc(data.left_sub || "Manual / unoptimized path");
    const rightTitle = esc(data.right_title || (c.isVs ? c.sideB.toUpperCase() : "AFTER"));
    const rightTime = esc(data.right_time || "FAST");
    const rightSub = esc(data.right_sub || "Optimized modern path ✓");
    const footer = esc(data.footer || `${c.label} — Smarter approach wins!`);

    const slowPct = Math.min(48, Math.max(6, Math.round(p * 48)));
    const fastPct = Math.min(100, Math.max(12, Math.round(p * 185)));
    const scanCount = Math.max(1, Math.min(10, Math.ceil((slowPct / 48) * 6)));
    const leftRows = Array.from({ length: 10 }, (_, i) => `<div style="height:26px;border-radius:8px;background:${i < scanCount ? "#EF4444" : "rgba(255,255,255,0.08)"};"></div>`).join("");
    const rightRows = Array.from({ length: 10 }, (_, i) => `<div style="height:26px;border-radius:8px;background:${i === 4 ? "#10B981" : "rgba(255,255,255,0.08)"};box-shadow:${i === 4 ? "0 0 20px rgba(16,185,129,0.65)" : "none"};"></div>`).join("");

    return `
      <div style="position:relative;width:100%;height:100%;display:flex;flex-direction:column;justify-content:space-between;padding:12px;">
        <div style="position:relative;flex:1;display:grid;grid-template-columns:1fr 6px 1fr;border-radius:36px;overflow:hidden;border:2px solid rgba(255,255,255,0.12);">
          <div style="background:linear-gradient(180deg,rgba(127,29,29,0.38),rgba(9,9,11,0.92));padding:42px 30px;display:flex;flex-direction:column;align-items:center;justify-content:space-between;">
            <div style="text-align:center;">
              <div style="font-size:22px;font-weight:900;color:#F87171;letter-spacing:2px;">${leftTitle}</div>
              <div style="font-size:76px;font-weight:900;color:#EF4444;font-family:Consolas,monospace;margin-top:6px;">${leftTime}</div>
              <div style="font-size:20px;color:#FCA5A5;font-weight:700;">${leftSub}</div>
            </div>
            <div style="width:100%;display:flex;flex-direction:column;gap:12px;margin:20px 0;">${leftRows}</div>
            <div style="width:100%;">
              <div style="height:24px;background:rgba(255,255,255,0.1);border-radius:999px;overflow:hidden;">
                <div style="width:${slowPct}%;height:100%;background:#EF4444;border-radius:999px;"></div>
              </div>
              <div style="font-size:21px;font-weight:900;color:#F87171;text-align:center;margin-top:12px;">${slowPct}% RUNNING...</div>
            </div>
          </div>

          <div style="background:#27272A;"></div>

          <div style="background:linear-gradient(180deg,rgba(6,78,59,0.42),rgba(9,9,11,0.92));padding:42px 30px;display:flex;flex-direction:column;align-items:center;justify-content:space-between;">
            <div style="text-align:center;">
              <div style="font-size:22px;font-weight:900;color:#34D399;letter-spacing:2px;">${rightTitle}</div>
              <div style="font-size:76px;font-weight:900;color:#10B981;font-family:Consolas,monospace;margin-top:6px;">${rightTime}</div>
              <div style="font-size:20px;color:#6EE7B7;font-weight:700;">${rightSub}</div>
            </div>
            <div style="width:100%;display:flex;flex-direction:column;gap:12px;margin:20px 0;">${rightRows}</div>
            <div style="width:100%;">
              <div style="height:24px;background:rgba(255,255,255,0.1);border-radius:999px;overflow:hidden;">
                <div style="width:${fastPct}%;height:100%;background:#10B981;border-radius:999px;box-shadow:0 0 22px rgba(16,185,129,0.55);"></div>
              </div>
              <div style="font-size:21px;font-weight:900;color:#34D399;text-align:center;margin-top:12px;">${fastPct >= 100 ? "100% DONE • WINNER 🏆" : `${fastPct}% RACING...`}</div>
            </div>
          </div>

          <div style="position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:78px;height:78px;border-radius:999px;background:#FAFAFA;color:#09090B;font-size:26px;font-weight:900;display:flex;align-items:center;justify-content:center;box-shadow:0 16px 36px rgba(0,0,0,0.6);">VS</div>
        </div>
        <div style="text-align:center;font-size:32px;font-weight:900;color:#34D399;margin-top:20px;">${footer}</div>
      </div>`;
  }

  /* ---- ENGINE: ANALOGY METAPHOR SIM (Real-Life Example → Tech Concept) ---- */
  function renderAnalogyMetaphorSim(data, p = 0.5) {
    const c = dynCtx(data);
    const tag = esc(data.tag || "ANALOGY METAPHOR");
    const realIco = esc(data.real_ico || "💡");
    const realTag = esc(data.real_tag || "REAL LIFE");
    const realTitle = esc(data.real_title || "Everyday Shortcut");
    const realDesc = esc(data.real_desc || "Simple mental picture before diving into code!");
    const techIco = esc(data.tech_ico || "⚡");
    const techTag = esc(data.tech_tag || "IN PRODUCTION");
    const techTitle = esc(data.tech_title || c.label);
    const techDesc = esc(data.tech_desc || c.shortSpoken);
    const takeaway = esc(data.takeaway || `💡 Core Idea: ${c.title.slice(0, 34)}`);

    const showArrow = p >= 0.25;
    const arrowPct = Math.max(0, Math.min(100, Math.round(((p - 0.2) / 0.35) * 100)));
    const showTech = p >= 0.42;
    const showNote = p >= 0.65;

    return `
      <div style="width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:30px;padding:12px;">
        <div class="clay-pill" style="background:rgba(255,216,77,0.16);border:2px solid #FFD84D;color:#FFD84D;font-size:21px;font-weight:900;letter-spacing:1.4px;padding:10px 26px;">${tag}</div>
        <div style="display:grid;grid-template-columns:1fr 94px 1fr;align-items:center;gap:14px;width:930px;max-width:100%;">
          <div class="clay-card" style="background:linear-gradient(145deg,#3A2B12,#221908);border:3px solid #FFD84D;border-radius:36px;padding:40px 26px;text-align:center;box-shadow:0 22px 44px rgba(0,0,0,0.48),0 0 ${!showTech ? 36 : 16}px rgba(255,216,77,0.28);transform:scale(${!showTech ? 1.03 : 0.99});opacity:${p >= 0.02 ? 1 : 0.4};">
            <div style="font-size:96px;line-height:1.05;">${realIco}</div>
            <div style="font-size:20px;font-weight:900;color:#FFD84D;margin-top:16px;letter-spacing:1px;">${realTag}</div>
            <div style="font-size:31px;font-weight:900;color:#FFFFFF;margin-top:8px;">${realTitle}</div>
            <div style="font-size:22px;color:#FDE68A;margin-top:10px;line-height:1.35;">${realDesc}</div>
          </div>
          <div style="display:flex;flex-direction:column;align-items:center;gap:8px;opacity:${showArrow ? 1 : 0.25};">
            <div style="width:76px;height:8px;border-radius:999px;background:rgba(255,255,255,0.16);overflow:hidden;">
              <div style="width:${arrowPct}%;height:100%;background:linear-gradient(90deg,#FFD84D,#5CE6BC);box-shadow:0 0 14px #FFD84D;"></div>
            </div>
            <div style="font-size:52px;color:${showTech ? "#5CE6BC" : "#FFD84D"};font-weight:900;line-height:0.9;">➜</div>
          </div>
          <div class="clay-card" style="background:linear-gradient(145deg,#0F3D33,#07231D);border:3px solid ${showTech ? "#5CE6BC" : "rgba(92,230,188,0.3)"};border-radius:36px;padding:40px 26px;text-align:center;box-shadow:0 22px 44px rgba(0,0,0,0.48),0 0 ${showTech ? 42 : 0}px rgba(92,230,188,0.36);transform:scale(${showTech ? 1.03 : 0.95});opacity:${showTech ? 1 : 0.34};">
            <div style="font-size:96px;line-height:1.05;">${techIco}</div>
            <div style="font-size:20px;font-weight:900;color:#5CE6BC;margin-top:16px;letter-spacing:1px;">${techTag}</div>
            <div style="font-size:31px;font-weight:900;color:#FFFFFF;margin-top:8px;">${techTitle}</div>
            <div style="font-size:22px;color:#A7F3D0;margin-top:10px;line-height:1.35;">${techDesc}</div>
          </div>
        </div>
        <div class="clay-card" style="background:rgba(255,216,77,0.16);border:2px solid #FFD84D;padding:18px 36px;border-radius:999px;font-size:25px;font-weight:900;color:#FFE57F;opacity:${showNote ? 1 : 0.25};transform:scale(${showNote ? 1 : 0.96});">
          ${takeaway}
        </div>
      </div>`;
  }

  /* ---- ENGINE: 3-PANEL STORY COMIC SIM (Chaos → Trick → Aha!) ---- */
  function renderStoryComic3PanelSim(data, p = 0.5) {
    const c = dynCtx(data);
    const tag = esc(data.tag || "3-PANEL STORY");
    const panels = Array.isArray(data.panels) && data.panels.length ? data.panels.slice(0, 3) : [
      { ico: "🤯", tag: "PANEL 1 • PROBLEM", title: `Why ${c.title.slice(0, 26)} matters`, desc: "Doing it blindly causes errors, lag, or high cost.", tone: "bad" },
      { ico: "🔑", tag: "PANEL 2 • THE TRICK", title: c.label, desc: c.shortSpoken, tone: "warn" },
      { ico: "😌", tag: "PANEL 3 • RESULT ✓", title: "Clean, Fast & Reliable ✓", desc: "Production-ready outcome with zero surprises.", tone: "good" },
    ];
    const active = Math.min(panels.length - 1, Math.floor(p * panels.length * 0.999));
    const toneMap = {
      bad:  { bg: "linear-gradient(145deg,#4E1515,#2C0B0B)", bd: "#FF5A4E", tag: "#FF8E72", sub: "#FECACA", glow: "rgba(255,90,78,0.34)" },
      warn: { bg: "linear-gradient(145deg,#473308,#281C04)", bd: "#FFD84D", tag: "#FFD84D", sub: "#FDE68A", glow: "rgba(255,216,77,0.30)" },
      good: { bg: "linear-gradient(145deg,#0D3D31,#07231C)", bd: "#5CE6BC", tag: "#5CE6BC", sub: "#A7F3D0", glow: "rgba(92,230,188,0.34)" },
    };
    const defaultTones = ["bad", "warn", "good"];
    const html = panels.map((pn, i) => {
      const t = toneMap[pn.tone || defaultTones[i % 3]] || toneMap.good;
      const isNow = i === active;
      const visible = i <= active;
      const arrow = i < panels.length - 1 ? `
        <div style="font-size:34px;color:${visible ? t.bd : "rgba(255,255,255,0.22)"};font-weight:900;line-height:0.9;">▼</div>` : "";
      return `
        <div class="clay-card" style="width:910px;max-width:100%;display:grid;grid-template-columns:122px 1fr;gap:22px;align-items:center;padding:28px 30px;border-radius:34px;background:${t.bg};border:3px solid ${visible ? t.bd : "rgba(255,255,255,0.14)"};box-shadow:0 20px 38px rgba(0,0,0,0.45),0 0 ${isNow ? 36 : 0}px ${t.glow};opacity:${visible ? 1 : 0.28};transform:scale(${isNow ? 1.03 : 0.99});">
          <div style="font-size:74px;text-align:center;line-height:1;">${esc(pn.ico || "✨")}</div>
          <div style="text-align:left;">
            <div style="color:${t.tag};font-size:20px;font-weight:900;letter-spacing:0.8px;">${esc(pn.tag || `PANEL ${i + 1}`)}</div>
            <div style="font-size:31px;font-weight:900;color:#FFFFFF;margin-top:4px;line-height:1.18;">${esc(pn.title || "")}</div>
            <div style="font-size:22px;color:${t.sub};margin-top:6px;line-height:1.3;">${esc(pn.desc || "")}</div>
          </div>
        </div>${arrow}`;
    }).join("");

    return `
      <div style="width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;padding:12px;">
        <div class="clay-pill" style="background:rgba(255,149,120,0.16);border:2px solid #FF9578;color:#FFAE96;font-size:21px;font-weight:900;letter-spacing:1.3px;padding:10px 26px;">${tag}</div>
        ${html}
      </div>`;
  }

  /* ---- ENGINE: MEMORY BOX SIM (Tiered Storage / Desk → Room → Warehouse) ---- */
  function renderMemoryBoxSim(data, p = 0.5) {
    const c = dynCtx(data);
    const tag = esc(data.tag || "TIERED LAYERS");
    const tiers = Array.isArray(data.tiers) && data.tiers.length ? data.tiers.slice(0, 4) : [
      { ico: "🔥", title: "Hot / Fast Layer", desc: `Priority path for ${c.title.slice(0, 24)}`, badge: "FAST", color: "mint" },
      { ico: "⚡", title: "Warm / Processing Layer", desc: c.label, badge: "ACTIVE", color: "sky" },
      { ico: "🗄️", title: "Cold / Archive Storage", desc: "Full history retained safely on disk", badge: "STORE", color: "coral" },
    ];
    const note = esc(data.note || c.shortSpoken.slice(0, 52));
    const active = Math.min(tiers.length - 1, Math.floor(p * tiers.length * 0.999));
    const styles = {
      mint:  { bg: "linear-gradient(145deg,#0E3F33,#07241D)", bd: "#5CE6BC", txt: "#5CE6BC", sub: "#A7F3D0", bbg: "#5CE6BC", btx: "#05281C", glow: "rgba(92,230,188,0.38)" },
      sky:   { bg: "linear-gradient(145deg,#242D4B,#151B30)", bd: "#38BDF8", txt: "#7DD3FC", sub: "#BAE6FD", bbg: "#38BDF8", btx: "#042033", glow: "rgba(56,189,248,0.35)" },
      amber: { bg: "linear-gradient(145deg,#3A2B12,#221908)", bd: "#FFD84D", txt: "#FFD84D", sub: "#FDE68A", bbg: "#FFD84D", btx: "#231D08", glow: "rgba(255,216,77,0.35)" },
      coral: { bg: "linear-gradient(145deg,#3A1F24,#211014)", bd: "#FF6B57", txt: "#FCA5A5", sub: "#FECACA", bbg: "#FF6B57", btx: "#FFFFFF", glow: "rgba(255,107,87,0.35)" },
    };
    const defaultCols = ["mint", "sky", "coral", "amber"];
    const rows = tiers.map((tr, i) => {
      const s = styles[tr.color || defaultCols[i % 4]] || styles.mint;
      const isNow = i === active;
      const visible = i <= active;
      return `
        <div class="clay-card" style="width:900px;max-width:100%;padding:26px 32px;border-radius:34px;background:${s.bg};border:3.5px solid ${visible ? s.bd : "rgba(255,255,255,0.14)"};box-shadow:0 20px 40px rgba(0,0,0,0.45),0 0 ${isNow ? 38 : 0}px ${s.glow};display:grid;grid-template-columns:96px 1fr auto;align-items:center;gap:20px;opacity:${visible ? 1 : 0.30};transform:scale(${isNow ? 1.03 : 0.99});">
          <div style="font-size:62px;text-align:center;line-height:1;">${esc(tr.ico || "📦")}</div>
          <div style="text-align:left;">
            <div style="font-size:28px;font-weight:900;color:${s.txt};line-height:1.18;">${esc(tr.title || "")}</div>
            <div style="font-size:22px;color:${s.sub};margin-top:4px;">${esc(tr.desc || "")}</div>
          </div>
          <div style="font-size:30px;font-weight:900;background:${s.bbg};color:${s.btx};padding:10px 20px;border-radius:18px;white-space:nowrap;">${esc(tr.badge || "")}</div>
        </div>`;
    }).join("");

    return `
      <div style="width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:22px;padding:12px;">
        <div class="clay-pill" style="background:rgba(92,230,188,0.14);border:2px solid #5CE6BC;color:#7CF5D0;font-size:21px;font-weight:900;letter-spacing:1.3px;padding:10px 26px;">${tag}</div>
        ${rows}
        <div class="clay-card" style="padding:18px 34px;border-radius:999px;background:rgba(255,216,77,0.16);border:2px solid #FFD84D;color:#FFE57F;font-size:24px;font-weight:900;opacity:${p >= 0.6 ? 1 : 0.28};">
          ${note}
        </div>
      </div>`;
  }

  /* ---- ENGINE: TRAFFIC FUNNEL FILTER SIM (Data Sieve / Row Shrinker) ---- */
  function renderTrafficFunnelFilterSim(data, p = 0.5) {
    const c = dynCtx(data);
    const tag = esc(data.tag || "STAGE FUNNEL");
    const stages = Array.isArray(data.stages) && data.stages.length ? data.stages.slice(0, 4) : [
      { label: "Raw Input", count: "100%", dots: 10 },
      { label: "Clean & Filter", count: "60%", dots: 7 },
      { label: c.label.slice(0, 22), count: "20%", dots: 4 },
      { label: "Final Output ✓", count: "Ready!", dots: 0 },
    ];
    const active = Math.min(stages.length - 1, Math.floor(p * stages.length * 0.999));
    const widths = [890, 720, 550, 400];
    const bgs = [
      "linear-gradient(145deg,#3B82F6,#1D4ED8)",
      "linear-gradient(145deg,#7C3AED,#5B21B6)",
      "linear-gradient(145deg,#F59E0B,#B45309)",
      "linear-gradient(145deg,#5CE6BC,#1FA87E)",
    ];
    const arrowCols = ["#7DD3FC", "#C4B5FD", "#FFD84D"];
    const blocks = stages.map((st, i) => {
      const w = widths[i] || 400;
      const isLast = i === stages.length - 1;
      const isNow = i === active;
      const visible = i <= active;
      const dotCount = typeof st.dots === "number" ? Math.max(0, Math.min(12, st.dots)) : (isLast ? 0 : Math.max(2, 10 - i * 3));
      const dotRow = dotCount > 0 ? `<div style="font-size:26px;letter-spacing:6px;margin-top:8px;opacity:0.9;">${"● ".repeat(dotCount).trim()}</div>` : "";
      const arrow = !isLast ? `<div style="font-size:30px;color:${visible ? arrowCols[i % arrowCols.length] : "rgba(255,255,255,0.2)"};font-weight:900;line-height:0.9;">▼</div>` : "";
      return `
        <div class="clay-card" style="width:${w}px;max-width:100%;background:${bgs[i % bgs.length]};color:${isLast ? "#05281C" : "#FFFFFF"};padding:${isLast ? 26 : 24}px 24px;text-align:center;border-radius:30px;border:2px solid rgba(255,255,255,${isNow ? 0.55 : 0.2});box-shadow:0 20px 38px rgba(0,0,0,0.42)${isLast && visible ? ",0 0 42px rgba(92,230,188,0.48)" : ""};opacity:${visible ? 1 : 0.28};transform:scale(${isNow ? 1.04 : 0.99});">
          <div style="font-size:${isLast ? 33 : 30}px;font-weight:900;line-height:1.15;">${esc(st.label || "")}${!isLast && st.count ? ` — ${esc(st.count)}` : ""}</div>
          ${isLast && st.count ? `<div style="font-size:22px;font-weight:800;margin-top:6px;">${esc(st.count)}</div>` : dotRow}
        </div>${arrow}`;
    }).join("");

    return `
      <div style="width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;padding:12px;">
        <div class="clay-pill" style="background:rgba(56,189,248,0.16);border:2px solid #38BDF8;color:#7DD3FC;font-size:21px;font-weight:900;letter-spacing:1.3px;padding:10px 26px;margin-bottom:6px;">${tag}</div>
        ${blocks}
      </div>`;
  }

  /* ---- ENGINE: BALANCE SEESAW SIM (Trade-off Tilting Clay Beam) ---- */
  function renderBalanceSeesawSim(data, p = 0.5) {
    const c = dynCtx(data);
    const tag = esc(data.tag || "TRADE-OFF BALANCE");
    const leftIco = esc(data.left_ico || "⚡");
    const leftTitle = esc(data.left_title || (c.isVs ? c.sideA : "Option A"));
    const leftSub = esc(data.left_sub || "Key strength");
    const rightIco = esc(data.right_ico || "🛡️");
    const rightTitle = esc(data.right_title || (c.isVs ? c.sideB : "Option B"));
    const rightSub = esc(data.right_sub || "Key trade-off");
    const fulcrum = esc(data.fulcrum || c.label.toUpperCase().slice(0, 18));
    const note = esc(data.note || c.shortSpoken.slice(0, 56));

    // Smoothly tilt beam from +4deg → -11deg as progress advances (or flip if right_wins)
    const dir = data.right_wins ? 1 : -1;
    const ease = Math.min(1, Math.max(0, p * 1.4));
    const deg = Number((dir * (-3 + 14 * ease)).toFixed(2));
    const counter = Number((-deg).toFixed(2));

    return `
      <div style="width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:26px;padding:12px;">
        <div class="clay-pill" style="background:rgba(255,216,77,0.16);border:2px solid #FFD84D;color:#FFD84D;font-size:21px;font-weight:900;letter-spacing:1.3px;padding:10px 26px;">${tag}</div>
        <div style="position:relative;width:900px;max-width:100%;height:430px;display:flex;align-items:center;justify-content:center;">
          <div style="position:relative;width:820px;max-width:96%;height:24px;border-radius:999px;background:linear-gradient(90deg,#5CE6BC,#FFD84D,#FF6B57);transform:rotate(${deg}deg);box-shadow:0 16px 32px rgba(0,0,0,0.48);">
            <div class="clay-card" style="position:absolute;left:-16px;bottom:28px;width:296px;padding:24px 20px;border-radius:32px;background:linear-gradient(145deg,#0E3D31,#07231C);border:3px solid #5CE6BC;text-align:center;transform:rotate(${counter}deg);box-shadow:0 20px 38px rgba(0,0,0,0.46)${!data.right_wins ? ",0 0 32px rgba(92,230,188,0.34)" : ""};">
              <div style="font-size:52px;line-height:1.05;">${leftIco}</div>
              <div style="font-size:28px;font-weight:900;color:#5CE6BC;margin-top:8px;">${leftTitle}</div>
              <div style="font-size:20px;color:#A7F3D0;margin-top:6px;">${leftSub}</div>
            </div>
            <div class="clay-card" style="position:absolute;right:-16px;bottom:28px;width:296px;padding:24px 20px;border-radius:32px;background:linear-gradient(145deg,#4E1515,#2C0B0B);border:3px solid #FF6B57;text-align:center;transform:rotate(${counter}deg);box-shadow:0 20px 38px rgba(0,0,0,0.46)${data.right_wins ? ",0 0 32px rgba(255,107,87,0.34)" : ""};">
              <div style="font-size:52px;line-height:1.05;">${rightIco}</div>
              <div style="font-size:28px;font-weight:900;color:#FCA5A5;margin-top:8px;">${rightTitle}</div>
              <div style="font-size:20px;color:#FECACA;margin-top:6px;">${rightSub}</div>
            </div>
          </div>
          <div style="position:absolute;bottom:42px;width:0;height:0;border-left:66px solid transparent;border-right:66px solid transparent;border-bottom:118px solid #FFD84D;filter:drop-shadow(0 16px 28px rgba(255,216,77,0.38));"></div>
          <div style="position:absolute;bottom:10px;font-size:22px;font-weight:900;color:#FFD84D;letter-spacing:0.8px;">${fulcrum}</div>
        </div>
        <div class="clay-card" style="background:rgba(255,255,255,0.09);border:2px solid rgba(255,255,255,0.22);padding:20px 34px;border-radius:26px;font-size:25px;font-weight:800;color:#F8FAFC;text-align:center;opacity:${p >= 0.45 ? 1 : 0.35};">
          ${note}
        </div>
      </div>`;
  }

  /* ---- ENGINE: SNAPSHOT TIME STRIP SIM (Time Travel / Version Restore) ---- */
  function renderSnapshotTimeStripSim(data, p = 0.5) {
    const c = dynCtx(data);
    const tag = esc(data.tag || "VERSION TIMELINE");
    const snaps = Array.isArray(data.snapshots) && data.snapshots.length ? data.snapshots.slice(0, 4) : [
      { label: "v1 • Start", sub: "Baseline", state: "past" },
      { label: `⏪ ${c.label.slice(0, 12)}`, sub: "Checkpoint ✓", state: "target" },
      { label: "v3 • Issue", sub: "Rolled back", state: "bad" },
      { label: "NOW", sub: "Healthy ✓", state: "now" },
    ];
    const cmd = esc(data.command || c.shortSpoken.slice(0, 46));
    const note = esc(data.note || "");
    const active = Math.min(snaps.length - 1, Math.floor(p * snaps.length * 0.999));

    const cards = snaps.map((sn, i) => {
      const st = sn.state || "past";
      const isNow = i === active;
      let bg = "rgba(255,255,255,0.08)", bd = "2px solid rgba(255,255,255,0.16)", col = "#94A3B8", subCol = "#E2E8F0", glow = "none";
      if (st === "target") {
        bg = "linear-gradient(145deg,#FFD84D,#F5B824)"; bd = "2px solid #FFF0B3"; col = "#231D08"; subCol = "#231D08"; glow = "0 0 34px rgba(255,216,77,0.55)";
      } else if (st === "bad") {
        bg = "rgba(239,68,68,0.22)"; bd = "2px dashed #FF5A4E"; col = "#FCA5A5"; subCol = "#FECACA";
      } else if (st === "now") {
        bg = "rgba(92,230,188,0.18)"; bd = "2.5px solid #5CE6BC"; col = "#5CE6BC"; subCol = "#A7F3D0"; glow = isNow ? "0 0 30px rgba(92,230,188,0.42)" : "none";
      }
      return `
        <div class="clay-card" style="padding:24px 12px;border-radius:24px;background:${bg};border:${bd};text-align:center;box-shadow:${glow !== "none" ? glow : "0 14px 26px rgba(0,0,0,0.32)"};transform:scale(${st === "target" || isNow ? 1.07 : 0.98});opacity:${i <= active || st === "target" ? 1 : 0.42};">
          <div style="font-size:23px;font-weight:900;color:${col};line-height:1.2;">${esc(sn.label || "")}</div>
          <div style="font-size:19px;font-weight:800;color:${subCol};margin-top:8px;">${esc(sn.sub || "")}</div>
        </div>`;
    }).join("");

    const barPct = Math.max(12, Math.min(100, Math.round(p * 100)));
    return `
      <div style="width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:28px;padding:12px;">
        <div class="clay-pill" style="background:rgba(164,148,255,0.18);border:2px solid #A494FF;color:#C4B5FD;font-size:21px;font-weight:900;letter-spacing:1.3px;padding:10px 26px;">${tag}</div>
        <div class="clay-card" style="width:940px;max-width:100%;background:linear-gradient(145deg,#141B2E,#0B0F1A);border:3px solid rgba(164,148,255,0.35);border-radius:36px;padding:34px 24px;">
          <div style="display:grid;grid-template-columns:repeat(${snaps.length},1fr);gap:14px;align-items:center;">
            ${cards}
          </div>
          <div style="height:10px;border-radius:999px;background:rgba(255,255,255,0.12);margin-top:28px;overflow:hidden;">
            <div style="width:${barPct}%;height:100%;border-radius:999px;background:linear-gradient(90deg,#64748B,#FFD84D,#FF5A4E,#5CE6BC);box-shadow:0 0 18px rgba(92,230,188,0.5);"></div>
          </div>
        </div>
        <div class="clay-card" style="width:920px;max-width:100%;background:#131626;border:2.5px solid #5CE6BC;border-radius:26px;padding:22px 28px;font-family:Consolas,monospace;font-size:24px;font-weight:900;color:#7CF5D0;text-align:center;opacity:${p >= 0.45 ? 1 : 0.35};">
          ${cmd}
        </div>
        ${note ? `<div style="font-size:23px;font-weight:800;color:#FFE57F;text-align:center;">${note}</div>` : ""}
      </div>`;
  }

  /* ---- ENGINE: AI AGENT LOOP (REASON → ACT → OBSERVE PROGRESSIVE!) ---- */
  /* ---- ENGINE 1: MENTAL MODEL FLOW SIM (How to Think! Animated Arrow Journey) ---- */
  function renderMentalModelFlowSim(data, p = 0.5) {
    const steps = Array.isArray(data.steps) && data.steps.length ? data.steps.slice(0, 4) : [
      { ico: "🤔", tag: "1. UNDERSTAND", title: "What is asked?", sub: "Find exact input, rule & output" },
      { ico: "🧩", tag: "2. BREAK DOWN", title: "Split into small parts", sub: "Solve 1 simple piece at a time" },
      { ico: "🔑", tag: "3. PATTERN", title: "Spot the core trick", sub: "Match the right rule or join" },
      { ico: "🚀", tag: "4. SOLUTION", title: "Write clean logic", sub: "Verify output on edge cases" },
    ];
    const active = Math.min(steps.length - 1, Math.floor(p * steps.length * 0.999));
    const colors = ["#38BDF8", "#A494FF", "#FFD84D", "#5CE6BC"];
    const blocks = steps.map((s, i) => {
      const isNow = i === active;
      const done = i < active;
      const col = colors[i % colors.length];
      const arrowPct = isNow ? Math.round(((p * steps.length) % 1) * 100) : (done ? 100 : 0);
      const arrow = i < steps.length - 1 ? `
        <div style="position:relative;height:48px;width:100%;display:flex;align-items:center;justify-content:center;">
          <div style="width:6px;height:48px;border-radius:999px;background:rgba(255,255,255,0.14);overflow:hidden;position:relative;">
            <div style="width:100%;height:${arrowPct}%;background:${col};box-shadow:0 0 14px ${col};"></div>
          </div>
          <span style="position:absolute;bottom:-6px;font-size:28px;color:${done || isNow ? col : "rgba(255,255,255,0.25)"};font-weight:900;">▼</span>
        </div>` : "";
      return `
        <div class="clay-card" style="width:880px;display:grid;grid-template-columns:92px 1fr auto;align-items:center;gap:22px;padding:22px 28px;border-radius:30px;background:${isNow ? "linear-gradient(145deg,#273052,#192038)" : done ? "linear-gradient(145deg,#192736,#121B28)" : "rgba(255,255,255,0.06)"};border:3px solid ${isNow ? col : done ? "rgba(92,230,188,0.45)" : "rgba(255,255,255,0.12)"};box-shadow:${isNow ? `0 0 36px ${col}55,0 18px 34px rgba(0,0,0,0.45)` : "0 12px 24px rgba(0,0,0,0.3)"};opacity:${i <= active ? 1 : 0.32};transform:scale(${isNow ? 1.03 : 1});">
          <div style="width:82px;height:82px;border-radius:24px;background:${isNow ? col : "rgba(255,255,255,0.1)"};display:flex;align-items:center;justify-content:center;font-size:44px;box-shadow:inset 2px 3px 6px rgba(255,255,255,0.3);">${esc(s.ico || "💡")}</div>
          <div>
            <div style="font-size:18px;font-weight:900;color:${isNow ? col : "#94A3B8"};letter-spacing:0.6px;">${esc(s.tag || `STEP ${i + 1}`)}</div>
            <div style="font-size:30px;font-weight:900;color:#FFFFFF;margin-top:2px;">${esc(s.title)}</div>
            <div style="font-size:21px;font-weight:700;color:#CBD5E1;margin-top:3px;">${esc(s.sub || "")}</div>
          </div>
          <div style="font-size:20px;font-weight:900;padding:8px 16px;border-radius:999px;background:${isNow ? col : done ? "#5CE6BC" : "rgba(255,255,255,0.1)"};color:${isNow || done ? "#071E16" : "#CBD5E1"};white-space:nowrap;">${isNow ? "● THINK" : done ? "✓ DONE" : "NEXT"}</div>
        </div>${arrow}`;
    }).join("");
    return `
      <div style="width:940px;display:flex;flex-direction:column;align-items:center;">
        ${blocks}
        ${data.note ? `<div class="clay-card" style="margin-top:22px;padding:14px 28px;border-radius:999px;background:rgba(255,216,77,0.16);border:2px solid #FFD84D;color:#FFE57F;font-size:22px;font-weight:900;">💡 ${esc(data.note)}</div>` : ""}
      </div>`;
  }

  /* ---- ENGINE 2: SQL EXECUTION ORDER SIM (You Write vs DB Actually Runs!) ---- */
  function renderSqlExecutionOrderSim(data, p = 0.5) {
    const writeOrder = Array.isArray(data.write_order) && data.write_order.length ? data.write_order : ["SELECT", "FROM", "JOIN", "WHERE", "GROUP BY", "ORDER BY"];
    const runOrder = Array.isArray(data.run_order) && data.run_order.length ? data.run_order : [
      { clause: "FROM", rows: "4 rows" },
      { clause: "JOIN", rows: "16 rows" },
      { clause: "ON a < b", rows: "6 rows ✓" },
      { clause: "SELECT", rows: "+ date gap" },
      { clause: "ORDER BY", rows: "Sorted ✓" },
    ];
    const active = Math.min(runOrder.length - 1, Math.floor(p * runOrder.length * 0.999));
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div style="display:grid;grid-template-columns:1fr 64px 1.25fr;align-items:center;gap:12px;">
          <div class="clay-card" style="background:linear-gradient(145deg,#1B2238,#111626);border:2.5px solid rgba(164,148,255,0.35);padding:22px;border-radius:28px;">
            <div style="font-size:20px;font-weight:900;color:#C4B5FD;margin-bottom:14px;text-align:center;">✍️ YOU WRITE</div>
            <div style="display:flex;flex-direction:column;gap:10px;">
              ${writeOrder.slice(0, 6).map((c, i) => `
                <div style="padding:13px 16px;border-radius:16px;background:rgba(255,255,255,0.08);font-family:Consolas,monospace;font-size:22px;font-weight:900;color:#E2E8F0;display:flex;justify-content:space-between;">
                  <span>${esc(c)}</span><span style="color:#64748B;">#${i + 1}</span>
                </div>`).join("")}
            </div>
          </div>
          <div style="text-align:center;font-size:44px;color:#FFD84D;font-weight:900;transform:translateX(${Math.round(Math.sin(p * Math.PI * 6) * 5)}px);">➜</div>
          <div class="clay-card" style="background:linear-gradient(145deg,#112622,#0A1815);border:3px solid #5CE6BC;padding:22px;border-radius:28px;">
            <div style="font-size:20px;font-weight:900;color:#5CE6BC;margin-bottom:14px;text-align:center;">⚡ DB ACTUALLY RUNS</div>
            <div style="display:flex;flex-direction:column;gap:10px;">
              ${runOrder.slice(0, 6).map((r, i) => {
                const isNow = i === active;
                const done = i < active;
                const cl = typeof r === "object" ? (r.clause || "") : String(r);
                const cnt = typeof r === "object" ? (r.rows || "") : "";
                return `
                  <div style="padding:13px 16px;border-radius:16px;display:flex;justify-content:space-between;align-items:center;font-family:Consolas,monospace;font-size:22px;font-weight:900;background:${isNow ? "#FFD84D" : done ? "rgba(92,230,188,0.22)" : "rgba(255,255,255,0.06)"};color:${isNow ? "#231D08" : done ? "#A7F3D0" : "rgba(255,255,255,0.45)"};transform:scale(${isNow ? 1.04 : 1});box-shadow:${isNow ? "0 0 22px rgba(255,216,77,0.45)" : "none"};">
                    <span>${isNow ? "▸ " : `${i + 1}. `}${esc(cl)}</span>
                    <span style="font-size:18px;font-family:Inter,sans-serif;">${esc(cnt)}</span>
                  </div>`;
              }).join("")}
            </div>
          </div>
        </div>
        <div class="clay-card" style="background:rgba(255,216,77,0.14);border:2px solid #FFD84D;padding:16px 26px;border-radius:999px;font-size:22px;font-weight:900;color:#FFE57F;text-align:center;">
          ${esc(data.note || "🎯 Active Step: " + ((runOrder[active] && runOrder[active].clause) || "") + " — rows shrink before SELECT runs!")}
        </div>
      </div>`;
  }

  /* ---- ENGINE 3: CODE BUILDER WALKTHROUGH SIM (Block-by-Block How to Write It!) ---- */
  function renderCodeBuilderWalkthroughSim(data, p = 0.5) {
    const ctx = dynCtx(data);
    const isPy = Boolean(data.is_python);
    const blocks = Array.isArray(data.blocks) && data.blocks.length ? data.blocks.slice(0, 4) : [
      { label: "STEP 1 • Start Clean", code: `-- ${ctx.title.slice(0, 32)}`, why: "Define clear input grain" },
      { label: "STEP 2 • Core Logic", code: `-- ${ctx.label.slice(0, 32)}`, why: "Apply exact rule" },
      { label: "STEP 3 • Verify Output", code: "-- Check counts & edge cases", why: "Zero silent bugs ✓" },
    ];
    const vis = Math.max(1, Math.min(blocks.length, Math.ceil(p * (blocks.length + 0.25))));
    const items = blocks.map((b, i) => {
      const shown = i < vis;
      const isNow = i === vis - 1;
      const arrow = i < blocks.length - 1 ? `<div style="text-align:center;font-size:28px;color:${i < vis - 1 ? "#5CE6BC" : "rgba(255,255,255,0.2)"};font-weight:900;margin:-4px 0;">↓</div>` : "";
      return `
        <div class="clay-card" style="width:920px;border-radius:26px;padding:18px 26px;background:${isNow ? "linear-gradient(145deg,#1D2542,#12172B)" : "linear-gradient(145deg,#14192B,#0D101D)"};border:3px solid ${isNow ? "#FFD84D" : shown ? "rgba(92,230,188,0.45)" : "rgba(255,255,255,0.08)"};opacity:${shown ? 1 : 0.22};transform:scale(${isNow ? 1.02 : 1});box-shadow:${isNow ? "0 0 28px rgba(255,216,77,0.28)" : "none"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
            <span style="font-size:19px;font-weight:900;color:${isNow ? "#FFD84D" : "#7CF5D0"};">${esc(b.label || `BLOCK ${i + 1}`)}</span>
            <span style="font-size:17px;font-weight:800;color:#CBD5E1;background:rgba(255,255,255,0.08);padding:5px 14px;border-radius:999px;">WHY: ${esc(b.why || "")}</span>
          </div>
          <div style="font-family:Consolas,monospace;font-size:25px;font-weight:800;color:#F8FAFC;background:#0A0D18;padding:14px 18px;border-radius:16px;border-left:5px solid ${isNow ? "#FFD84D" : "#5CE6BC"};">
            ${_highlightCode(b.code || "", isPy)}
          </div>
        </div>${arrow}`;
    }).join("");
    const preview = data.preview || `Live Result: ${ctx.title.slice(0, 30)} → verified ✓`;
    return `
      <div style="width:940px;display:flex;flex-direction:column;align-items:center;gap:12px;">
        ${items}
        <div class="clay-card" style="width:920px;margin-top:10px;padding:16px 26px;border-radius:22px;background:${vis === blocks.length ? "linear-gradient(145deg,#0F4436,#082820)" : "rgba(15,45,37,0.5)"};border:2.5px solid #5CE6BC;color:#A7F3D0;font-size:22px;font-weight:900;text-align:center;">
          ${esc(preview)}
        </div>
      </div>`;
  }

  /* ---- ENGINE 4: ARROW PIPELINE TRACE SIM (Animated Single-Row Journey!) ---- */
  function renderArrowPipelineTraceSim(data, p = 0.5) {
    const ctx = dynCtx(data);
    const stations = Array.isArray(data.stations) && data.stations.length ? data.stations.slice(0, 4) : [
      { title: "1. Input", val: ctx.title.slice(0, 22), badge: "START" },
      { title: "2. Core Step", val: ctx.label.slice(0, 22), badge: "ACTIVE" },
      { title: "3. Validate", val: "Check rules & quality", badge: "SAFE" },
      { title: "4. Output", val: "Final clean result", badge: "✓ DONE" },
    ];
    const active = Math.min(stations.length - 1, Math.floor(p * stations.length * 0.999));
    const pktPct = Math.round(Math.min(1, p) * 100);
    const cols = ["#38BDF8", "#A494FF", "#FFD84D", "#5CE6BC"];
    const nodes = stations.map((st, i) => {
      const isNow = i === active;
      const done = i < active;
      const c = cols[i % cols.length];
      return `
        <div class="clay-card" style="padding:20px 24px;border-radius:26px;background:${isNow ? "linear-gradient(145deg,#262E4E,#171D34)" : "linear-gradient(145deg,#151B2E,#0D111E)"};border:3px solid ${isNow ? c : done ? "#5CE6BC" : "rgba(255,255,255,0.12)"};box-shadow:${isNow ? `0 0 30px ${c}55` : "none"};display:grid;grid-template-columns:1fr auto;align-items:center;gap:14px;">
          <div>
            <div style="font-size:20px;font-weight:900;color:${c};">${esc(st.title)}</div>
            <div style="font-family:Consolas,monospace;font-size:26px;font-weight:900;color:#FFFFFF;margin-top:4px;">${esc(st.val)}</div>
          </div>
          <div style="padding:8px 18px;border-radius:999px;font-size:20px;font-weight:900;background:${isNow ? c : done ? "#5CE6BC" : "rgba(255,255,255,0.1)"};color:${isNow || done ? "#071E16" : "#CBD5E1"};white-space:nowrap;">${esc(st.badge || (done ? "✓" : "WAIT"))}</div>
        </div>
        ${i < stations.length - 1 ? `<div style="display:flex;align-items:center;justify-content:center;gap:10px;height:42px;">
          <div style="width:6px;height:38px;background:rgba(255,255,255,0.16);border-radius:999px;overflow:hidden;"><div style="width:100%;height:${done ? 100 : isNow ? Math.round(((p * stations.length) % 1) * 100) : 0}%;background:${c};"></div></div>
          <span style="font-size:22px;font-weight:900;color:${done || isNow ? c : "rgba(255,255,255,0.2)"};">▼ ${isNow ? esc(data.packet || "row flowing...") : ""}</span>
        </div>` : ""}`;
    }).join("");
    return `
      <div style="width:920px;display:flex;flex-direction:column;gap:8px;">
        <div style="width:100%;height:14px;background:rgba(255,255,255,0.12);border-radius:999px;overflow:hidden;margin-bottom:14px;">
          <div style="width:${pktPct}%;height:100%;background:linear-gradient(90deg,#38BDF8,#A494FF,#FFD84D,#5CE6BC);box-shadow:0 0 18px #5CE6BC;"></div>
        </div>
        ${nodes}
      </div>`;
  }

  /* ---- ENGINE 5: TIPS, TRAPS & INTERVIEW TWIST CARDS SIM ---- */
  function renderTipsTrapsCardsSim(data, p = 0.5) {
    const cards = Array.isArray(data.cards) && data.cards.length ? data.cards.slice(0, 3) : [
      { kind: "trap", tag: "🚫 COMMON MISTAKE", title: "Using a.team != b.team", sub: "Removes self-matches, but KEEPS mirror duplicates (rcb-mi & mi-rcb)!" },
      { kind: "tip", tag: "💡 PRO TIP", title: "Always use a.team < b.team", sub: "Kills BOTH self-matches AND duplicates in one clean condition!" },
      { kind: "twist", tag: "🎯 INTERVIEW TWIST", title: "What if names duplicate?", sub: "Compare unique team_id (a.id < b.id) or dedup with DISTINCT first!" },
    ];
    const vis = Math.max(1, Math.min(cards.length, Math.ceil(p * (cards.length + 0.25))));
    const styles = {
      trap:  { bg: "linear-gradient(145deg,#4C1414,#2A0A0A)", border: "#FF5A4E", badge: "#FF5A4E", badgeTxt: "#FFFFFF" },
      tip:   { bg: "linear-gradient(145deg,#0E3D31,#07241C)", border: "#5CE6BC", badge: "#5CE6BC", badgeTxt: "#06261C" },
      twist: { bg: "linear-gradient(145deg,#473308,#291D04)", border: "#FFD84D", badge: "#FFD84D", badgeTxt: "#231D08" },
    };
    const rendered = cards.map((c, i) => {
      const k = styles[c.kind] ? c.kind : ["trap", "tip", "twist"][i % 3];
      const st = styles[k];
      const shown = i < vis;
      const isNow = i === vis - 1;
      return `
        <div class="clay-card" style="width:920px;padding:30px 34px;border-radius:32px;background:${st.bg};border:3.5px solid ${st.border};box-shadow:${isNow ? `0 0 38px ${st.border}55,0 20px 40px rgba(0,0,0,0.5)` : "0 14px 28px rgba(0,0,0,0.35)"};opacity:${shown ? 1 : 0.16};transform:translateY(${shown ? 0 : 28}px) scale(${isNow ? 1.03 : 1});">
          <div style="display:inline-block;padding:8px 20px;border-radius:999px;background:${st.badge};color:${st.badgeTxt};font-size:20px;font-weight:900;margin-bottom:14px;">${esc(c.tag || k.toUpperCase())}</div>
          <div style="font-size:34px;font-weight:900;color:#FFFFFF;line-height:1.2;">${esc(c.title)}</div>
          <div style="font-size:24px;font-weight:700;color:#E2E8F0;margin-top:10px;line-height:1.38;">${esc(c.sub || "")}</div>
        </div>`;
    }).join("");
    return `<div style="width:940px;display:flex;flex-direction:column;align-items:center;gap:24px;">${rendered}</div>`;
  }

  /* ---- ENGINE: SELF-JOIN MATRIX SIM (100% Dynamic N×N Progressive Pair Filter!) ---- */
  function renderSelfJoinMatrixSim(data, p = 0.5) {
    const rawItems = Array.isArray(data.items) && data.items.length ? data.items.slice(0, 5) : ["A", "B", "C", "D"];
    const items = rawItems.map((x) => String(x));
    const n = items.length;
    const cond = data.cond || "a < b";
    const sorted = [...items].sort((x, y) => x.localeCompare(y));
    const showSelfCut = p >= 0.22;
    const showDupCut = p >= 0.48;
    const keptReveal = p >= 0.62 ? Math.min(1, (p - 0.62) / 0.34) : 0;
    const totalKept = (n * (n - 1)) / 2;
    const totalSelf = n;
    const totalDup = (n * (n - 1)) / 2;
    let pairNum = 0;
    const cellRows = sorted.map((a, r) => {
      const cells = sorted.map((b, c) => {
        if (r === c) {
          const cut = showSelfCut;
          return `<td style="padding:${n >= 5 ? 14 : 20}px 6px;border-radius:18px;text-align:center;font-weight:900;font-size:${n >= 5 ? 17 : 20}px;${
            cut
              ? "background:rgba(239,68,68,0.22);border:3px dashed #EF4444;color:#FCA5A5;"
              : "background:rgba(255,255,255,0.10);color:#E2E8F0;"
          }">${cut ? "✕ SELF" : esc(`${a}-${b}`)}</td>`;
        }
        if (r > c) {
          const cut = showDupCut;
          return `<td style="padding:${n >= 5 ? 14 : 20}px 6px;border-radius:18px;text-align:center;font-weight:900;font-size:${n >= 5 ? 17 : 20}px;${
            cut
              ? "background:rgba(245,158,11,0.14);border:2px dashed #F59E0B;color:#FDE68A;opacity:0.55;"
              : "background:rgba(255,255,255,0.10);color:#E2E8F0;"
          }">${cut ? "↻ DUP" : esc(`${a}-${b}`)}</td>`;
        }
        pairNum += 1;
        const myIdx = pairNum;
        const lit = keptReveal > 0 && myIdx <= Math.ceil(keptReveal * totalKept);
        return `<td style="padding:${n >= 5 ? 14 : 20}px 6px;border-radius:18px;text-align:center;font-weight:900;font-size:${n >= 5 ? 16 : 19}px;${
          lit
            ? "background:linear-gradient(145deg,#5CE6BC,#1FA87E);color:#05281C;box-shadow:0 10px 22px rgba(31,168,126,0.42);"
            : "background:rgba(255,255,255,0.11);color:#F8FAFC;"
        }">${lit ? `✓ #${myIdx}<br>${esc(a)}-${esc(b)}` : esc(`${a}-${b}`)}</td>`;
      }).join("");
      return `<tr><th style="padding:12px;border-radius:16px;background:#1E293B;color:#FFD84D;font-size:22px;font-weight:900;">${esc(a)}</th>${cells}</tr>`;
    }).join("");
    return `
      <div style="width:940px;display:flex;flex-direction:column;align-items:center;gap:22px;">
        <div class="clay-card" style="width:100%;background:linear-gradient(145deg,#141B2D,#0C101C);border:3px solid rgba(164,148,255,0.38);padding:24px;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:23px;font-weight:900;color:#7CF5D0;">${n}×${n} = ${n * n} Total Pairs</span>
            <span style="font-size:21px;font-weight:900;background:#FFD84D;color:#231D08;padding:6px 18px;border-radius:999px;">ON ${esc(cond)}</span>
          </div>
          <table style="border-collapse:separate;border-spacing:10px;width:100%;">
            <tr><th style="padding:12px;border-radius:16px;background:#1E293B;color:#A494FF;font-size:20px;">a \\ b</th>${sorted.map((h) => `<th style="padding:12px;border-radius:16px;background:#1E293B;color:#FFD84D;font-size:22px;font-weight:900;">${esc(h)}</th>`).join("")}</tr>
            ${cellRows}
          </table>
        </div>
        <div style="display:flex;gap:14px;flex-wrap:wrap;justify-content:center;font-size:22px;font-weight:900;">
          <span class="clay-card" style="background:#5CE6BC;color:#05281C;padding:12px 24px;border-radius:999px;">✓ ${totalKept} Kept (${esc(cond)})</span>
          <span class="clay-card" style="background:#7F1D1D;color:#FECACA;padding:12px 24px;border-radius:999px;">✕ ${totalSelf} Self Cut</span>
          <span class="clay-card" style="background:#78350F;color:#FDE68A;padding:12px 24px;border-radius:999px;">↻ ${totalDup} Dup Cut</span>
        </div>
      </div>`;
  }

  /* ---- ENGINE: FIXTURE / PAIR SCHEDULE SIM (100% Dynamic Progressive Cards!) ---- */
  function renderFixtureScheduleSim(data, p = 0.5) {
    let rows = Array.isArray(data.rows) && data.rows.length ? data.rows : [];
    if (!rows.length) {
      const items = (Array.isArray(data.items) && data.items.length ? data.items : ["A", "B", "C", "D"]).map(String).sort();
      const gap = Number(data.gap_days || 2);
      const base = String(data.start_label || "Day");
      let idx = 1;
      for (let i = 0; i < items.length; i++) {
        for (let j = i + 1; j < items.length; j++) {
          rows.push({ id: `M${idx}`, left: items[i], right: items[j], date: `${base} +${(idx - 1) * gap}d` });
          idx++;
        }
      }
    }
    const showRows = rows.slice(0, 8);
    const sep = data.sep || "vs";
    const vis = Math.max(1, Math.min(showRows.length, Math.ceil(p * (showRows.length + 0.35))));
    const cards = showRows.map((r, i) => {
      const shown = i < vis;
      const isNow = i === vis - 1;
      const id = r.id || `#${i + 1}`;
      const left = r.left || r.team_a || r.a || "A";
      const right = r.right || r.team_b || r.b || "B";
      const dt = r.date || r.match_date || r.slot || "";
      return `
        <div class="clay-card" style="display:grid;grid-template-columns:110px 1fr 220px;align-items:center;gap:14px;padding:18px 24px;border-radius:26px;background:${isNow ? "linear-gradient(145deg,#252D4A,#181F36)" : "linear-gradient(145deg,#1B233B,#111728)"};border:3px solid ${isNow ? "#FFD84D" : "rgba(255,255,255,0.12)"};opacity:${shown ? 1 : 0.14};transform:scale(${isNow ? 1.03 : 1});box-shadow:${isNow ? "0 0 28px rgba(255,216,77,0.35)" : "0 12px 24px rgba(0,0,0,0.35)"};">
          <div style="background:${isNow ? "#FFD84D" : "#5CE6BC"};color:#07241A;font-weight:900;font-size:23px;padding:9px 12px;border-radius:16px;text-align:center;">${esc(id)}</div>
          <div style="font-size:30px;font-weight:900;text-align:center;color:#FFFFFF;">${esc(left)} <span style="color:#FF8E72;font-size:24px;margin:0 8px;">${esc(sep)}</span> ${esc(right)}</div>
          <div style="font-size:25px;font-weight:900;color:#FFD84D;text-align:right;white-space:nowrap;">${esc(dt)}</div>
        </div>`;
    }).join("");
    return `
      <div style="width:920px;display:flex;flex-direction:column;gap:16px;">
        ${cards}
        ${data.footer ? `<div class="clay-card" style="padding:14px 24px;border-radius:999px;background:rgba(92,230,188,0.16);border:2px solid #5CE6BC;color:#A7F3D0;font-size:23px;font-weight:900;text-align:center;">${esc(data.footer)}</div>` : ""}
      </div>`;
  }

  /* ---- ENGINE: SQL FORMULA STEP SIM (100% Dynamic Progressive Evaluator!) ---- */
  function renderSqlFormulaStepSim(data, p = 0.5) {
    const formula = data.formula || "(ROW_NUMBER() - 1) × 2 days";
    const headers = Array.isArray(data.headers) && data.headers.length === 3 ? data.headers : ["STEP", "EVALUATION", "OUTPUT"];
    const rows = Array.isArray(data.rows) && data.rows.length ? data.rows.slice(0, 6) : [
      ["rn = 1", "(1 − 1) × 2 = +0d", "Day 0 ✓"],
      ["rn = 2", "(2 − 1) × 2 = +2d", "Day +2 ✓"],
      ["rn = 3", "(3 − 1) × 2 = +4d", "Day +4 ✓"],
      ["rn = 4", "(4 − 1) × 2 = +6d", "Day +6 ✓"],
      ["rn = 5", "(5 − 1) × 2 = +8d", "Day +8 ✓"],
      ["rn = 6", "(6 − 1) × 2 = +10d", "Day +10 ✓"],
    ];
    const active = Math.min(rows.length - 1, Math.floor(p * rows.length * 0.999));
    return `
      <div style="width:920px;display:flex;flex-direction:column;gap:18px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#FFD84D,#F5B824);color:#231D08;padding:18px 28px;border-radius:26px;font-family:Consolas,monospace;font-size:27px;font-weight:900;text-align:center;">
          ${esc(formula)}
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#13192B,#0B0F1A);border:3px solid rgba(164,148,255,0.35);padding:22px 26px;display:flex;flex-direction:column;gap:12px;">
          <div style="display:grid;grid-template-columns:140px 1fr 220px;gap:14px;padding:10px 18px;font-size:20px;font-weight:900;color:#A494FF;text-transform:uppercase;">
            <span>${esc(headers[0])}</span><span>${esc(headers[1])}</span><span style="text-align:right;">${esc(headers[2])}</span>
          </div>
          ${rows.map((r, i) => {
            const isNow = i === active;
            const done = i < active;
            return `<div style="display:grid;grid-template-columns:140px 1fr 220px;gap:14px;align-items:center;padding:16px 18px;border-radius:18px;font-size:24px;font-weight:900;background:${isNow ? "#FFD84D" : done ? "rgba(92,230,188,0.18)" : "rgba(255,255,255,0.06)"};color:${isNow ? "#231D08" : done ? "#A7F3D0" : "rgba(255,255,255,0.45)"};transform:scale(${isNow ? 1.02 : 1});">
              <span style="font-family:Consolas,monospace;">${esc(r[0])}</span>
              <span style="font-family:Consolas,monospace;">${esc(r[1])}</span>
              <span style="text-align:right;">${esc(r[2])}</span>
            </div>`;
          }).join("")}
        </div>
        ${data.note ? `<div style="text-align:center;font-size:23px;font-weight:800;color:#7CF5D0;">${esc(data.note)}</div>` : ""}
      </div>`;
  }

  function renderAgentLoop(data, p) {
    const steps = data.steps || [
      { label: "USER GOAL", title: "Analyze sales drop", icon: "🎯" },
      { label: "LLM PLAN", title: "Pick SQL Tool", icon: "🧠" },
      { label: "TOOL CALL", title: "Run Query on DWH", icon: "🔧" },
      { label: "OBSERVE & REPLY", title: "Verified Answer ✓", icon: "✅" },
    ];
    const active = Math.min(steps.length - 1, Math.floor(p * steps.length * 0.999));
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:26px;">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:28px;width:100%;">
          ${steps.slice(0, 4).map((st, i) => {
            const cls = i === active ? "clay-gold" : (i < active ? "clay-mint" : "clay-white");
            const bob = i === active ? Math.round(Math.sin(p * Math.PI * 6) * 6) : 0;
            return `
              <div class="clay-card ${cls}" style="padding:36px 26px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:12px;${popStyle(p, i * 0.08, 0.25)}transform:translateY(${bob}px) scale(${i === active ? 1.06 : 1});">
                <div style="font-size:52px;">${st.icon || "⚡"}</div>
                <div style="font-size:19px;font-weight:900;opacity:0.7;">0${i + 1} • ${esc(st.label)}</div>
                <div style="font-size:28px;font-weight:900;line-height:1.25;">${esc(st.title)}</div>
              </div>`;
          }).join("")}
        </div>
        <div class="clay-card" style="padding:20px 42px;background:rgba(0,0,0,0.34);border:2px solid #FFD84D;border-radius:999px;font-size:27px;font-weight:900;color:#FFD84D;">
          ↻ Loop runs until goal is verified!
        </div>
      </div>`;
  }

  /* ---- ENGINE: CACHE MISS -> DB -> POPULATE ---- */
  function renderCacheMiss(data, p) {
    const steps = Array.isArray(data.steps) && data.steps.length ? data.steps : [
      { title: "1. Cache MISS", sub: "Key not in Redis", bg: "linear-gradient(145deg,#FF7E66,#D63826)", fg: "#fff", brand: "redis" },
      { title: "2. Query DB", sub: "Fetch row (180ms)", bg: "linear-gradient(145deg,#FFFFFF,#E4ECF5)", fg: "#1C2438", brand: "postgresql" },
      { title: "3. Save to Cache", sub: "SET ttl=300s (4ms next!)", bg: "linear-gradient(145deg,#5CE6BC,#24A982)", fg: "#092B20", brand: "redis" },
    ];
    const active = Math.min(steps.length - 1, Math.floor(p * steps.length * 0.999));
    return `
      <div style="width:880px;display:flex;flex-direction:column;gap:28px;">
        ${steps.map((s, i) => `
          <div class="clay-card" style="padding:32px 38px;background:${s.bg || "linear-gradient(145deg,#FFFFFF,#E4ECF5)"};color:${s.fg || "#1C2438"};display:flex;align-items:center;gap:24px;${popStyle(p, i * 0.1, 0.28)}${i === active ? "transform:scale(1.04);box-shadow:0 0 46px rgba(255,216,77,0.5);" : ""}">
            ${logoTile(s.brand || "redis", 86)}
            <div>
              <div style="font-size:36px;font-weight:900;">${esc(s.title)}</div>
              <div style="font-size:24px;font-weight:700;opacity:0.84;margin-top:4px;">${esc(s.sub)}</div>
            </div>
          </div>
          ${i < steps.length - 1 ? `<div style="text-align:center;font-size:36px;font-weight:900;color:#FFD84D;">↓</div>` : ""}
        `).join("")}
      </div>`;
  }

  /* ---- ENGINE: KAFKA PARTITIONS (PRODUCER -> 3 PARTITIONS -> CONSUMERS) ---- */
  function renderKafkaPartitions(data, p) {
    const partitions = Array.isArray(data.partitions) && data.partitions.length ? data.partitions : [
      { label: "P-0", val: "off: 140" },
      { label: "P-1", val: "off: 177" },
      { label: "P-2", val: "off: 214" },
    ];
    const activeP = Math.min(partitions.length - 1, Math.floor(p * partitions.length * 0.999));
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:28px;">
        <div class="clay-card clay-white" style="width:680px;padding:28px 34px;display:flex;align-items:center;gap:22px;${popStyle(p, 0, 0.25)}">
          ${logoTile(data.brand || "kafka", 84)}
          <div><div style="font-size:34px;font-weight:900;">${esc(data.topic || "Topic: orders")}</div><div style="font-size:22px;opacity:0.75;">${esc(data.subtitle || `Key hashed across ${partitions.length} partitions`)}</div></div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(${partitions.length},1fr);gap:22px;width:100%;">
          ${partitions.map((pt, i) => `
            <div class="clay-card ${i === activeP ? "clay-gold" : "clay-sky"}" style="padding:32px 18px;text-align:center;${popStyle(p, 0.1 + i * 0.08, 0.25)}">
              <div style="font-size:24px;font-weight:900;">${esc(pt.label || `P-${i}`)}</div>
              <div style="font-family:Consolas,monospace;font-size:20px;font-weight:800;margin-top:10px;">${esc(pt.val || `off: ${140 + i * 37}`)}</div>
              <div style="font-size:20px;font-weight:800;margin-top:12px;">${i === activeP ? "● WRITING" : "READY"}</div>
            </div>`).join("")}
        </div>
        <div class="clay-card clay-mint" style="width:760px;padding:28px 34px;text-align:center;font-size:32px;font-weight:900;${popStyle(p, 0.35, 0.25)}">
          ${esc(data.footer || "✓ Consumer Group Reads in Parallel!")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: SCD TYPE 2 (HISTORY TRACKING) ---- */
  function renderScdType2(data, p) {
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:26px;font-family:Consolas,monospace;">
        <div style="text-align:center;font-family:'Inter',Arial,sans-serif;font-size:34px;font-weight:900;color:#FFD84D;">
          ${esc(data.heading || "SCD Type 2 • Keep Full History")}
        </div>
        <div class="clay-card" style="background:rgba(255,255,255,0.16);border:2px solid rgba(255,255,255,0.35);padding:28px 32px;color:#E8E4F2;${popStyle(p, 0.05, 0.28)}">
          <div style="font-size:22px;font-weight:900;color:#FF9E8A;margin-bottom:10px;">${esc(data.old_badge || "OLD ROW (EXPIRED)")}</div>
          <div style="font-size:25px;font-weight:700;">${esc(data.old_row || "user: Amit | city: Pune")}</div>
          <div style="font-size:23px;opacity:0.85;margin-top:6px;">${esc(data.old_meta || "valid_to: 2026-12-24 • is_current: false")}</div>
        </div>
        <div style="text-align:center;font-size:36px;font-weight:900;color:#7CF5D0;">${esc(data.arrow_label || "↓ Updated → Insert New Row")}</div>
        <div class="clay-card clay-mint" style="padding:30px 32px;${popStyle(p, 0.25, 0.28)}">
          <div style="font-size:22px;font-weight:900;margin-bottom:10px;">${esc(data.new_badge || "NEW ROW (CURRENT ✓)")}</div>
          <div style="font-size:26px;font-weight:900;">${esc(data.new_row || "user: Amit | city: Mumbai")}</div>
          <div style="font-size:23px;font-weight:800;margin-top:6px;">${esc(data.new_meta || "valid_to: 9999-12-31 • is_current: true")}</div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: SQL WINDOW FUNCTION (SLIDING WINDOW) ---- */
  function renderWindowFunc(data, p) {
    const cols = Array.isArray(data.cols) && data.cols.length >= 3 ? data.cols : ["Day", "Amount", "ROW_NUM"];
    const rows = Array.isArray(data.rows) && data.rows.length ? data.rows : [
      { c1: "Mon", c2: "₹100", c3: "#1" },
      { c1: "Tue", c2: "₹250", c3: "#2" },
      { c1: "Wed", c2: "₹180", c3: "#3" },
      { c1: "Thu", c2: "₹400", c3: "#4" },
    ];
    const active = Math.min(rows.length - 1, Math.floor(p * rows.length * 0.999));
    const grid = cols.length === 5 ? "1.1fr 1fr 0.7fr 0.75fr 0.85fr" : `repeat(${cols.length},1fr)`;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="code-card" style="width:100%;padding:22px 26px;">
          <div style="font-size:25px;font-weight:900;color:#FFD84D;text-align:center;">${esc(data.sql || "ROW_NUMBER() OVER (ORDER BY dt)")}</div>
        </div>
        <div class="dtable" style="width:100%;">
          <div class="dtable-row" style="grid-template-columns:${grid};background:rgba(255,255,255,0.16);color:#BFD4FF;font-size:${cols.length >= 5 ? 21 : 25}px;">
            ${cols.map(c => `<span>${esc(c)}</span>`).join("")}
          </div>
          ${rows.map((r, i) => {
            const cells = Array.isArray(r.cells) ? r.cells : [
              r.c1 ?? r.dt ?? "",
              r.c2 ?? (r.amt !== undefined ? "₹" + r.amt : ""),
              r.c3 ?? ("#" + (r.rn ?? i + 1)),
            ];
            return `
              <div class="dtable-row ${i === active ? "row-good" : ""}" style="grid-template-columns:${grid};font-size:${cols.length >= 5 ? 24 : 27}px;${i === active ? "transform:scale(1.03);" : ""}">
                ${cells.slice(0, cols.length).map((val, ci) => `<span style="font-weight:${ci >= 2 ? 900 : 700};color:${ci >= 2 && i === active ? "#FFD84D" : "#fff"};">${esc(val)}</span>`).join("")}
              </div>`;
          }).join("")}
        </div>
        ${data.note ? `<div class="clay-card clay-gold" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:24px;font-weight:900;">${esc(data.note)}</div>` : ""}
      </div>`;
  }

  /* ---- ENGINE: B-TREE INDEX LOOKUP ---- */
  function renderBtreeIndex(data, p) {
    const step = Math.min(2, Math.floor(p * 3 * 0.999));
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:26px;">
        <div class="clay-card ${step === 0 ? "clay-gold" : "clay-white"}" style="width:480px;padding:28px;text-align:center;font-size:32px;font-weight:900;${popStyle(p, 0, 0.25)}">
          ${esc(data.root || "Root: [ 100 | 500 ]")}
        </div>
        <div style="font-size:34px;font-weight:900;color:#FFD84D;">↙ &nbsp;&nbsp;&nbsp;&nbsp; ↘</div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:30px;width:100%;">
          <div class="clay-card ${step === 1 ? "clay-gold" : "clay-white"}" style="padding:28px;text-align:center;font-size:28px;font-weight:900;">
            ${esc(data.branch || "Branch [ 200 | 350 ]")}
          </div>
          <div class="clay-card clay-dim" style="padding:28px;text-align:center;font-size:26px;font-weight:700;">
            ${esc(data.skipped || "Skipped [ 600 | 900 ]")}
          </div>
        </div>
        <div style="font-size:34px;font-weight:900;color:#7CF5D0;">${esc(data.note || "↓ Found in O(log n)!")}</div>
        <div class="clay-card ${step === 2 ? "clay-mint" : "clay-white"}" style="width:620px;padding:30px;text-align:center;font-size:34px;font-weight:900;">
          ${esc(data.leaf || "✓ Leaf Row id = 342 (0.2ms!)")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: DNS LOOKUP FLOW ---- */
  function renderDnsLookup(data, p) {
    const hops = Array.isArray(data.hops) && data.hops.length ? data.hops : ["Browser Cache", "ISP Resolver", "Root Server (.)", "Authoritative NS → IP"];
    const active = Math.min(hops.length - 1, Math.floor(p * hops.length * 0.999));
    return `
      <div style="width:880px;display:flex;flex-direction:column;gap:22px;">
        ${hops.map((h, i) => `
          <div class="clay-card ${i === active ? "clay-gold" : (i < active ? "clay-mint" : "clay-white")}" style="padding:30px 36px;display:flex;justify-content:space-between;align-items:center;${popStyle(p, i * 0.08, 0.25)}">
            <span style="font-size:32px;font-weight:900;">${i + 1}. ${esc(h)}</span>
            <span style="font-size:22px;font-weight:900;padding:8px 20px;border-radius:999px;background:rgba(0,0,0,0.14);">${i < active ? "✓" : (i === active ? esc(data.active_badge || "LOOKUP") : "WAIT")}</span>
          </div>`).join("")}
      </div>`;
  }

  /* ---- ENGINE: RAG PIPELINE (DOCS -> EMBED -> VECTOR -> LLM) ---- */
  function renderRagPipeline(data, p) {
    const stages = Array.isArray(data.stages) && data.stages.length ? data.stages : [
      { ico: "📄", t: "1. Docs & Chunks", d: "Split PDFs into passages" },
      { ico: "🧬", t: "2. Embeddings", d: "Convert text → vectors" },
      { ico: "🧭", t: "3. Vector Search", d: "Fetch Top-3 relevant hits" },
      { ico: "✨", t: "4. Grounded LLM Answer", d: "Zero hallucination ✓" },
    ];
    const active = Math.min(stages.length - 1, Math.floor(p * stages.length * 0.999));
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:22px;">
        ${stages.map((s, i) => `
          <div class="clay-card ${i === active ? "clay-gold" : (i < active ? "clay-mint" : "clay-white")}" style="padding:28px 34px;display:flex;align-items:center;gap:24px;${popStyle(p, i * 0.08, 0.25)}">
            <div style="font-size:48px;">${esc(s.ico || "✨")}</div>
            <div>
              <div style="font-size:33px;font-weight:900;">${esc(s.t || s.title || "")}</div>
              <div style="font-size:23px;font-weight:700;opacity:0.8;">${esc(s.d || s.desc || "")}</div>
            </div>
          </div>`).join("")}
      </div>`;
  }

  /* ---- ENGINE: CQRS PATTERN (WRITE vs READ SPLIT) ---- */
  function renderCqrsPattern(data, p) {
    return `
      <div style="width:920px;display:flex;flex-direction:column;gap:26px;">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:24px;">
          <div class="clay-card clay-gold" style="padding:30px 24px;text-align:center;${popStyle(p, 0, 0.25)}">
            <div style="font-size:20px;font-weight:900;opacity:0.72;">${esc(data.write_tag || "COMMANDS (WRITE)")}</div>
            <div style="font-size:32px;font-weight:900;margin:12px 0;">${esc(data.write_cmd || "POST /order")}</div>
            <div style="display:flex;justify-content:center;margin:10px 0;">${logoTile(data.write_brand || "postgresql", 70)}</div>
            <div style="font-size:22px;font-weight:700;">${esc(data.write_sub || "Normalized Write DB")}</div>
          </div>
          <div class="clay-card clay-mint" style="padding:30px 24px;text-align:center;${popStyle(p, 0.14, 0.25)}">
            <div style="font-size:20px;font-weight:900;opacity:0.72;">${esc(data.read_tag || "QUERIES (READ)")}</div>
            <div style="font-size:32px;font-weight:900;margin:12px 0;">${esc(data.read_cmd || "GET /orders")}</div>
            <div style="display:flex;justify-content:center;margin:10px 0;">${logoTile(data.read_brand || "redis", 70)}</div>
            <div style="font-size:22px;font-weight:700;">${esc(data.read_sub || "Fast Read Projection")}</div>
          </div>
        </div>
        <div style="text-align:center;font-size:32px;font-weight:900;color:#FFD84D;">${esc(data.sync_label || "↙   Async Event Sync   ↘")}</div>
        <div class="clay-card clay-white" style="padding:26px 34px;display:flex;align-items:center;justify-content:center;gap:22px;${popStyle(p, 0.28, 0.25)}">
          ${logoTile(data.bus_brand || "kafka", 74)}
          <div>
            <div style="font-size:31px;font-weight:900;">${esc(data.bus_title || "Event Bus (Kafka)")}</div>
            <div style="font-size:22px;opacity:0.76;">${esc(data.bus_sub || "Decouples write load from 100k read QPS!")}</div>
          </div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: CIRCUIT BREAKER (RESILIENCE) ---- */
  function renderCircuitBreaker(data, p) {
    const states = Array.isArray(data.states) && data.states.length ? data.states : [
      { name: "CLOSED ✓", desc: "Traffic flows normally", bg: "linear-gradient(145deg,#5CE6BC,#24A982)", fg: "#092B20" },
      { name: "OPEN 🛑", desc: "Errors > 50% • Fail fast!", bg: "linear-gradient(145deg,#FF7E66,#D63826)", fg: "#FFFFFF" },
      { name: "HALF-OPEN ⏳", desc: "Test 10% canary requests", bg: "linear-gradient(145deg,#FFE472,#F5B824)", fg: "#241D06" },
    ];
    const active = Math.min(states.length - 1, Math.floor(p * states.length * 0.999));
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:26px;">
        ${states.map((s, i) => `
          <div class="clay-card" style="padding:36px 40px;background:${s.bg || "linear-gradient(145deg,#5CE6BC,#24A982)"};color:${s.fg || "#092B20"};display:flex;justify-content:space-between;align-items:center;${popStyle(p, i * 0.1, 0.25)}${i === active ? "transform:scale(1.05);box-shadow:0 0 48px rgba(255,216,77,0.52);" : "opacity:0.78;"}">
            <div>
              <div style="font-size:38px;font-weight:900;">${esc(s.name)}</div>
              <div style="font-size:24px;font-weight:700;opacity:0.86;margin-top:6px;">${esc(s.desc)}</div>
            </div>
            <div style="font-size:22px;font-weight:900;padding:10px 22px;border-radius:999px;background:rgba(0,0,0,0.16);">${i === active ? "● NOW" : "STATE"}</div>
          </div>`).join("")}
      </div>`;
  }

  /* ---- ENGINE: CONSISTENT HASHING RING ---- */
  function renderConsistentHashing(data, p) {
    const angle = Math.round(p * 260);
    const nodes = Array.isArray(data.nodes) && data.nodes.length === 4 ? data.nodes : ["Node A", "Node B", "Node C", "Node D"];
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:34px;">
        <div style="position:relative;width:540px;height:540px;border-radius:50%;border:18px solid rgba(124,245,208,0.45);box-shadow:0 0 48px rgba(124,245,208,0.22),inset 0 0 40px rgba(0,0,0,0.22);display:flex;align-items:center;justify-content:center;">
          <div style="text-align:center;">
            <div style="font-size:26px;font-weight:900;color:#FFD84D;">${esc(data.center_title || "HASH RING")}</div>
            <div style="font-size:21px;font-weight:700;opacity:0.82;margin-top:6px;">${esc(data.center_sub || "hash(key) % 360°")}</div>
          </div>
          <div class="clay-card clay-white" style="position:absolute;top:-42px;left:50%;transform:translateX(-50%);padding:16px 26px;font-size:24px;font-weight:900;z-index:5;">${esc(nodes[0])}</div>
          <div class="clay-card clay-mint" style="position:absolute;right:-68px;top:50%;transform:translateY(-50%);padding:16px 26px;font-size:24px;font-weight:900;z-index:5;">${esc(nodes[1])}</div>
          <div class="clay-card clay-sky" style="position:absolute;bottom:-42px;left:50%;transform:translateX(-50%);padding:16px 26px;font-size:24px;font-weight:900;z-index:5;">${esc(nodes[2])}</div>
          <div class="clay-card clay-gold" style="position:absolute;left:-68px;top:50%;transform:translateY(-50%);padding:16px 26px;font-size:24px;font-weight:900;z-index:5;">${esc(nodes[3])}</div>
          <div style="position:absolute;inset:24px;transform:rotate(${angle}deg);z-index:2;">
            <div style="width:38px;height:38px;border-radius:50%;background:#FFD84D;margin:0 auto;box-shadow:0 0 28px #FFD84D;"></div>
          </div>
        </div>
        <div class="clay-card" style="padding:20px 38px;background:rgba(0,0,0,0.34);font-size:26px;font-weight:900;color:#8CF5D3;">
          ${esc(data.footer || "Adding 1 node moves only 1/N keys! ✓")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: BLOOM FILTER (PROBABILISTIC LOOKUP) ---- */
  function renderBloomFilter(data, p) {
    const bits = Array.isArray(data.bits) && data.bits.length ? data.bits : [0, 1, 0, 1, 1, 0, 0, 0];
    const hi = Array.isArray(data.hi) && data.hi.length ? data.hi : [1, 3, 6];
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:34px;">
        <div class="clay-card clay-white" style="padding:26px 46px;font-size:34px;font-weight:900;${popStyle(p, 0, 0.2)}">
          ${esc(data.key_label || `Key: "user_9981" → Hashes [${hi.join(", ")}]`)}
        </div>
        <div style="font-size:34px;font-weight:900;color:#FFD84D;">↓ check bit array ↓</div>
        <div style="display:grid;grid-template-columns:repeat(${bits.length},1fr);gap:14px;width:100%;">
          ${bits.map((b, i) => {
            const hit = hi.includes(i);
            const bg = hit ? (b === 1 ? "#24A982" : "#E04836") : "rgba(255,255,255,0.18)";
            return `<div class="clay-card" style="padding:32px 0;text-align:center;font-size:40px;font-weight:900;background:${bg};color:#fff;${hit ? "transform:scale(1.1);box-shadow:0 0 26px rgba(255,216,77,0.65);" : ""}">
              <div>${b}</div>
              <div style="font-size:16px;font-weight:800;opacity:0.78;margin-top:4px;">#${i}</div>
            </div>`;
          }).join("")}
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#FF7E66,#D63826);color:#fff;padding:24px 42px;font-size:30px;font-weight:900;${popStyle(p, 0.2, 0.2)}">
          ${esc(data.result || "Bit #6 = 0! Skip 100GB disk read ⚡")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: APACHE ICEBERG / DELTA TIME TRAVEL ---- */
  /* ---- MILESTONE 100-1: SHARDING vs REPLICATION ---- */
  function renderShardingVsReplicationSim(data, p) {
    const showShard = p >= 0.45;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#13192B,#0B0F1A);border:3px solid #38BDF8;padding:24px 26px;color:#fff;opacity:${showShard ? "0.72" : "1"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.rep_title || "1. Read Replication (Scale Reads)")}</span>
            <span style="font-size:17px;font-weight:900;background:#38BDF8;color:#062033;padding:6px 14px;border-radius:999px;">SAME DATA COPIES</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 60px 1fr 1fr;gap:10px;align-items:center;text-align:center;font-size:19px;font-weight:900;">
            <div style="background:linear-gradient(145deg,#FFE472,#F5B824);color:#231D08;padding:16px 8px;border-radius:14px;">Primary<br/><small>(Writes)</small></div>
            <span style="font-size:26px;color:#38BDF8;">→</span>
            <div style="background:rgba(56,189,248,0.2);border:2px solid #38BDF8;padding:16px 8px;border-radius:14px;">Replica 1<br/><small>(Reads)</small></div>
            <div style="background:rgba(56,189,248,0.2);border:2px solid #38BDF8;padding:16px 8px;border-radius:14px;">Replica 2<br/><small>(Reads)</small></div>
          </div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:24px 26px;color:#fff;transform:scale(${showShard ? "1.02" : "0.98"});box-shadow:${showShard ? "0 0 42px rgba(92,230,188,0.38)" : "none"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.shard_title || "2. Horizontal Sharding (Scale Writes)")}</span>
            <span style="font-size:17px;font-weight:900;background:#5CE6BC;color:#092B20;padding:6px 14px;border-radius:999px;">SPLIT BY KEY ✓</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;text-align:center;font-size:20px;font-weight:900;">
            <div style="background:rgba(92,230,188,0.2);border:2px solid #5CE6BC;padding:18px 8px;border-radius:14px;">Shard 1<br/><small style="color:#7CF5D0;">Users A – I</small></div>
            <div style="background:rgba(92,230,188,0.2);border:2px solid #5CE6BC;padding:18px 8px;border-radius:14px;">Shard 2<br/><small style="color:#7CF5D0;">Users J – R</small></div>
            <div style="background:rgba(92,230,188,0.2);border:2px solid #5CE6BC;padding:18px 8px;border-radius:14px;">Shard 3<br/><small style="color:#7CF5D0;">Users S – Z</small></div>
          </div>
        </div>
        <div class="clay-card clay-gold" style="padding:14px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.footer || "Read heavy → Replicas • Huge writes/TB → Shards ✓")}
        </div>
      </div>`;
  }

  /* ---- MILESTONE 100-2: OAUTH2 + JWT AUTH FLOW ---- */
  function renderOauthJwtFlowSim(data, p) {
    const step = Math.min(2, Math.floor(p * 3 * 0.999));
    const steps = Array.isArray(data.steps) && data.steps.length === 3 ? data.steps : [
      { t: "1. User Logs In → Auth Server", s: "Verify password + MFA", b: "LOGIN", c: "#38BDF8" },
      { t: "2. Server Issues Signed JWT", s: "header.payload.signature", b: "TOKEN", c: "#FFD84D" },
      { t: "3. API Validates Signature", s: "Zero DB lookup • Stateless ✓", b: "200 OK", c: "#5CE6BC" },
    ];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:20px;">
        ${steps.map((st, i) => `
          <div class="clay-card" style="padding:24px 28px;border:3px solid ${i <= step ? st.c : "rgba(255,255,255,0.12)"};background:${i === step ? st.c : "rgba(19,25,43,0.86)"};color:${i === step ? "#0F172A" : "#E2E8F0"};display:flex;justify-content:space-between;align-items:center;opacity:${i <= step ? "1" : "0.42"};">
            <div>
              <div style="font-size:26px;font-weight:900;">${esc(st.t)}</div>
              <div style="font-family:Consolas,monospace;font-size:19px;font-weight:800;opacity:0.86;margin-top:4px;">${esc(st.s)}</div>
            </div>
            <span style="font-size:17px;font-weight:900;background:rgba(0,0,0,0.18);padding:7px 14px;border-radius:999px;white-space:nowrap;">${esc(st.b)}</span>
          </div>`).join("")}
        <div class="clay-card clay-mint" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.footer || "Tamper with 1 byte → Signature fails → 401 Blocked 🔒")}
        </div>
      </div>`;
  }

  /* ---- MILESTONE 100-3: PYTHON GIL vs MULTIPROCESSING ---- */
  function renderPythonGilVsMpSim(data, p) {
    const mp = p >= 0.45;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:24px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid ${!mp ? "#FF6B57" : "rgba(255,107,87,0.35)"};padding:24px 26px;color:#fff;opacity:${mp ? "0.65" : "1"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.gil_title || "1. Threading + GIL (1 Core Only)")}</span>
            <span style="font-size:18px;font-weight:900;background:#FF5A4E;padding:6px 14px;border-radius:999px;">${esc(data.gil_badge || "25% CPU ✕")}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;text-align:center;font-size:19px;font-weight:900;">
            ${[100, 0, 0, 0].map((v, i) => `<div style="padding:20px 8px;border-radius:14px;background:${v ? "#FF5A4E" : "rgba(255,255,255,0.08)"};color:${v ? "#fff" : "#64748B"};">Core ${i + 1}<br/>${v ? "BUSY" : "IDLE"}</div>`).join("")}
          </div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:24px 26px;color:#fff;transform:scale(${mp ? "1.02" : "0.98"});box-shadow:${mp ? "0 0 42px rgba(92,230,188,0.38)" : "none"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.mp_title || "2. multiprocessing (All 4 Cores)")}</span>
            <span style="font-size:18px;font-weight:900;background:#5CE6BC;color:#092B20;padding:6px 14px;border-radius:999px;">${esc(data.mp_badge || "100% CPU ✓")}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;text-align:center;font-size:19px;font-weight:900;">
            ${[0, 1, 2, 3].map(i => `<div style="padding:20px 8px;border-radius:14px;background:linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;">Core ${i + 1}<br/>RUN ✓</div>`).join("")}
          </div>
        </div>
        <div class="clay-card clay-gold" style="padding:14px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.footer || "I/O bound → asyncio • CPU heavy → multiprocessing ✓")}
        </div>
      </div>`;
  }

  /* ---- MILESTONE 100-4: AIRFLOW POKE SENSOR vs DEFERRABLE TRIGGERER ---- */
  function renderAirflowSensorVsDeferSim(data, p) {
    const defer = p >= 0.45;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:24px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid ${!defer ? "#FF6B57" : "rgba(255,107,87,0.35)"};padding:24px 26px;color:#fff;opacity:${defer ? "0.62" : "1"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:25px;font-weight:900;">${esc(data.bad_title || "1. Classic Sensor (mode='poke')")}</span>
            <span style="font-size:17px;font-weight:900;background:#FF5A4E;padding:6px 14px;border-radius:999px;">SLOT LOCKED ✕</span>
          </div>
          <div style="background:rgba(255,90,78,0.22);border:2px solid #FF6B57;padding:18px;border-radius:14px;text-align:center;font-size:21px;font-weight:900;color:#FECACA;">
            ${esc(data.bad_msg || "Worker Slot #1 stuck sleeping 30 min waiting for S3 file!")}
          </div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:24px 26px;color:#fff;transform:scale(${defer ? "1.02" : "0.98"});box-shadow:${defer ? "0 0 42px rgba(92,230,188,0.38)" : "none"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:25px;font-weight:900;">${esc(data.good_title || "2. Deferrable Operator (Async)")}</span>
            <span style="font-size:17px;font-weight:900;background:#5CE6BC;color:#092B20;padding:6px 14px;border-radius:999px;">SLOT FREE ✓</span>
          </div>
          <div style="background:rgba(92,230,188,0.2);border:2px solid #5CE6BC;padding:18px;border-radius:14px;text-align:center;font-size:21px;font-weight:900;color:#D1FAE5;">
            ${esc(data.good_msg || "Worker freed immediately • Triggerer wakes task when file lands ✓")}
          </div>
        </div>
        <div class="clay-card clay-gold" style="padding:14px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.footer || "Save Airflow worker slots & cut cloud cost dramatically ✓")}
        </div>
      </div>`;
  }

  /* ---- MILESTONE 100-5: SQL NORMALIZATION (FLAT -> 3NF) ---- */
  function renderSqlNormalizationSim(data, p) {
    const split = p >= 0.45;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid ${!split ? "#FF6B57" : "rgba(255,107,87,0.35)"};padding:22px 24px;color:#fff;opacity:${split ? "0.6" : "1"};">
          <div style="font-size:23px;font-weight:900;color:#FF9E8A;margin-bottom:10px;">${esc(data.bad_title || "✕ Unnormalized Flat Table (Duplicate Addr)")}</div>
          <div style="font-family:Consolas,monospace;font-size:19px;font-weight:800;line-height:1.65;color:#FECACA;">
            ${esc(data.r1 || "101 | Amit | Mumbai | Order #1")}<br/>
            ${esc(data.r2 || "101 | Amit | Mumbai | Order #2")}<br/>
            ${esc(data.r3 || "101 | Amit | Mumbai | Order #3  ← repeated 3×!")}
          </div>
        </div>
        <div style="text-align:center;font-size:28px;font-weight:900;color:#FFD84D;">↓ Normalize to 3NF ↓</div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:18px;transform:scale(${split ? "1.02" : "0.97"});">
          <div class="clay-card clay-mint" style="padding:20px;font-family:Consolas,monospace;">
            <div style="font-size:20px;font-weight:900;margin-bottom:8px;">${esc(data.t1_title || "customers (PK: id)")}</div>
            <div style="font-size:19px;font-weight:800;">${esc(data.t1_row || "101 | Amit | Mumbai ✓")}</div>
          </div>
          <div class="clay-card clay-gold" style="padding:20px;font-family:Consolas,monospace;">
            <div style="font-size:20px;font-weight:900;margin-bottom:8px;">${esc(data.t2_title || "orders (FK: cust_id)")}</div>
            <div style="font-size:18px;font-weight:800;line-height:1.5;">${esc(data.t2_rows || "#1→101  •  #2→101  •  #3→101")}</div>
          </div>
        </div>
      </div>`;
  }

  /* ---- 10 HATKE CLAY TOPOLOGY ENGINES (106 -> 116) — LIVE SENDER->RECEIVER FLOW ---- */
  function clayEdgePacket(x1, y1, x2, y2, p, color = "#38BDF8", active = true, label = "") {
    const q = (p * 1.45) % 1;
    const px = x1 + (x2 - x1) * q;
    const py = y1 + (y2 - y1) * q;
    const dash = ((1 - p) * 200).toFixed(1);
    return `
      <line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="${active ? color : "rgba(255,255,255,0.16)"}" stroke-width="${active ? "4" : "2"}" stroke-dasharray="10 8" stroke-dashoffset="${dash}" opacity="${active ? "0.85" : "0.5"}"/>
      ${active ? `
        <circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="12" fill="${color}" opacity="0.32"/>
        <circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="6.5" fill="${color}"/>
        <circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="2.8" fill="#FFFFFF"/>
        ${label ? `<rect x="${(px - 22).toFixed(1)}" y="${(py - 24).toFixed(1)}" width="44" height="15" rx="7" fill="${color}"/><text x="${px.toFixed(1)}" y="${(py - 13).toFixed(1)}" text-anchor="middle" fill="#071324" font-size="9" font-weight="900">${esc(label)}</text>` : ""}
      ` : ""}`;
  }
  function clayNodeBadge(item, active, done, size = 76, accent = "#38BDF8") {
    const iconSize = Math.max(72, Math.min(88, Math.round(size * 1.45)));
    const brand = item?.brand || "clay_server_rack";
    const name = item?.name || item?.title || "Node";
    const sub = item?.sub || item?.role || "";
    const bdr = active ? accent : done ? "#5CE6BC" : "rgba(255,255,255,0.22)";
    const glow = active ? `0 0 32px ${accent}88, 0 16px 32px rgba(0,0,0,0.48)` : "0 10px 24px rgba(0,0,0,0.36)";
    const sc = active ? "1.06" : done ? "1.0" : "0.95";
    return `<div class="clay-card" style="padding:14px 12px;text-align:center;border:3.5px solid ${bdr};background:${active ? "linear-gradient(145deg,#172554,#0F172A)" : "linear-gradient(145deg,#111827,#0B1120)"};color:#fff;box-shadow:${glow};transform:scale(${sc});display:flex;flex-direction:column;align-items:center;gap:6px;">
      ${logoTile(brand, iconSize)}
      <div style="font-size:18px;font-weight:900;line-height:1.15;">${esc(name)}</div>
      ${sub ? `<div style="font-size:13px;font-weight:800;color:${active ? accent : "#94A3B8"};">${esc(sub)}</div>` : ""}
    </div>`;
  }

  /* 1. Concentric Orbit Mesh */
  function renderClayOrbitMesh(data, p) {
    const center = data.center || { name: "AI Agent", brand: "clay_ai_agent", sub: "Core Hub" };
    const ring = Array.isArray(data.nodes) && data.nodes.length ? data.nodes.slice(0, 6) : [
      { name: "Database", brand: "clay_database" },
      { name: "API GW", brand: "clay_api_gateway" },
      { name: "Mobile", brand: "clay_mobile" },
      { name: "Security", brand: "clay_firewall" },
      { name: "Pipeline", brand: "clay_data_pipeline" },
      { name: "Notify", brand: "clay_notification" },
    ];
    const active = Math.floor(p * ring.length) % ring.length;
    const cx = 470, cy = 240, rx = 310, ry = 165;
    const pts = ring.map((_, i) => {
      const a = (i / ring.length) * Math.PI * 2 + p * 0.65 - Math.PI / 2;
      return [cx + Math.cos(a) * rx, cy + Math.sin(a) * ry];
    });
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:16px;">
        <div class="clay-card" style="text-align:center;padding:16px 22px;background:#0B1120;border:2px solid #EC4899;color:#fff;">
          <div style="font-size:25px;font-weight:900;">${esc(data.title || "Concentric Orbit Topology")}</div>
        </div>
        <div style="position:relative;width:940px;height:480px;">
          <svg viewBox="0 0 940 480" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible;">
            <ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="none" stroke="rgba(236,72,153,0.45)" stroke-width="3" stroke-dasharray="14 10" stroke-dashoffset="${((1 - p) * 240).toFixed(1)}"/>
            ${pts.map(([x, y], i) => clayEdgePacket(cx, cy, x, y, (p + i * 0.16) % 1, i === active ? "#EC4899" : "#38BDF8", i === active || i === (active + 1) % pts.length, i === active ? "TX" : "")).join("")}
            <circle cx="${pts[active][0].toFixed(1)}" cy="${pts[active][1].toFixed(1)}" r="14" fill="#EC4899" opacity="0.42"/>
          </svg>
          <div style="position:absolute;left:${cx - 82}px;top:${cy - 76}px;width:164px;">${clayNodeBadge(center, true, true, 66, "#EC4899")}</div>
          ${ring.map((n, i) => `<div style="position:absolute;left:${Math.round(pts[i][0] - 72)}px;top:${Math.round(pts[i][1] - 62)}px;width:144px;">${clayNodeBadge(n, i === active, i < active, 48, "#38BDF8")}</div>`).join("")}
        </div>
      </div>`;
  }

  /* 2. Diamond Split-Join Topology */
  function renderClayDiamondSplit(data, p) {
    const src = data.source || { name: "API Gateway", brand: "clay_api_gateway", sub: "Ingest" };
    const mid = Array.isArray(data.nodes) && data.nodes.length >= 2 ? data.nodes.slice(0, 3) : [
      { name: "Fraud Check", brand: "clay_shield", sub: "Parallel 1" },
      { name: "AI Scoring", brand: "clay_ai", sub: "Parallel 2" },
      { name: "Ledger Lock", brand: "clay_ledger", sub: "Parallel 3" },
    ];
    const sink = data.sink || { name: "Warehouse", brand: "clay_data_warehouse", sub: "Commit ✓" };
    const step = p < 0.25 ? 0 : p < 0.72 ? 1 : 2;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:18px;">
        <div class="clay-card" style="text-align:center;padding:16px 22px;background:#0B1120;border:2px solid #38BDF8;color:#fff;">
          <div style="font-size:25px;font-weight:900;">${esc(data.title || "Diamond Split-Join Topology")}</div>
        </div>
        <div style="position:relative;width:940px;height:560px;">
          <svg viewBox="0 0 940 560" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible;">
            ${[88, 280, 472].slice(0, mid.length).map((y, idx) => `
              <path d="M 192 280 C 310 280, 310 ${y}, 392 ${y}" fill="none" stroke="${step >= 1 ? "#38BDF8" : "rgba(255,255,255,0.2)"}" stroke-width="4" stroke-dasharray="10 8" stroke-dashoffset="${((1 - p) * 180).toFixed(1)}"/>
              <path d="M 552 ${y} C 632 ${y}, 632 280, 748 280" fill="none" stroke="${step >= 2 ? "#5CE6BC" : "rgba(255,255,255,0.2)"}" stroke-width="4" stroke-dasharray="10 8" stroke-dashoffset="${((1 - p) * 180).toFixed(1)}"/>
              ${clayEdgePacket(192, 280, 392, y, (p * 1.4 + idx * 0.2) % 1, "#38BDF8", step >= 0, idx === 1 ? "REQ" : "")}
              ${clayEdgePacket(552, y, 748, 280, (p * 1.4 + idx * 0.2) % 1, "#5CE6BC", step >= 1, idx === 1 ? "OK" : "")}`).join("")}
          </svg>
          <div style="position:absolute;left:20px;top:196px;width:176px;">${clayNodeBadge(src, step === 0, step > 0, 76, "#38BDF8")}</div>
          ${mid.map((n, i) => `<div style="position:absolute;left:386px;top:${[0, 192, 384][i]}px;width:168px;">${clayNodeBadge(n, step === 1, step > 1, 72, "#FBBF24")}</div>`).join("")}
          <div style="position:absolute;left:744px;top:196px;width:176px;">${clayNodeBadge(sink, step === 2, false, 76, "#5CE6BC")}</div>
        </div>
      </div>`;
  }

  /* 3. Radial Star & Spoke Topology */
  function renderClayStarSpoke(data, p) {
    const center = data.center || { name: "Router", brand: "clay_router", sub: "Central Hub" };
    const leaves = Array.isArray(data.nodes) && data.nodes.length ? data.nodes.slice(0, 6) : [
      { name: "Laptop", brand: "clay_laptop" },
      { name: "Mobile", brand: "clay_mobile" },
      { name: "Desktop", brand: "clay_desktop" },
      { name: "IoT", brand: "clay_iot_sensor" },
      { name: "Server", brand: "clay_server_rack" },
      { name: "Cloud", brand: "clay_data_lake" },
    ];
    const cx = 470, cy = 230, r = 185;
    const pts = leaves.map((_, i) => {
      const a = (i / leaves.length) * Math.PI * 2 - Math.PI / 2;
      return [cx + Math.cos(a) * (r + 115), cy + Math.sin(a) * (r - 15)];
    });
    const active = Math.floor(p * leaves.length) % leaves.length;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:14px;">
        <div class="clay-card" style="text-align:center;padding:15px 22px;background:#0B1120;border:2px solid #8B5CF6;color:#fff;">
          <div style="font-size:25px;font-weight:900;">${esc(data.title || "Star & Spoke Network Topology")}</div>
        </div>
        <div style="position:relative;width:940px;height:460px;">
          <svg viewBox="0 0 940 460" style="position:absolute;inset:0;width:100%;height:100%;">
            ${pts.map(([x, y], i) => clayEdgePacket(cx, cy, x, y, (p + i * 0.14) % 1, i === active ? "#A78BFA" : "#38BDF8", i <= active, i === active ? "PKT" : "")).join("")}
          </svg>
          <div style="position:absolute;left:${cx - 76}px;top:${cy - 70}px;width:152px;">${clayNodeBadge(center, true, true, 60, "#A78BFA")}</div>
          ${leaves.map((n, i) => `<div style="position:absolute;left:${Math.round(pts[i][0] - 66)}px;top:${Math.round(pts[i][1] - 58)}px;width:132px;">${clayNodeBadge(n, i === active, i < active, 44, "#38BDF8")}</div>`).join("")}
        </div>
      </div>`;
  }

  /* 4. Tree Hierarchy Topology */
  function renderClayTreeHierarchy(data, p) {
    const root = data.root || { name: "Orchestrator", brand: "clay_agentic_ai", sub: "Planner" };
    const mid = Array.isArray(data.mid) && data.mid.length >= 2 ? data.mid.slice(0, 2) : [
      { name: "Data Agent", brand: "clay_ai_agent", sub: "SQL + ETL" },
      { name: "Sec Agent", brand: "clay_shield", sub: "Audit + Mask" },
    ];
    const leaves = Array.isArray(data.nodes) && data.nodes.length >= 4 ? data.nodes.slice(0, 4) : [
      { name: "SQL DB", brand: "clay_sql_db" },
      { name: "Vector DB", brand: "clay_vector_db" },
      { name: "Firewall", brand: "clay_firewall" },
      { name: "Alerts", brand: "clay_notification" },
    ];
    const lvl = p < 0.33 ? 0 : p < 0.66 ? 1 : 2;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:14px;">
        <div class="clay-card" style="text-align:center;padding:15px 22px;background:#0B1120;border:2px solid #5CE6BC;color:#fff;">
          <div style="font-size:25px;font-weight:900;">${esc(data.title || "Hierarchical Agent Tree Topology")}</div>
        </div>
        <div style="display:flex;justify-content:center;"><div style="width:190px;">${clayNodeBadge(root, lvl === 0, lvl > 0, 56, "#EC4899")}</div></div>
        <svg viewBox="0 0 940 44" style="width:100%;height:44px;overflow:visible;">
          ${clayEdgePacket(470, 0, 260, 44, p, "#5CE6BC", lvl >= 0, "TASK")}
          ${clayEdgePacket(470, 0, 680, 44, (p + 0.35) % 1, "#5CE6BC", lvl >= 0, "TASK")}
        </svg>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:160px;padding:0 110px;">
          ${mid.map((n) => clayNodeBadge(n, lvl === 1, lvl > 1, 50, "#FBBF24")).join("")}
        </div>
        <svg viewBox="0 0 940 44" style="width:100%;height:44px;overflow:visible;">
          ${clayEdgePacket(260, 0, 125, 44, p, "#38BDF8", lvl >= 1, "")}
          ${clayEdgePacket(260, 0, 355, 44, (p + 0.25) % 1, "#38BDF8", lvl >= 1, "")}
          ${clayEdgePacket(680, 0, 585, 44, (p + 0.5) % 1, "#38BDF8", lvl >= 1, "")}
          ${clayEdgePacket(680, 0, 815, 44, (p + 0.75) % 1, "#38BDF8", lvl >= 1, "")}
        </svg>
        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:14px;">
          ${leaves.map((n) => clayNodeBadge(n, lvl === 2, false, 44, "#38BDF8")).join("")}
        </div>
      </div>`;
  }

  /* 5. Circular Token-Ring Topology */
  function renderClayRingToken(data, p) {
    const nodes = Array.isArray(data.nodes) && data.nodes.length ? data.nodes.slice(0, 6) : [
      { name: "Node A", brand: "clay_server_rack" },
      { name: "Node B", brand: "clay_database" },
      { name: "Node C", brand: "clay_cache_server" },
      { name: "Node D", brand: "clay_replica_node" },
      { name: "Node E", brand: "clay_edge_node" },
      { name: "Node F", brand: "clay_cluster" },
    ];
    const cx = 470, cy = 230, r = 175;
    const pts = nodes.map((_, i) => {
      const a = (i / nodes.length) * Math.PI * 2 - Math.PI / 2;
      return [cx + Math.cos(a) * (r + 125), cy + Math.sin(a) * (r - 12)];
    });
    const tokAngle = p * Math.PI * 2 - Math.PI / 2;
    const tx = cx + Math.cos(tokAngle) * (r + 125);
    const ty = cy + Math.sin(tokAngle) * (r - 12);
    const active = Math.floor(p * nodes.length) % nodes.length;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:14px;">
        <div class="clay-card" style="text-align:center;padding:15px 22px;background:#0B1120;border:2px solid #F59E0B;color:#fff;">
          <div style="font-size:25px;font-weight:900;">${esc(data.title || "Circular Token-Ring Topology")}</div>
        </div>
        <div style="position:relative;width:940px;height:460px;">
          <svg viewBox="0 0 940 460" style="position:absolute;inset:0;width:100%;height:100%;">
            <ellipse cx="${cx}" cy="${cy}" rx="${r + 125}" ry="${r - 12}" fill="none" stroke="rgba(245,158,11,0.55)" stroke-width="5" stroke-dasharray="16 10" stroke-dashoffset="${((1 - p) * 260).toFixed(1)}"/>
            <circle cx="${tx.toFixed(1)}" cy="${ty.toFixed(1)}" r="18" fill="#FBBF24" opacity="0.35"/>
            <circle cx="${tx.toFixed(1)}" cy="${ty.toFixed(1)}" r="10" fill="#FDE047"/>
            <text x="${cx}" y="${cy + 8}" text-anchor="middle" fill="#FDE047" font-size="22" font-weight="900">${esc(data.ring_label || "CONSISTENT HASH RING")}</text>
          </svg>
          ${nodes.map((n, i) => `<div style="position:absolute;left:${Math.round(pts[i][0] - 66)}px;top:${Math.round(pts[i][1] - 58)}px;width:132px;">${clayNodeBadge(n, i === active, i < active, 44, "#FBBF24")}</div>`).join("")}
        </div>
      </div>`;
  }

  /* 6. All-to-All Full Mesh Matrix */
  function renderClayMeshMatrix(data, p) {
    const nodes = Array.isArray(data.nodes) && data.nodes.length ? data.nodes.slice(0, 5) : [
      { name: "Svc A", brand: "clay_microservice" },
      { name: "Svc B", brand: "clay_api_gateway" },
      { name: "Svc C", brand: "clay_database" },
      { name: "Svc D", brand: "clay_kafka_topic" },
      { name: "Svc E", brand: "clay_firewall" },
    ];
    const cx = 470, cy = 235;
    const pts = nodes.map((_, i) => {
      const a = (i / nodes.length) * Math.PI * 2 - Math.PI / 2;
      return [cx + Math.cos(a) * 290, cy + Math.sin(a) * 165];
    });
    const edges = [];
    for (let i = 0; i < pts.length; i++) {
      for (let j = i + 1; j < pts.length; j++) edges.push([i, j]);
    }
    const lit = Math.floor(p * edges.length);
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:14px;">
        <div class="clay-card" style="text-align:center;padding:15px 22px;background:#0B1120;border:2px solid #22D3EE;color:#fff;">
          <div style="font-size:25px;font-weight:900;">${esc(data.title || "All-to-All Service Mesh Topology")}</div>
        </div>
        <div style="position:relative;width:940px;height:470px;">
          <svg viewBox="0 0 940 470" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible;">
            ${edges.map(([i, j], k) => clayEdgePacket(pts[i][0], pts[i][1], pts[j][0], pts[j][1], (p + k * 0.08) % 1, "#22D3EE", k === lit || k === (lit + 1) % edges.length, k === lit ? "SYNC" : "")).join("")}
          </svg>
          ${nodes.map((n, i) => `<div style="position:absolute;left:${Math.round(pts[i][0] - 68)}px;top:${Math.round(pts[i][1] - 60)}px;width:136px;">${clayNodeBadge(n, i === lit % nodes.length, true, 46, "#22D3EE")}</div>`).join("")}
        </div>
      </div>`;
  }

  /* 7. Isometric Diagonal Staircase */
  function renderClayDiagonalStair(data, p) {
    const steps = Array.isArray(data.nodes) && data.nodes.length ? data.nodes.slice(0, 4) : [
      { name: "Raw Data", brand: "clay_csv_file", sub: "Step 1" },
      { name: "Clean ETL", brand: "clay_etl", sub: "Step 2" },
      { name: "AI Feature", brand: "clay_ai", sub: "Step 3" },
      { name: "Live BI", brand: "clay_dashboard", sub: "Step 4 ✓" },
    ];
    const active = Math.min(steps.length - 1, Math.floor(p * steps.length));
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:14px;">
        <div class="clay-card" style="text-align:center;padding:15px 22px;background:#0B1120;border:2px solid #10B981;color:#fff;">
          <div style="font-size:25px;font-weight:900;">${esc(data.title || "3D Diagonal Progressive Staircase")}</div>
        </div>
        <div style="position:relative;width:940px;height:450px;transform:perspective(1200px) rotateX(10deg) rotateY(-8deg);">
          <svg viewBox="0 0 940 450" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible;">
            ${[0, 1, 2].map((i) => clayEdgePacket(130 + i * 218, 340 - i * 84, 348 + i * 218, 256 - i * 84, (p + i * 0.25) % 1, "#5CE6BC", i <= active, i === active ? "NEXT" : "")).join("")}
          </svg>
          ${steps.map((s, i) => `<div style="position:absolute;left:${30 + i * 218}px;top:${295 - i * 84}px;width:205px;">${clayNodeBadge(s, i === active, i < active, 54, "#10B981")}</div>`).join("")}
        </div>
      </div>`;
  }

  /* 8. Hourglass Bottleneck / Funnel Topology */
  function renderClayHourglassFunnel(data, p) {
    const left = Array.isArray(data.left_nodes) && data.left_nodes.length ? data.left_nodes.slice(0, 3) : [
      { name: "Mobile", brand: "clay_mobile" },
      { name: "Laptop", brand: "clay_laptop" },
      { name: "Hacker", brand: "clay_hacker" },
    ];
    const gate = data.center || { name: "WAF + API GW", brand: "clay_firewall", sub: "Filter Gate" };
    const right = Array.isArray(data.right_nodes) && data.right_nodes.length ? data.right_nodes.slice(0, 3) : [
      { name: "Payments", brand: "clay_bank" },
      { name: "Database", brand: "clay_database" },
      { name: "Blocked", brand: "clay_threat_alert" },
    ];
    const phase = p < 0.38 ? 0 : p < 0.68 ? 1 : 2;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:14px;">
        <div class="clay-card" style="text-align:center;padding:15px 22px;background:#0B1120;border:2px solid #EF4444;color:#fff;">
          <div style="font-size:25px;font-weight:900;">${esc(data.title || "Hourglass Security Gate Topology")}</div>
        </div>
        <div style="position:relative;width:940px;height:440px;">
          <svg viewBox="0 0 940 440" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible;">
            ${[70, 220, 370].map((y, i) => `
              ${clayEdgePacket(180, y, 390, 220, (p + i * 0.2) % 1, i === 2 ? "#FF5A4E" : "#5CE6BC", phase >= 0, i === 2 ? "ATK" : "REQ")}
              ${clayEdgePacket(550, 220, 760, y, (p + i * 0.2) % 1, i === 2 ? "#FF5A4E" : "#5CE6BC", phase >= 1, i === 2 ? "DENY" : "ALLOW")}`).join("")}
          </svg>
          ${left.map((n, i) => `<div style="position:absolute;left:18px;top:${[10, 155, 300][i]}px;width:162px;">${clayNodeBadge(n, phase === 0, phase > 0, 44, i === 2 ? "#FF5A4E" : "#38BDF8")}</div>`).join("")}
          <div style="position:absolute;left:386px;top:145px;width:168px;">${clayNodeBadge(gate, phase === 1, phase > 1, 56, "#FBBF24")}</div>
          ${right.map((n, i) => `<div style="position:absolute;left:760px;top:${[10, 155, 300][i]}px;width:162px;">${clayNodeBadge(n, phase === 2, false, 44, i === 2 ? "#FF5A4E" : "#5CE6BC")}</div>`).join("")}
        </div>
      </div>`;
  }

  /* 9. Dual-Cloud Secure Tunnel Bridge */
  function renderClayBridgeTunnel(data, p) {
    const left = Array.isArray(data.left_nodes) && data.left_nodes.length ? data.left_nodes.slice(0, 2) : [
      { name: "On-Prem DB", brand: "clay_bank", sub: "Core CBS" },
      { name: "ATM Net", brand: "clay_atm_machine", sub: "Branch" },
    ];
    const right = Array.isArray(data.right_nodes) && data.right_nodes.length ? data.right_nodes.slice(0, 2) : [
      { name: "Cloud VPC", brand: "clay_vpc", sub: "Private" },
      { name: "Lakehouse", brand: "clay_lakehouse", sub: "Analytics" },
    ];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:18px;">
        <div class="clay-card" style="text-align:center;padding:16px 22px;background:#0B1120;border:2px solid #5CE6BC;color:#fff;">
          <div style="font-size:25px;font-weight:900;">${esc(data.title || "Dual-Cloud Encrypted Tunnel Bridge")}</div>
        </div>
        <div style="display:grid;grid-template-columns:1fr 220px 1fr;align-items:center;gap:10px;">
          <div class="clay-card" style="padding:18px;background:rgba(15,23,42,0.85);border:2px dashed #38BDF8;display:flex;flex-direction:column;gap:14px;">
            <div style="text-align:center;font-weight:900;color:#7DD3FC;font-size:15px;">${esc(data.left_title || "ON-PREM ISLAND")}</div>
            ${left.map((n) => clayNodeBadge(n, p < 0.45, p >= 0.45, 50, "#38BDF8")).join("")}
          </div>
          <div style="text-align:center;">
            <div style="font-size:17px;font-weight:900;color:#5CE6BC;margin-bottom:10px;letter-spacing:0.6px;">${esc(data.tunnel_label || "🔒 mTLS TUNNEL")}</div>
            ${flowPacketSVG(p, "#5CE6BC", data.packet_label || "SYNC")}
          </div>
          <div class="clay-card" style="padding:18px;background:rgba(15,23,42,0.85);border:2px dashed #5CE6BC;display:flex;flex-direction:column;gap:14px;">
            <div style="text-align:center;font-weight:900;color:#6EE7B7;font-size:15px;">${esc(data.right_title || "CLOUD ISLAND")}</div>
            ${right.map((n) => clayNodeBadge(n, p >= 0.6, false, 50, "#5CE6BC")).join("")}
          </div>
        </div>
      </div>`;
  }

  /* 10. Multi-Wave Progressive Domino Cascade */
  function renderClayCascadeWaves(data, p) {
    const items = Array.isArray(data.nodes) && data.nodes.length ? data.nodes.slice(0, 6) : [
      { name: "Ingest", brand: "clay_data_pipeline", sub: "Wave 1" },
      { name: "Validate", brand: "clay_shield", sub: "Wave 2" },
      { name: "Transform", brand: "clay_etl", sub: "Wave 3" },
      { name: "Embed AI", brand: "clay_embedding", sub: "Wave 4" },
      { name: "Serve API", brand: "clay_api_gateway", sub: "Wave 5" },
      { name: "Notify", brand: "clay_notification", sub: "Wave 6 ✓" },
    ];
    const active = Math.min(items.length - 1, Math.floor(p * items.length));
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:18px;">
        <div class="clay-card" style="text-align:center;padding:16px 22px;background:#0B1120;border:2px solid #A78BFA;color:#fff;">
          <div style="font-size:25px;font-weight:900;">${esc(data.title || "Domino Wave Progressive Cascade")}</div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:18px;">
          ${items.map((n, i) => {
            const lift = i === active ? -14 : i < active ? -4 : 8;
            return `<div style="transform:translateY(${lift}px);opacity:${i <= active ? "1" : "0.45"};">${clayNodeBadge(n, i === active, i < active, 52, "#A78BFA")}</div>`;
          }).join("")}
        </div>
        ${flowPacketSVG(p, "#A78BFA", data.wave_label || "WAVE")}
      </div>`;
  }

  /* ---- 3D MOTION VFX SHOWCASE: LIVE PACKET PIPELINE (v2 Multi-Packet Arcs) ---- */
  function renderLivePacketPipelineSim(data, p) {
    const nodes = Array.isArray(data.nodes) && data.nodes.length >= 3 ? data.nodes.slice(0, 4) : [
      { name: "Postgres DB", role: "Source", icon: "💾" },
      { name: "Kafka Bus", role: "Stream", icon: "⚡" },
      { name: "Spark ETL", role: "Transform", icon: "🔥" },
      { name: "Snowflake", role: "Warehouse", icon: "❄️" },
    ];
    const hasErr = Boolean(data.simulate_error !== false) && p >= 0.54 && p <= 0.78;
    const pktColor = hasErr ? "#FF5A4E" : p >= 0.8 ? "#5CE6BC" : "#38BDF8";
    const statusText = hasErr
      ? (data.error_msg || "⚠ PACKET DROP / RETRYING (Backoff 200ms)")
      : p >= 0.8
        ? (data.ok_msg || "✓ ALL PACKETS COMMITTED — 0 LOSS")
        : (data.flow_msg || "● STREAMING JSON PACKETS (12.4k msg/s)");
    const activeIdx = Math.min(nodes.length - 1, Math.floor(p * nodes.length));
    const shakeX = 0;
    const arcX1 = 120, arcX2 = 820;
    const dotX = (arcX1 + p * (arcX2 - arcX1)).toFixed(1);
    const arcY = (48 - Math.sin(p * Math.PI) * 34).toFixed(1);
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:24px;transform:perspective(1250px) rotateX(5deg);">
        <div class="clay-card" style="background:linear-gradient(145deg,#0B1120,#111827);border:3px solid ${pktColor};padding:26px 28px;color:#fff;text-align:center;box-shadow:0 0 ${hasErr ? "48px rgba(255,90,78,0.48)" : "34px rgba(56,189,248,0.32)"};">
          <div style="font-size:28px;font-weight:900;">${esc(data.title || "Real-Time Data Packet Flow (3D Stage)")}</div>
          <div style="font-size:19px;font-weight:900;color:${pktColor};margin-top:8px;">${esc(statusText)}</div>
        </div>
        <svg viewBox="0 0 940 58" style="width:100%;height:58px;overflow:visible;margin:-8px 0 -14px;">
          <path d="M120 50 Q 470 -18 820 50" fill="none" stroke="${pktColor}" stroke-width="4" stroke-dasharray="14 12" stroke-dashoffset="${((1 - p) * 280).toFixed(1)}" opacity="0.65"/>
          <circle cx="${dotX}" cy="${arcY}" r="14" fill="${pktColor}" opacity="0.28"/>
          <circle cx="${dotX}" cy="${arcY}" r="8" fill="${pktColor}"/>
          <circle cx="${dotX}" cy="${arcY}" r="3.5" fill="#FFFFFF"/>
        </svg>
        <div style="display:grid;grid-template-columns:repeat(${nodes.length},1fr);gap:16px;transform:translateX(${shakeX}px);">
          ${nodes.map((n, i) => {
            const isNow = i === activeIdx;
            const isDone = i < activeIdx;
            const borderCol = hasErr && isNow ? "#FF5A4E" : isNow ? pktColor : isDone ? "#5CE6BC" : "rgba(255,255,255,0.18)";
            const icon = n.icon === "🗄️" ? "💾" : (n.icon || "📦");
            return `<div class="clay-card" style="padding:28px 14px;text-align:center;color:#fff;background:${isNow ? "linear-gradient(145deg,#172554,#0F172A)" : "#111827"};border:3px solid ${borderCol};transform:translateY(${isNow ? "-10px" : "0"}) scale(${isNow ? "1.07" : "0.96"});box-shadow:${isNow ? `0 22px 42px rgba(0,0,0,0.48), 0 0 30px ${borderCol}77` : "0 10px 20px rgba(0,0,0,0.3)"};">
              <div style="font-size:40px;margin-bottom:10px;">${esc(icon)}</div>
              <div style="font-size:21px;font-weight:900;">${esc(n.name)}</div>
              <div style="font-size:15px;font-weight:800;opacity:0.8;margin-top:4px;">${esc(n.role || "Node")}</div>
              <div style="font-size:14px;font-weight:900;margin-top:12px;padding:5px 12px;border-radius:999px;display:inline-block;background:${isDone || (isNow && !hasErr) ? "#5CE6BC;color:#092B20;" : hasErr && isNow ? "#FF5A4E;color:#fff;" : "rgba(255,255,255,0.12);color:#CBD5E1;"}">${hasErr && isNow ? "ERROR ✕" : isDone ? "SENT ✓" : isNow ? "ACTIVE ●" : "WAIT"}</div>
            </div>`;
          }).join("")}
        </div>
        <div class="clay-card" style="background:#0B1120;border:2px solid rgba(255,255,255,0.16);padding:18px 22px;">
          ${flowPacketSVG(p, pktColor, data.packet_label || (hasErr ? "RETRY" : "PKT"))}
        </div>
      </div>`;
  }

  /* ---- EXPANSION 105-1: PARTITION PRUNING vs CLUSTERING ---- */
  function renderPartitionVsClusterSim(data, p) {
    const pruned = p >= 0.45;
    const total = Number(data.total_blocks) > 0 ? Math.min(12, Number(data.total_blocks)) : 12;
    const hotIdx = Array.isArray(data.hot_indices) && data.hot_indices.length ? data.hot_indices : [4, 5];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:20px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#13192B,#0B0F1A);border:3px solid ${pruned ? "#5CE6BC" : "#FF6B57"};padding:24px 28px;color:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
            <span style="font-size:25px;font-weight:900;">${esc(data.title || "WHERE dt = '2026-12-25' AND city = 'Pune'")}</span>
            <span style="font-size:17px;font-weight:900;background:${pruned ? "#5CE6BC;color:#092B20;" : "#FF5A4E;color:#fff;"}padding:6px 14px;border-radius:999px;">
              ${pruned ? esc(data.good_badge || "PRUNED ✓") : esc(data.bad_badge || "FULL SCAN ✕")}
            </span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(6,1fr);gap:12px;">
            ${Array.from({ length: total }, (_, i) => {
              const keep = !pruned || hotIdx.includes(i);
              return `<div style="height:78px;border-radius:14px;display:flex;flex-direction:column;align-items:center;justify-content:center;font-weight:900;border:2px solid ${keep ? (pruned ? "#5CE6BC" : "#FF8A7A") : "rgba(255,255,255,0.12)"};background:${keep ? (pruned ? "rgba(92,230,188,0.22)" : "rgba(255,90,78,0.28)") : "rgba(255,255,255,0.04)"};opacity:${keep ? "1" : "0.32"};">
                <div style="font-size:15px;opacity:0.8;">P${i + 1}</div>
                <div style="font-size:19px;">${keep ? (pruned ? "READ" : "SCAN") : "SKIP"}</div>
              </div>`;
            }).join("")}
          </div>
        </div>
        <div class="clay-card" style="display:grid;grid-template-columns:1fr 1fr;gap:16px;padding:18px 24px;background:#111827;color:#fff;border:2px solid rgba(255,255,255,0.14);">
          <div style="text-align:center;">
            <div style="font-size:15px;opacity:0.75;font-weight:800;">${esc(data.left_label || "BLOCKS READ")}</div>
            <div style="font-size:32px;font-weight:900;color:${pruned ? "#5CE6BC" : "#FF6B57"};">${pruned ? esc(data.good_metric || "2 / 12 (16%)") : esc(data.bad_metric || "12 / 12 (100%)")}</div>
          </div>
          <div style="text-align:center;border-left:2px solid rgba(255,255,255,0.12);">
            <div style="font-size:15px;opacity:0.75;font-weight:800;">${esc(data.right_label || "QUERY COST")}</div>
            <div style="font-size:32px;font-weight:900;color:${pruned ? "#5CE6BC" : "#FF6B57"};">${pruned ? esc(data.good_cost || "$0.08") : esc(data.bad_cost || "$4.80")}</div>
          </div>
        </div>
      </div>`;
  }

  /* ---- EXPANSION 105-2: CAP THEOREM (CP vs AP) ---- */
  function renderCapTheoremSim(data, p) {
    const apMode = p >= 0.5;
    const pillars = [
      { k: "C", label: data.c_label || "Consistency", ok: !apMode },
      { k: "A", label: data.a_label || "Availability", ok: apMode },
      { k: "P", label: data.p_label || "Partition Tol.", ok: true },
    ];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#1E1B4B,#0F172A);border:3px solid #818CF8;padding:24px 28px;color:#fff;text-align:center;">
          <div style="font-size:26px;font-weight:900;margin-bottom:8px;">${esc(data.title || "Network Split Detected! Choose 2 of 3")}</div>
          <div style="font-size:18px;font-weight:800;color:#C7D2FE;">${apMode ? esc(data.ap_mode || "AP Mode: Cassandra / DynamoDB") : esc(data.cp_mode || "CP Mode: Bank Ledger / Spanner")}</div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:18px;">
          ${pillars.map((item) => `
            <div class="clay-card" style="padding:26px 18px;text-align:center;color:#fff;background:${item.ok ? "linear-gradient(145deg,#0B3D32,#0F5132)" : "linear-gradient(145deg,#3A1519,#240D10)"};border:3px solid ${item.ok ? "#5CE6BC" : "#FF6B57"};transform:scale(${item.ok ? "1.03" : "0.95"});opacity:${item.ok ? "1" : "0.62"};">
              <div style="font-size:46px;font-weight:900;color:${item.ok ? "#7CF5D0" : "#FF9E8A"};">${item.k}</div>
              <div style="font-size:21px;font-weight:900;margin-top:6px;">${esc(item.label)}</div>
              <div style="font-size:16px;font-weight:900;margin-top:10px;padding:5px 12px;border-radius:999px;display:inline-block;background:${item.ok ? "#5CE6BC;color:#092B20;" : "#FF5A4E;color:#fff;"}">${item.ok ? "ACTIVE ✓" : "SACRIFICED ✕"}</div>
            </div>`).join("")}
        </div>
        <div class="clay-card" style="padding:18px 24px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;background:${apMode ? "#38BDF8;color:#082F49;" : "#FDE047;color:#1F2937;"}">
          ${apMode ? esc(data.ap_note || "AP: Always responds, may serve slightly stale data") : esc(data.cp_note || "CP: Zero stale reads, blocks writes during split")}
        </div>
        <div style="padding:0 12px;">${flowPacketSVG(p, apMode ? "#38BDF8" : "#FDE047", apMode ? "AP" : "CP")}</div>
      </div>`;
  }

  /* ---- EXPANSION 105-3: PYTHON GENERATOR vs LIST MEMORY ---- */
  function renderPythonGeneratorVsListSim(data, p) {
    const gen = p >= 0.45;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid ${!gen ? "#FF6B57" : "rgba(255,107,87,0.35)"};padding:22px 26px;color:#fff;opacity:${gen ? "0.58" : "1"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
            <span style="font-size:24px;font-weight:900;">${esc(data.list_title || "✕ List Comprehension [x for x in 10M]")}</span>
            <span style="font-size:17px;font-weight:900;background:#FF5A4E;padding:6px 14px;border-radius:999px;">${esc(data.list_ram || "RAM: 3.2 GB OOM!")}</span>
          </div>
          <div style="height:26px;border-radius:999px;background:rgba(255,255,255,0.12);overflow:hidden;">
            <div style="width:94%;height:100%;background:linear-gradient(90deg,#FF6B57,#EF4444);border-radius:999px;"></div>
          </div>
          <div style="font-family:Consolas,monospace;font-size:18px;font-weight:800;margin-top:10px;color:#FECACA;">${esc(data.list_code || "rows = [parse(line) for line in open('huge.csv')]  # All in RAM")}</div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:22px 26px;color:#fff;transform:scale(${gen ? "1.02" : "0.98"});box-shadow:${gen ? "0 0 38px rgba(92,230,188,0.34)" : "none"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
            <span style="font-size:24px;font-weight:900;">${esc(data.gen_title || "✓ Generator Function (yield one row)")}</span>
            <span style="font-size:17px;font-weight:900;background:#5CE6BC;color:#092B20;padding:6px 14px;border-radius:999px;">${esc(data.gen_ram || "RAM: 1.2 MB O(1)")}</span>
          </div>
          <div style="height:26px;border-radius:999px;background:rgba(255,255,255,0.12);overflow:hidden;">
            <div style="width:6%;height:100%;background:linear-gradient(90deg,#5CE6BC,#10B981);border-radius:999px;"></div>
          </div>
          <div style="font-family:Consolas,monospace;font-size:18px;font-weight:800;margin-top:10px;color:#D1FAE5;">${esc(data.gen_code || "def stream(): yield from (parse(l) for l in open('huge.csv'))")}</div>
        </div>
      </div>`;
  }

  /* ---- EXPANSION 105-4: ZERO TRUST mTLS SERVICE MESH ---- */
  function renderZeroTrustMeshSim(data, p) {
    const step = p < 0.33 ? 0 : p < 0.66 ? 1 : 2;
    const nodes = Array.isArray(data.nodes) && data.nodes.length >= 3 ? data.nodes.slice(0, 3) : [
      { name: "API Gateway", badge: "mTLS Cert ✓" },
      { name: "Payment Svc", badge: "SPIFFE ID ✓" },
      { name: "Core Ledger", badge: "Policy Allow ✓" },
    ];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#0F172A,#1E293B);border:3px solid #38BDF8;padding:20px 26px;color:#fff;text-align:center;">
          <div style="font-size:26px;font-weight:900;">${esc(data.title || "Zero Trust: Never Trust, Always Verify")}</div>
          <div style="font-size:18px;color:#BAE6FD;font-weight:800;margin-top:4px;">${esc(data.subtitle || "Every East-West hop checks mutual TLS + IAM policy")}</div>
        </div>
        <div style="display:grid;grid-template-columns:1fr 64px 1fr 64px 1fr;align-items:center;">
          ${nodes.map((n, i) => `
            <div class="clay-card" style="padding:24px 16px;text-align:center;color:#fff;background:${i <= step ? "linear-gradient(145deg,#0C4A6E,#0369A1)" : "#1E293B"};border:3px solid ${i <= step ? "#5CE6BC" : "rgba(255,255,255,0.2)"};transform:scale(${i === step ? "1.05" : "1"});">
              <div style="font-size:21px;font-weight:900;">${esc(n.name)}</div>
              <div style="font-size:15px;font-weight:900;margin-top:10px;padding:5px 10px;border-radius:999px;display:inline-block;background:${i <= step ? "#5CE6BC;color:#092B20;" : "rgba(255,255,255,0.12);color:#CBD5E1;"}">${esc(n.badge)}</div>
            </div>
            ${i < 2 ? `<div style="text-align:center;font-size:30px;font-weight:900;color:${i < step ? "#5CE6BC" : "#64748B"};">→</div>` : ""}`).join("")}
        </div>
        <div class="clay-card" style="padding:18px 24px;border-radius:999px;text-align:center;font-size:22px;font-weight:900;background:linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;">
          ${esc(data.footer || "🔒 Lateral Movement Blocked Even Inside Private VPC")}
        </div>
        <div style="padding:0 12px;">${flowPacketSVG(p, "#5CE6BC", "mTLS")}</div>
      </div>`;
  }

  /* ---- EXPANSION 105-5: AIRFLOW DYNAMIC TASK MAPPING ---- */
  function renderAirflowDynamicMappingSim(data, p) {
    const mapped = p >= 0.45;
    const files = Array.isArray(data.items) && data.items.length ? data.items.slice(0, 4) : ["US.csv", "IN.csv", "EU.csv", "JP.csv"];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid ${!mapped ? "#FF6B57" : "rgba(255,107,87,0.35)"};padding:20px 26px;color:#fff;opacity:${mapped ? "0.6" : "1"};">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span style="font-size:23px;font-weight:900;">${esc(data.bad_title || "✕ Static Loop: 1 Task Processes All Files")}</span>
            <span style="font-size:16px;font-weight:900;background:#FF5A4E;padding:5px 12px;border-radius:999px;">${esc(data.bad_time || "40 min")}</span>
          </div>
          <div style="font-size:18px;font-weight:800;color:#FECACA;margin-top:8px;">${esc(data.bad_note || "If file #3 fails → rerun ALL files from scratch!")}</div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:22px 26px;color:#fff;transform:scale(${mapped ? "1.02" : "0.98"});">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:23px;font-weight:900;">${esc(data.good_title || "✓ .expand(file=files) Dynamic Mapping")}</span>
            <span style="font-size:16px;font-weight:900;background:#5CE6BC;color:#092B20;padding:5px 12px;border-radius:999px;">${esc(data.good_time || "10 min (4×)")}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(${files.length},1fr);gap:12px;">
            ${files.map((f, i) => `<div style="padding:14px 10px;border-radius:14px;text-align:center;font-weight:900;background:rgba(92,230,188,0.18);border:2px solid #5CE6BC;">
              <div style="font-size:14px;color:#A7F3D0;">Task [${i}]</div>
              <div style="font-size:19px;margin-top:4px;">${esc(f)}</div>
            </div>`).join("")}
          </div>
        </div>
      </div>`;
  }

  /* ---- MILESTONE 100-6: RATE LIMIT TOKEN BUCKET ---- */
  function renderRateLimitBucketSim(data, p) {
    const empty = p >= 0.55;
    const tokens = empty ? 0 : Math.max(1, 5 - Math.floor(p * 8));
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#13192B,#0B0F1A);border:3px solid ${empty ? "#FF5A4E" : "#5CE6BC"};padding:28px;color:#fff;text-align:center;">
          <div style="font-size:26px;font-weight:900;margin-bottom:16px;">${esc(data.title || "API Token Bucket (Limit: 5 req / sec)")}</div>
          <div style="display:flex;justify-content:center;gap:14px;margin-bottom:18px;">
            ${Array.from({ length: 5 }, (_, i) => `
              <div style="width:66px;height:66px;border-radius:50%;background:${i < tokens ? "linear-gradient(145deg,#FFE472,#F5B824)" : "rgba(255,255,255,0.08)"};border:3px solid ${i < tokens ? "#FFD84D" : "rgba(255,255,255,0.2)"};display:flex;align-items:center;justify-content:center;font-size:26px;font-weight:900;color:#231D08;">
                ${i < tokens ? "●" : ""}
              </div>`).join("")}
          </div>
          <div style="font-size:24px;font-weight:900;color:${empty ? "#FF9E8A" : "#7CF5D0"};">
            Tokens Left: ${tokens} / 5
          </div>
        </div>
        <div class="clay-card" style="padding:22px 28px;border-radius:999px;text-align:center;font-size:28px;font-weight:900;background:${empty ? "linear-gradient(145deg,#FF5A4E,#C92A2A);color:#fff;" : "linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;"}">
          ${empty ? esc(data.block_msg || "🛑 429 TOO MANY REQUESTS — BLOCKED!") : esc(data.ok_msg || "✓ 200 OK — Token Consumed")}
        </div>
      </div>`;
  }

  /* ---- EXPANSION 1: CTE vs NESTED SUBQUERY ---- */
  function renderCteVsSubquerySim(data, p) {
    const clean = p >= 0.45;
    const steps = Array.isArray(data.steps) && data.steps.length ? data.steps : [
      "1. WITH raw_orders AS (…)",
      "2. clean_orders AS (SELECT * FROM raw_orders)",
      "3. SELECT city, SUM(amt) FROM clean_orders;",
    ];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid ${!clean ? "#FF6B57" : "rgba(255,107,87,0.35)"};padding:22px 26px;color:#fff;opacity:${clean ? "0.58" : "1"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
            <span style="font-size:25px;font-weight:900;">${esc(data.bad_title || "✕ Nested Subquery (Spaghetti)")}</span>
            <span style="font-size:16px;font-weight:900;background:#FF5A4E;padding:5px 12px;border-radius:999px;">HARD TO DEBUG</span>
          </div>
          <div style="font-family:Consolas,monospace;font-size:18px;font-weight:800;line-height:1.5;color:#FECACA;background:rgba(0,0,0,0.3);padding:14px 18px;border-radius:14px;">
            ${esc(data.bad_sql || "SELECT * FROM (SELECT * FROM (SELECT id, amt FROM orders WHERE dt > '2026') t1 JOIN users t2) t3;")}
          </div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:22px 26px;color:#fff;transform:scale(${clean ? "1.02" : "0.98"});box-shadow:${clean ? "0 0 42px rgba(92,230,188,0.38)" : "none"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
            <span style="font-size:25px;font-weight:900;">${esc(data.good_title || "✓ WITH CTE (Readable Steps)")}</span>
            <span style="font-size:16px;font-weight:900;background:#5CE6BC;color:#092B20;padding:5px 12px;border-radius:999px;">CLEAN ✓</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:10px;">
            ${steps.map((s, i) => `<div style="font-family:Consolas,monospace;font-size:19px;font-weight:900;padding:12px 16px;border-radius:12px;background:${i === steps.length - 1 ? "linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;" : "rgba(255,255,255,0.12);color:#D1FAE5;"}">${esc(s)}</div>`).join("")}
          </div>
        </div>
      </div>`;
  }

  /* ---- EXPANSION 2: STAR SCHEMA vs SNOWFLAKE SCHEMA ---- */
  function renderStarVsSnowflakeSim(data, p) {
    const showStar = p >= 0.42;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:24px 26px;color:#fff;transform:scale(${showStar ? "1.02" : "0.98"});box-shadow:${showStar ? "0 0 40px rgba(92,230,188,0.35)" : "none"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.star_title || "⭐ Star Schema (Denormalized)")}</span>
            <span style="font-size:18px;font-weight:900;background:#5CE6BC;color:#092B20;padding:6px 14px;border-radius:999px;">${esc(data.star_badge || "3 JOINS • FAST ✓")}</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 1.2fr 1fr;gap:12px;align-items:center;text-align:center;font-size:19px;font-weight:900;">
            <div style="background:rgba(255,255,255,0.12);padding:14px;border-radius:14px;">${esc(data.dim1 || "dim_user")}</div>
            <div style="background:linear-gradient(145deg,#FFE472,#F5B824);color:#231D08;padding:18px;border-radius:16px;font-size:22px;">${esc(data.fact || "fact_orders")}</div>
            <div style="background:rgba(255,255,255,0.12);padding:14px;border-radius:14px;">${esc(data.dim2 || "dim_product")}</div>
          </div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#13192B,#0B0F1A);border:3px solid #38BDF8;padding:24px 26px;color:#fff;opacity:${showStar ? "0.78" : "1"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.sf_title || "❄️ Snowflake Schema (Normalized)")}</span>
            <span style="font-size:18px;font-weight:900;background:#38BDF8;color:#062033;padding:6px 14px;border-radius:999px;">${esc(data.sf_badge || "7 JOINS • LESS DUP")}</span>
          </div>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:17px;font-weight:900;text-align:center;">
            <div style="flex:1;background:rgba(56,189,248,0.18);padding:12px 6px;border-radius:12px;">fact_orders</div><span>→</span>
            <div style="flex:1;background:rgba(56,189,248,0.18);padding:12px 6px;border-radius:12px;">dim_prod</div><span>→</span>
            <div style="flex:1;background:rgba(56,189,248,0.18);padding:12px 6px;border-radius:12px;">sub_cat</div><span>→</span>
            <div style="flex:1;background:rgba(56,189,248,0.18);padding:12px 6px;border-radius:12px;">category</div>
          </div>
        </div>
        <div class="clay-card clay-gold" style="padding:14px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.footer || "Fast BI Dashboards → Star • Strict Normalization → Snowflake ✓")}
        </div>
      </div>`;
  }

  /* ---- EXPANSION 3: TLS 1.3 ENCRYPTED HANDSHAKE ---- */
  function renderTlsHandshakeSim(data, p) {
    const step = Math.min(2, Math.floor(p * 3 * 0.999));
    const msgs = Array.isArray(data.steps) && data.steps.length === 3 ? data.steps : [
      { dir: "→", label: "1. Client Hello (TLS 1.3 + Cipher)", col: "#38BDF8" },
      { dir: "←", label: "2. Server Cert + Public Key ✓", col: "#FFD84D" },
      { dir: "⇄", label: "3. Encrypted Channel Locked 🔒", col: "#5CE6BC" },
    ];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:20px;">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;text-align:center;">
          <div class="clay-card clay-white" style="padding:18px;font-size:26px;font-weight:900;color:#0F172A;">${esc(data.client || "📱 Client / Browser")}</div>
          <div class="clay-card clay-white" style="padding:18px;font-size:26px;font-weight:900;color:#0F172A;">${esc(data.server || "🖥 API Server")}</div>
        </div>
        ${msgs.map((m, i) => `
          <div class="clay-card" style="padding:22px 28px;border:3px solid ${i <= step ? m.col : "rgba(255,255,255,0.12)"};background:${i === step ? m.col : "rgba(19,25,43,0.85)"};color:${i === step ? "#0F172A" : "#E2E8F0"};display:flex;justify-content:space-between;align-items:center;opacity:${i <= step ? "1" : "0.4"};">
            <span style="font-size:25px;font-weight:900;">${esc(m.label)}</span>
            <span style="font-size:30px;font-weight:900;">${esc(m.dir)}</span>
          </div>`).join("")}
        <div class="clay-card clay-mint" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.footer || "Passwords & UPI tokens stay encrypted end-to-end ✓")}
        </div>
      </div>`;
  }

  /* ---- EXPANSION 4: SNOWPIPE AUTO-INGEST ---- */
  function renderSnowpipeIngestSim(data, p) {
    const stages = Array.isArray(data.stages) && data.stages.length ? data.stages : [
      { ico: "📦", t: "1. New File Hits S3", s: "events/2026-12-25.parquet", b: "UPLOAD" },
      { ico: "📣", t: "2. SQS Event Trigger", s: "Instant file notification", b: "AUTO" },
      { ico: "❄️", t: "3. Snowpipe Loads", s: "COPY INTO raw_events", b: "SERVERLESS" },
      { ico: "📊", t: "4. Table Live in Seconds", s: "Zero cron / zero idle WH", b: "< 60s ✓" },
    ];
    const active = Math.min(stages.length - 1, Math.floor(p * stages.length * 0.999));
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:14px;">
        ${stages.map((s, i) => `
          <div class="clay-card ${i === active ? "clay-gold" : (i < active ? "clay-mint" : "clay-white")}" style="padding:20px 26px;display:flex;justify-content:space-between;align-items:center;${i === active ? "transform:scale(1.03);box-shadow:0 0 38px rgba(255,216,77,0.45);" : ""}">
            <div style="display:flex;align-items:center;gap:18px;">
              <span style="font-size:34px;">${esc(s.ico)}</span>
              <div>
                <div style="font-size:26px;font-weight:900;">${esc(s.t)}</div>
                <div style="font-size:19px;font-weight:700;opacity:0.84;margin-top:3px;">${esc(s.s)}</div>
              </div>
            </div>
            <span style="font-size:16px;font-weight:900;background:rgba(0,0,0,0.16);padding:7px 14px;border-radius:999px;white-space:nowrap;">${i < active ? "DONE ✓" : esc(s.b)}</span>
          </div>
          ${i < stages.length - 1 ? `<div style="text-align:center;font-size:22px;font-weight:900;color:#5CE6BC;line-height:0.6;">↓</div>` : ""}`).join("")}
      </div>`;
  }

  /* ---- BATCH C-1: COHORT RETENTION HEATMAP ---- */
  function renderCohortRetentionSim(data, p) {
    const cohorts = Array.isArray(data.cohorts) && data.cohorts.length ? data.cohorts : [
      { label: "Jan", vals: [100, 62, 45, 38] },
      { label: "Feb", vals: [100, 68, 52, null] },
      { label: "Mar", vals: [100, 74, null, null] },
    ];
    const headers = Array.isArray(data.headers) && data.headers.length === 5 ? data.headers : ["Cohort", "M0", "M1", "M2", "M3"];
    const revealCol = Math.min(4, Math.max(1, Math.ceil(p * 4.5)));
    const cellBg = (v) => v >= 70 ? "#24A982" : (v >= 50 ? "#38BDF8" : (v >= 40 ? "#F5B824" : "#E05246"));
    const cellFg = (v) => (v >= 40 && v < 50) ? "#231D08" : "#FFFFFF";
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card clay-gold" style="padding:14px 26px;border-radius:999px;text-align:center;font-size:24px;font-weight:900;">
          ${esc(data.title || "Cohort Retention Heatmap — Spot Churn Early")}
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#13192B,#0B0F1A);border:2px solid rgba(255,255,255,0.12);padding:24px;color:#fff;display:flex;flex-direction:column;gap:12px;">
          <div style="display:grid;grid-template-columns:1.1fr 1fr 1fr 1fr 1fr;gap:10px;text-align:center;font-size:21px;font-weight:900;color:#FFD84D;">
            ${headers.map(h => `<span>${esc(h)}</span>`).join("")}
          </div>
          ${cohorts.map(c => `
            <div style="display:grid;grid-template-columns:1.1fr 1fr 1fr 1fr 1fr;gap:10px;align-items:center;">
              <span style="font-size:24px;font-weight:900;text-align:center;color:#E2E8F0;">${esc(c.label)}</span>
              ${c.vals.map((v, i) => {
                if (v === null || v === undefined || i >= revealCol) {
                  return `<div style="height:64px;border-radius:14px;background:rgba(255,255,255,0.06);"></div>`;
                }
                return `<div style="height:64px;border-radius:14px;background:${cellBg(v)};color:${cellFg(v)};display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:900;">${v}%</div>`;
              }).join("")}
            </div>`).join("")}
        </div>
        <div class="clay-card clay-mint" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.note || "Mar M1 jumped 62% → 74% (+12 pts retention!) ✓")}
        </div>
      </div>`;
  }

  /* ---- BATCH C-2: A/B TEST TRAFFIC SPLIT & WINNER ---- */
  function renderAbTestSplitSim(data, p) {
    const done = p >= 0.55;
    const pctA = Number(data.pct_a) || 9.2;
    const pctB = Number(data.pct_b) || 12.8;
    const barA = Math.round(easeOutCubic(Math.min(1, p / 0.55)) * 46);
    const barB = Math.round(easeOutCubic(Math.min(1, p / 0.55)) * 78);
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card clay-white" style="padding:18px 26px;text-align:center;font-size:26px;font-weight:900;color:#0F172A;">
          ${esc(data.split_label || "👥 100K Users • Random 50 / 50 Split")}
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:22px;">
          <div class="clay-card" style="background:linear-gradient(145deg,#1E293B,#0F172A);border:3px solid rgba(148,163,184,0.4);padding:24px;color:#fff;text-align:center;">
            <div style="font-size:23px;font-weight:900;color:#CBD5E1;">${esc(data.label_a || "Control A (Old)")}</div>
            <div style="font-size:48px;font-weight:900;margin:10px 0;color:#E2E8F0;">${pctA}%</div>
            <div style="height:26px;border-radius:999px;background:rgba(255,255,255,0.1);overflow:hidden;">
              <div style="width:${barA}%;height:100%;border-radius:999px;background:#94A3B8;"></div>
            </div>
            <div style="font-size:18px;font-weight:700;color:#94A3B8;margin-top:10px;">${esc(data.sub_a || "50K users")}</div>
          </div>
          <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:24px;color:#fff;text-align:center;transform:scale(${done ? "1.03" : "1"});box-shadow:${done ? "0 0 42px rgba(92,230,188,0.45)" : "none"};">
            <div style="font-size:23px;font-weight:900;color:#7CF5D0;">${esc(data.label_b || "Variant B (New) ✓")}</div>
            <div style="font-size:48px;font-weight:900;margin:10px 0;color:#5CE6BC;">${pctB}%</div>
            <div style="height:26px;border-radius:999px;background:rgba(255,255,255,0.1);overflow:hidden;">
              <div style="width:${barB}%;height:100%;border-radius:999px;background:#5CE6BC;box-shadow:0 0 20px #5CE6BC;"></div>
            </div>
            <div style="font-size:18px;font-weight:800;color:#B9F4E5;margin-top:10px;">${esc(data.sub_b || "50K users • WINNER")}</div>
          </div>
        </div>
        <div class="clay-card ${done ? "clay-gold" : "clay-white"}" style="padding:18px 26px;border-radius:999px;text-align:center;font-size:24px;font-weight:900;">
          ${esc(done ? (data.winner_note || "🏆 Variant B Wins: +39% Lift (p < 0.01 Significant!)") : "Collecting conversion data…")}
        </div>
      </div>`;
  }

  /* ---- BATCH C-3: DOUBLE-ENTRY ATOMIC LEDGER ---- */
  function renderDoubleEntryLedgerSim(data, p) {
    const committed = p >= 0.48;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:24px;font-weight:900;background:${committed ? "linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;" : "linear-gradient(145deg,#FFE472,#F5B824);color:#231D08;"}">
          ${esc(committed ? (data.done_banner || "✓ ATOMIC COMMIT: Both Entries Saved Together!") : (data.wait_banner || "⏳ Executing ACID Transfer Transaction…"))}
        </div>
        <div style="display:grid;grid-template-columns:1fr 90px 1fr;align-items:center;gap:10px;">
          <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid #FF6B57;padding:26px 20px;color:#fff;text-align:center;">
            <div style="font-size:22px;font-weight:900;color:#FF9E8A;">${esc(data.debit_title || "SENDER (DEBIT)")}</div>
            <div style="font-size:44px;font-weight:900;color:#FF6B57;margin:10px 0;">${esc(data.debit_amt || "−₹500")}</div>
            <div style="font-size:19px;font-weight:800;color:#FECACA;">${esc(data.debit_bal || "₹1,000 → ₹500")}</div>
          </div>
          <div style="text-align:center;font-size:38px;font-weight:900;color:#FFD84D;">⇄</div>
          <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:26px 20px;color:#fff;text-align:center;">
            <div style="font-size:22px;font-weight:900;color:#7CF5D0;">${esc(data.credit_title || "RECEIVER (CREDIT)")}</div>
            <div style="font-size:44px;font-weight:900;color:#5CE6BC;margin:10px 0;">${esc(data.credit_amt || "+₹500")}</div>
            <div style="font-size:19px;font-weight:800;color:#B9F4E5;">${esc(data.credit_bal || "₹200 → ₹700")}</div>
          </div>
        </div>
        <div class="clay-card clay-mint" style="padding:20px 28px;text-align:center;font-family:Consolas,monospace;font-size:26px;font-weight:900;">
          ${esc(data.balance_eq || "Σ (DEBIT + CREDIT) = −500 + 500 = 0 ✓")}
        </div>
      </div>`;
  }

  /* ---- BATCH C-4: SERVERLESS EVENT-DRIVEN PIPELINE ---- */
  function renderServerlessEventSim(data, p) {
    const stages = Array.isArray(data.stages) && data.stages.length ? data.stages : [
      { ico: "📦", title: "1. S3 File Upload", sub: "raw/orders.parquet arrives", cost: "event" },
      { ico: "📣", title: "2. EventBridge / SQS", sub: "Decoupled async trigger", cost: "queue" },
      { ico: "λ", title: "3. AWS Lambda", sub: "Auto-scales 0 → 50 workers", cost: "pay/ms" },
      { ico: "🔎", title: "4. Athena Query", sub: "Serverless SQL over Parquet", cost: "pay/TB" },
    ];
    const active = Math.min(stages.length - 1, Math.floor(p * stages.length * 0.999));
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:14px;">
        ${stages.map((s, i) => {
          const isAct = i === active;
          const done = i < active;
          return `
            <div class="clay-card ${isAct ? "clay-gold" : (done ? "clay-mint" : "clay-white")}" style="padding:20px 26px;display:flex;justify-content:space-between;align-items:center;${isAct ? "transform:scale(1.03);box-shadow:0 0 38px rgba(255,216,77,0.45);" : ""}">
              <div style="display:flex;align-items:center;gap:18px;">
                <div style="width:58px;height:58px;border-radius:16px;background:rgba(0,0,0,0.12);display:flex;align-items:center;justify-content:center;font-size:30px;font-weight:900;">${esc(s.ico || "⚡")}</div>
                <div>
                  <div style="font-size:27px;font-weight:900;">${esc(s.title)}</div>
                  <div style="font-size:19px;font-weight:700;opacity:0.84;margin-top:3px;">${esc(s.sub)}</div>
                </div>
              </div>
              <span style="font-size:17px;font-weight:900;background:rgba(0,0,0,0.16);padding:7px 14px;border-radius:999px;white-space:nowrap;">${done ? "DONE ✓" : esc(s.cost || "RUN")}</span>
            </div>
            ${i < stages.length - 1 ? `<div style="text-align:center;font-size:22px;font-weight:900;color:#5CE6BC;line-height:0.6;">↓</div>` : ""}`;
        }).join("")}
        <div class="clay-card clay-mint" style="margin-top:8px;padding:16px 26px;border-radius:999px;text-align:center;font-size:24px;font-weight:900;">
          ${esc(data.footer || "💸 Zero Idle Servers • Pay $0 When Nothing Runs ✓")}
        </div>
      </div>`;
  }

  /* ---- BATCH C-5: SYNC (SEQUENTIAL) vs ASYNC (PARALLEL GATHER) ---- */
  function renderAsyncVsSyncSim(data, p) {
    const t = Math.min(1, p * 1.15);
    const syncTotal = Math.round(t * 9);
    const asyncTotal = Math.min(3, Math.round(t * 9));
    const tasks = Array.isArray(data.tasks) && data.tasks.length === 3 ? data.tasks : ["API Call 1 (3s)", "API Call 2 (3s)", "API Call 3 (3s)"];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:24px;">
        <!-- Sync: one after another -->
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid #FF6B57;padding:24px 26px;color:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.sync_title || "1. Sync (Sequential Wait)")}</span>
            <span style="font-size:20px;font-weight:900;color:#FF9E8A;">${syncTotal}s / 9s</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;">
            ${tasks.map((lbl, i) => {
              const fill = Math.max(0, Math.min(100, (t * 9 - i * 3) / 3 * 100));
              return `<div style="height:48px;border-radius:12px;background:rgba(255,255,255,0.08);overflow:hidden;position:relative;">
                <div style="width:${fill}%;height:100%;background:#FF6B57;"></div>
                <span style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:17px;font-weight:900;">${esc(lbl)}</span>
              </div>`;
            }).join("")}
          </div>
        </div>
        <!-- Async: all 3 in parallel -->
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:24px 26px;color:#fff;box-shadow:0 0 42px rgba(92,230,188,0.35);">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.async_title || "2. Python asyncio.gather()")}</span>
            <span style="font-size:20px;font-weight:900;color:#7CF5D0;">${asyncTotal}s / 3s ✓</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:10px;">
            ${tasks.map(lbl => {
              const fill = Math.max(0, Math.min(100, (t * 9) / 3 * 100));
              return `<div style="height:36px;border-radius:10px;background:rgba(255,255,255,0.08);overflow:hidden;position:relative;">
                <div style="width:${fill}%;height:100%;background:#5CE6BC;"></div>
                <span style="position:absolute;inset:0;display:flex;align-items:center;padding-left:14px;font-size:17px;font-weight:900;color:${fill > 30 ? "#092B20" : "#fff"};">${esc(lbl)}</span>
              </div>`;
            }).join("")}
          </div>
        </div>
        <div class="clay-card clay-gold" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:24px;font-weight:900;">
          ${esc(data.footer || "3× Faster I/O — Zero Wasted Wait Time ✓")}
        </div>
      </div>`;
  }

  /* ---- BATCH B-1: DATA SKEW & KEY SALTING SIMULATOR ---- */
  function renderDataSkewSaltingSim(data, p) {
    const salted = p >= 0.48;
    const loads = salted
      ? (Array.isArray(data.after_loads) ? data.after_loads : [42, 44, 40, 43])
      : (Array.isArray(data.before_loads) ? data.before_loads : [12, 96, 15, 11]);
    const rawWorkers = Array.isArray(data.workers) ? data.workers : ["Worker 1", "Worker 2", "Worker 3", "Worker 4"];
    const names = rawWorkers.map((w, i) => (w && typeof w === "object") ? (w.label || w.name || `Worker ${i + 1}`) : String(w));
    const derivedLoads = rawWorkers.map((w, i) => {
      if (w && typeof w === "object") {
        const val = salted ? (w.after ?? w.pct ?? w.load) : (w.before ?? w.pct ?? w.load);
        if (val !== undefined && val !== null) return Number(val);
      }
      return loads[i] ?? 25;
    });
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;background:${salted ? "linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;" : "linear-gradient(145deg,#FF5A4E,#C92A2A);color:#fff;"}">
          ${esc(salted ? (data.after_banner || "🧂 SALTING APPLIED: key + _0..3 → Balanced Load ✓") : (data.before_banner || "⚠️ DATA SKEW! Worker 2 Hits 96% → OOM Crash!"))}
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#13192B,#0B0F1A);border:3px solid ${salted ? "#5CE6BC" : "#FF6B57"};padding:26px 28px;color:#fff;display:flex;flex-direction:column;gap:18px;">
          ${names.map((w, i) => {
            const pct = derivedLoads[i] ?? 25;
            const hot = pct >= 80;
            const col = hot ? "#FF5A4E" : (salted ? "#5CE6BC" : "#38BDF8");
            return `
              <div style="display:grid;grid-template-columns:150px 1fr 110px;align-items:center;gap:16px;">
                <span style="font-size:22px;font-weight:900;">${esc(w)}</span>
                <div style="height:36px;border-radius:999px;background:rgba(255,255,255,0.1);overflow:hidden;">
                  <div style="width:${pct}%;height:100%;border-radius:999px;background:${col};box-shadow:${hot ? "0 0 22px #FF5A4E" : "none"};"></div>
                </div>
                <span style="font-size:22px;font-weight:900;color:${col};text-align:right;">${pct}%${hot ? " ✕" : (salted ? " ✓" : "")}</span>
              </div>`;
          }).join("")}
        </div>
        <div class="code-card" style="width:100%;padding:18px 24px;text-align:center;">
          <div class="code-line active" style="font-size:23px;">${esc(data.code || 'salt_key = concat(user_id, "_", rand_0_to_3)')}</div>
        </div>
      </div>`;
  }

  /* ---- BATCH B-2: EAGER RAM SPIKE (OOM) vs LAZY STREAMING ---- */
  function renderMemoryVsLazySim(data, p) {
    const eagerPct = Math.min(98, Math.round(25 + easeOutCubic(Math.min(1, p / 0.55)) * 73));
    const lazyPct = Math.round(14 + 4 * Math.sin(p * Math.PI * 4));
    const oom = eagerPct >= 88;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:24px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid ${oom ? "#FF5A4E" : "#FF8E72"};padding:26px 28px;color:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:27px;font-weight:900;">${esc(data.eager_title || "🐼 Pandas Eager (read_csv)")}</span>
            <span style="font-size:20px;font-weight:900;background:${oom ? "#FF5A4E" : "#FFD84D"};color:${oom ? "#fff" : "#231D08"};padding:6px 14px;border-radius:999px;">${oom ? "OOM CRASH ✕" : `${eagerPct}% RAM`}</span>
          </div>
          <div style="height:38px;border-radius:999px;background:rgba(255,255,255,0.1);overflow:hidden;">
            <div style="width:${eagerPct}%;height:100%;border-radius:999px;background:${oom ? "#FF5A4E" : "#FF8E72"};box-shadow:0 0 24px #FF5A4E;"></div>
          </div>
          <div style="margin-top:12px;font-size:20px;font-weight:800;color:#FECACA;">${esc(data.eager_note || "Loads entire 10 GB CSV into RAM at once!")}</div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:26px 28px;color:#fff;box-shadow:0 0 42px rgba(92,230,188,0.32);">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:27px;font-weight:900;">${esc(data.lazy_title || "⚡ Polars Lazy (scan_csv)")}</span>
            <span style="font-size:20px;font-weight:900;background:#5CE6BC;color:#092B20;padding:6px 14px;border-radius:999px;">${lazyPct}% RAM ✓</span>
          </div>
          <div style="height:38px;border-radius:999px;background:rgba(255,255,255,0.1);overflow:hidden;">
            <div style="width:${lazyPct}%;height:100%;border-radius:999px;background:#5CE6BC;box-shadow:0 0 20px #5CE6BC;"></div>
          </div>
          <div style="margin-top:12px;font-size:20px;font-weight:800;color:#B9F4E5;">${esc(data.lazy_note || "Streams chunks + pushes filters down • Flat RAM ✓")}</div>
        </div>
        <div class="clay-card clay-gold" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:24px;font-weight:900;">
          ${esc(data.footer || "10× faster & zero MemoryError on big files ✓")}
        </div>
      </div>`;
  }

  /* ---- BATCH B-3: BATCH PILE-UP vs REAL-TIME STREAM ---- */
  function renderBatchVsStreamSim(data, p) {
    const pile = Math.min(6, Math.max(1, Math.ceil(p * 6)));
    const offset = Math.round(((p * 3) % 1) * 78);
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:24px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid #FF8E72;padding:24px 26px;color:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.batch_title || "1. Hourly Batch Job")}</span>
            <span style="font-size:18px;font-weight:900;background:#FF6B57;color:#fff;padding:6px 14px;border-radius:999px;">${esc(data.batch_lag || "60 min LAG")}</span>
          </div>
          <div style="display:flex;gap:10px;align-items:center;">
            ${Array.from({ length: 6 }, (_, i) => `
              <div style="flex:1;height:52px;border-radius:12px;background:${i < pile ? "#FF6B57" : "rgba(255,255,255,0.08)"};display:flex;align-items:center;justify-content:center;font-size:18px;font-weight:900;">${i < pile ? "📦" : ""}</div>`).join("")}
            <span style="font-size:22px;color:#FF9E8A;font-weight:900;white-space:nowrap;">⏳ Wait…</span>
          </div>
          <div style="margin-top:12px;font-size:19px;font-weight:800;color:#FECACA;">${esc(data.batch_note || "Events pile up until midnight cron runs!")}</div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:24px 26px;color:#fff;box-shadow:0 0 42px rgba(92,230,188,0.32);">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.stream_title || "2. Real-Time Streaming")}</span>
            <span style="font-size:18px;font-weight:900;background:#5CE6BC;color:#092B20;padding:6px 14px;border-radius:999px;">${esc(data.stream_lag || "2 sec LIVE ✓")}</span>
          </div>
          <div style="height:52px;border-radius:999px;background:rgba(92,230,188,0.14);border:2px solid #5CE6BC;position:relative;overflow:hidden;">
            ${[0, 1, 2, 3].map(i => `<div style="position:absolute;top:10px;left:${(offset + i * 24) % 94}%;width:32px;height:32px;border-radius:50%;background:#FFD84D;box-shadow:0 0 16px #FFD84D;"></div>`).join("")}
          </div>
          <div style="margin-top:12px;font-size:19px;font-weight:800;color:#B9F4E5;">${esc(data.stream_note || "Every event processed continuously as it arrives ✓")}</div>
        </div>
        <div class="clay-card clay-mint" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.footer || "Reports → Batch • Fraud & Live Dashboards → Streaming ✓")}
        </div>
      </div>`;
  }

  /* ---- BATCH B-4: SCD TYPE 1 (OVERWRITE) vs TYPE 2 (KEEP HISTORY) ---- */
  function renderScdHistoryTimelineSim(data, p) {
    const changed = p >= 0.38;
    const entity = data.entity || "Amit";
    const oldVal = data.old_val || "Mumbai";
    const newVal = data.new_val || "Pune";
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card clay-gold" style="padding:14px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(changed ? (data.event_after || `Event: ${entity} moved ${oldVal} → ${newVal}!`) : (data.event_before || `Initial Row: ${entity} lives in ${oldVal}`))}
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
          <!-- Left: SCD Type 1 (Overwrite) -->
          <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid #FF6B57;padding:22px;color:#fff;display:flex;flex-direction:column;gap:14px;">
            <div style="text-align:center;">
              <div style="font-size:25px;font-weight:900;color:#FF9E8A;">${esc(data.t1_title || "SCD Type 1")}</div>
              <div style="font-size:17px;font-weight:800;color:#FECACA;">Overwrite in Place</div>
            </div>
            <div style="background:rgba(255,90,78,0.22);border:2px solid #FF6B57;border-radius:14px;padding:20px 14px;text-align:center;font-family:Consolas,monospace;font-size:21px;font-weight:900;">
              ${esc(entity)} | ${esc(changed ? newVal : oldVal)}
            </div>
            <div style="text-align:center;font-size:18px;font-weight:900;color:#FF9E8A;margin-top:auto;">
              ${esc(changed ? (data.t1_note || `✕ "${oldVal}" history LOST forever!`) : "1 row stored")}
            </div>
          </div>
          <!-- Right: SCD Type 2 (Keep History) -->
          <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:22px;color:#fff;display:flex;flex-direction:column;gap:12px;box-shadow:0 0 36px rgba(92,230,188,0.3);">
            <div style="text-align:center;">
              <div style="font-size:25px;font-weight:900;color:#7CF5D0;">${esc(data.t2_title || "SCD Type 2 ✓")}</div>
              <div style="font-size:17px;font-weight:800;color:#B9F4E5;">Close Old + Insert New</div>
            </div>
            <div style="background:rgba(255,255,255,0.1);border-radius:14px;padding:12px;font-family:Consolas,monospace;font-size:17px;font-weight:800;opacity:${changed ? "0.68" : "1"};">
              ${esc(entity)} | ${esc(oldVal)} | <span style="color:${changed ? "#FF9E8A" : "#7CF5D0"};">active=${changed ? "FALSE" : "TRUE"}</span>
            </div>
            ${changed ? `
              <div style="background:linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;border-radius:14px;padding:12px;font-family:Consolas,monospace;font-size:17px;font-weight:900;">
                ${esc(entity)} | ${esc(newVal)} | active=TRUE ✓
              </div>` : ""}
            <div style="text-align:center;font-size:18px;font-weight:900;color:#7CF5D0;margin-top:auto;">
              ${esc(changed ? (data.t2_note || "✓ Full Audit History Preserved!") : "Ready for version tracking")}
            </div>
          </div>
        </div>
      </div>`;
  }

  /* ---- BATCH A-1: SQL JOIN ANIMATION (INNER / LEFT / RIGHT / FULL) ---- */
  function renderSqlJoinAnim(data, p) {
    const jtype = String(data.join_type || "LEFT").toUpperCase();
    const matched = p >= 0.35;
    const leftRows = Array.isArray(data.left_rows) && data.left_rows.length ? data.left_rows : [
      { id: "101", label: "Amit", ok: true },
      { id: "102", label: "Neha", ok: true },
      { id: "103", label: "Raj", ok: false },
    ];
    const rightRows = Array.isArray(data.right_rows) && data.right_rows.length ? data.right_rows : [
      { id: "101", label: "₹500", ok: true },
      { id: "102", label: "₹900", ok: true },
      { id: "104", label: "₹300", ok: false },
    ];
    const rowY = [40, 120, 200];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card clay-gold" style="padding:14px 26px;border-radius:999px;text-align:center;font-size:25px;font-weight:900;">
          ${esc(data.title || `${jtype} JOIN — Live Row Matching`)}
        </div>
        <div style="display:grid;grid-template-columns:1fr 120px 1fr;align-items:center;">
          <!-- Left Table -->
          <div style="display:flex;flex-direction:column;gap:14px;">
            <div style="text-align:center;font-size:22px;font-weight:900;color:#7CF5D0;background:rgba(92,230,188,0.14);padding:8px;border-radius:12px;">${esc(data.left_title || "users (LEFT)")}</div>
            ${leftRows.map(r => {
              const drop = matched && !r.ok && (jtype === "INNER" || jtype === "RIGHT");
              const warn = matched && !r.ok && !drop;
              return `<div class="clay-card" style="height:66px;padding:0 18px;display:flex;justify-content:space-between;align-items:center;font-size:22px;font-weight:900;background:${drop ? "rgba(30,41,59,0.4)" : (warn ? "linear-gradient(145deg,#FFE472,#F5B824)" : "linear-gradient(145deg,#F8FAFC,#E2E8F0)")};color:${drop ? "#64748B" : "#0F172A"};opacity:${drop ? "0.35" : "1"};${drop ? "text-decoration:line-through;" : ""}">
                <span>#${esc(r.id)}</span><span>${esc(r.label)}</span>
              </div>`;
            }).join("")}
          </div>
          <!-- Center Match Lines -->
          <svg width="120" height="240" viewBox="0 0 120 240" style="margin-top:44px;">
            ${[0, 1].map(i => `<path d="M 4 ${rowY[i]} L 116 ${rowY[i]}" fill="none" stroke="${matched ? "#5CE6BC" : "rgba(148,163,184,0.3)"}" stroke-width="${matched ? 7 : 3}" stroke-linecap="round"/>`).join("")}
            ${matched && jtype !== "INNER" ? `<text x="60" y="206" text-anchor="middle" fill="#FF9E8A" font-size="18" font-weight="900">NULL</text>` : ""}
          </svg>
          <!-- Right Table -->
          <div style="display:flex;flex-direction:column;gap:14px;">
            <div style="text-align:center;font-size:22px;font-weight:900;color:#93C5FD;background:rgba(56,189,248,0.14);padding:8px;border-radius:12px;">${esc(data.right_title || "orders (RIGHT)")}</div>
            ${rightRows.map(r => {
              const drop = matched && !r.ok && (jtype === "INNER" || jtype === "LEFT");
              const warn = matched && !r.ok && !drop;
              return `<div class="clay-card" style="height:66px;padding:0 18px;display:flex;justify-content:space-between;align-items:center;font-size:22px;font-weight:900;background:${drop ? "rgba(30,41,59,0.4)" : (warn ? "linear-gradient(145deg,#FFE472,#F5B824)" : "linear-gradient(145deg,#E0F2FE,#BAE6FD)")};color:${drop ? "#64748B" : "#0C4A6E"};opacity:${drop ? "0.35" : "1"};${drop ? "text-decoration:line-through;" : ""}">
                <span>#${esc(r.id)}</span><span>${esc(r.label)}</span>
              </div>`;
            }).join("")}
          </div>
        </div>
        <div class="clay-card clay-mint" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.note || (jtype === "INNER" ? "Only matching IDs kept (101, 102) ✓" : (jtype === "LEFT" ? "All LEFT kept • Unmatched #103 gets NULL ✓" : "Both sides kept with NULLs where unmatched ✓")))}
        </div>
      </div>`;
  }

  /* ---- BATCH A-2: PII MASKING & ROW-LEVEL SECURITY LENS ---- */
  function renderPiiMaskingLensSim(data, p) {
    const masked = p >= 0.45;
    const rows = Array.isArray(data.rows) && data.rows.length ? data.rows : [
      { name: "Amit", email: "amit@bank.in", mask: "a***@bank.in", region: "West", allowed: true },
      { name: "Neha", email: "neha@bank.in", mask: "n***@bank.in", region: "West", allowed: true },
      { name: "Raj", email: "raj@bank.in", mask: "r***@bank.in", region: "North", allowed: false },
    ];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;">
          <div class="clay-card ${!masked ? "clay-gold" : "clay-white"}" style="padding:16px;text-align:center;font-size:23px;font-weight:900;opacity:${!masked ? "1" : "0.5"};">
            ${esc(data.admin_role || "👑 ADMIN (Full View)")}
          </div>
          <div class="clay-card ${masked ? "clay-mint" : "clay-white"}" style="padding:16px;text-align:center;font-size:23px;font-weight:900;opacity:${masked ? "1" : "0.5"};box-shadow:${masked ? "0 0 34px rgba(92,230,188,0.5)" : "none"};">
            ${esc(data.restricted_role || "🔒 ANALYST (Masked + RLS)")}
          </div>
        </div>
        <div class="dtable" style="width:100%;">
          <div class="dtable-row" style="grid-template-columns:0.8fr 1.6fr 0.8fr;background:rgba(255,255,255,0.16);color:#FFD84D;font-size:24px;">
            <span>User</span><span>${masked ? "Masked Email 🔒" : "Raw Email ⚠️"}</span><span>Region</span>
          </div>
          ${rows.map(r => {
            const hideRls = masked && r.allowed === false;
            return `<div class="dtable-row" style="grid-template-columns:0.8fr 1.6fr 0.8fr;font-size:25px;opacity:${hideRls ? "0.24" : "1"};${hideRls ? "text-decoration:line-through;background:rgba(255,90,78,0.12);" : ""}">
              <span>${esc(r.name)}</span>
              <span style="font-family:Consolas,monospace;color:${masked ? "#7CF5D0" : "#FF9E8A"};font-weight:900;">${esc(masked ? r.mask : r.email)}</span>
              <span>${esc(hideRls ? "HIDDEN ✕" : r.region)}</span>
            </div>`;
          }).join("")}
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#1E1B3A,#141226);border:2px solid #5CE6BC;padding:18px 26px;text-align:center;font-size:23px;font-weight:900;color:#7CF5D0;">
          ${esc(masked ? (data.rls_note || "🔒 PII Hidden + North Region Blocked by Row-Level Security ✓") : (data.raw_note || "⚠️ Same table — switching role applies policies automatically!"))}
        </div>
      </div>`;
  }

  /* ---- BATCH A-3: PRIVATELINK vs NAT GATEWAY ---- */
  function renderPrivatelinkVsNatSim(data, p) {
    const showPl = p >= 0.45;
    const pktX = Math.round(60 + ((p * 2) % 1) * 760);
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:24px;">
        <!-- Top: NAT Gateway (Public Internet) -->
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid ${!showPl ? "#FF6B57" : "rgba(255,107,87,0.35)"};padding:24px 26px;color:#fff;opacity:${showPl ? "0.65" : "1"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.nat_title || "1. NAT Gateway Route")}</span>
            <span style="font-size:18px;font-weight:900;background:#FF5A4E;color:#fff;padding:6px 14px;border-radius:999px;">${esc(data.nat_cost || "HIGH EGRESS 💸")}</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 80px 1.2fr 80px 1fr;align-items:center;text-align:center;font-size:19px;font-weight:900;">
            <div style="background:rgba(255,255,255,0.12);padding:16px 8px;border-radius:14px;">${esc(data.src_label || "Private App")}</div>
            <span style="color:#FF8E72;font-size:26px;">→</span>
            <div style="background:rgba(255,90,78,0.28);border:2px dashed #FF6B57;padding:16px 8px;border-radius:14px;color:#FECACA;">${esc(data.nat_mid || "🌐 Public Internet")}</div>
            <span style="color:#FF8E72;font-size:26px;">→</span>
            <div style="background:rgba(255,255,255,0.12);padding:16px 8px;border-radius:14px;">${esc(data.dst_label || "S3 / Snowflake")}</div>
          </div>
        </div>
        <!-- Bottom: PrivateLink (AWS Backbone) -->
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:24px 26px;color:#fff;transform:scale(${showPl ? "1.02" : "0.98"});box-shadow:${showPl ? "0 0 44px rgba(92,230,188,0.4)" : "none"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.pl_title || "2. AWS PrivateLink Route")}</span>
            <span style="font-size:18px;font-weight:900;background:#5CE6BC;color:#092B20;padding:6px 14px;border-radius:999px;">${esc(data.pl_cost || "LOW COST • SAFE ✓")}</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 80px 1.2fr 80px 1fr;align-items:center;text-align:center;font-size:19px;font-weight:900;">
            <div style="background:rgba(92,230,188,0.18);border:2px solid #5CE6BC;padding:16px 8px;border-radius:14px;">${esc(data.src_label || "Private App")}</div>
            <span style="color:#7CF5D0;font-size:26px;">⇒</span>
            <div style="background:rgba(92,230,188,0.28);border:2px solid #5CE6BC;padding:16px 8px;border-radius:14px;color:#D1FAE5;">${esc(data.pl_mid || "🔒 Private Backbone")}</div>
            <span style="color:#7CF5D0;font-size:26px;">⇒</span>
            <div style="background:rgba(92,230,188,0.18);border:2px solid #5CE6BC;padding:16px 8px;border-radius:14px;">${esc(data.dst_label || "S3 / Snowflake")}</div>
          </div>
          <div style="margin-top:14px;background:rgba(255,255,255,0.08);height:12px;border-radius:999px;position:relative;overflow:hidden;">
            <div style="position:absolute;left:${Math.min(88, Math.round(pktX / 10))}%;top:0;width:80px;height:12px;border-radius:999px;background:#FFD84D;box-shadow:0 0 16px #FFD84D;"></div>
          </div>
        </div>
        <div class="clay-card clay-mint" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.note || "Private IP only • Zero public exposure & lower egress bill ✓")}
        </div>
      </div>`;
  }

  /* ---- BATCH A-4: WAREHOUSE AUTOSCALE & AUTO-SUSPEND ---- */
  function renderWarehouseAutoscaleSim(data, p) {
    const phase = p < 0.34 ? 0 : (p < 0.7 ? 1 : 2);
    const states = [
      { title: "1. Traffic Spike Hits", size: "XS → L", q: "18 queries queued", credits: "8 cr/hr", bar: 86, col: "#FF8E72" },
      { title: "2. Multi-Cluster Clears Load", size: "2× Clusters", q: "0 queued • Fast!", credits: "16 cr/hr", bar: 100, col: "#FFD84D" },
      { title: "3. Idle 60s → AUTO-SUSPEND", size: "SUSPENDED", q: "0 queries", credits: "0 cr/hr ✓", bar: 4, col: "#5CE6BC" },
    ];
    const st = states[phase];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;">
          ${states.map((s, i) => `
            <div class="clay-card ${i === phase ? (i === 2 ? "clay-mint" : "clay-gold") : "clay-white"}" style="padding:18px 12px;text-align:center;opacity:${i === phase ? "1" : "0.52"};transform:scale(${i === phase ? "1.05" : "0.97"});">
              <div style="font-size:17px;font-weight:900;">${esc(s.title)}</div>
              <div style="font-size:26px;font-weight:900;margin-top:8px;">${esc(s.size)}</div>
              <div style="font-size:16px;font-weight:800;margin-top:6px;">${esc(s.credits)}</div>
            </div>`).join("")}
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#13192B,#0B0F1A);border:3px solid ${st.col};padding:26px 28px;color:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.meter_label || "Compute / Credit Burn")}</span>
            <span style="font-size:28px;font-weight:900;color:${st.col};">${esc(st.credits)}</span>
          </div>
          <div style="height:36px;border-radius:999px;background:rgba(255,255,255,0.1);overflow:hidden;">
            <div style="width:${st.bar}%;height:100%;border-radius:999px;background:${st.col};box-shadow:0 0 22px ${st.col};"></div>
          </div>
          <div style="margin-top:14px;font-size:22px;font-weight:800;color:#CBD5E1;text-align:center;">${esc(st.q)}</div>
        </div>
        <div class="code-card" style="width:100%;padding:18px 24px;text-align:center;">
          <div class="code-line active" style="font-size:24px;">${esc(data.sql || "ALTER WAREHOUSE bi_wh SET AUTO_SUSPEND = 60 AUTO_RESUME = TRUE;")}</div>
        </div>
      </div>`;
  }

  /* ---- BATCH A-5: AIRFLOW XCOM TRAP vs S3 URI POINTER ---- */
  function renderXcomVsS3Sim(data, p) {
    const good = p >= 0.45;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:24px;">
        <!-- Bad: Push DataFrame into XCom -->
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid ${!good ? "#FF5A4E" : "rgba(255,90,78,0.35)"};padding:24px 26px;color:#fff;opacity:${good ? "0.6" : "1"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.bad_title || "✕ Push Full DataFrame to XCom")}</span>
            <span style="font-size:18px;font-weight:900;background:#FF5A4E;color:#fff;padding:6px 14px;border-radius:999px;">OOM CRASH</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 70px 1.2fr;align-items:center;text-align:center;gap:10px;font-size:21px;font-weight:900;">
            <div style="background:rgba(255,90,78,0.25);padding:18px 10px;border-radius:14px;">${esc(data.bad_payload || "📦 5 GB DataFrame")}</div>
            <span style="font-size:28px;color:#FF8E72;">→</span>
            <div style="background:#FF5A4E;padding:18px 10px;border-radius:14px;">${esc(data.bad_result || "🗄 Airflow DB Choked!")}</div>
          </div>
        </div>
        <!-- Good: Write to S3, Pass Tiny URI -->
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:24px 26px;color:#fff;transform:scale(${good ? "1.02" : "0.98"});box-shadow:${good ? "0 0 42px rgba(92,230,188,0.4)" : "none"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.good_title || "✓ Data in S3 • Only URI in XCom")}</span>
            <span style="font-size:18px;font-weight:900;background:#5CE6BC;color:#092B20;padding:6px 14px;border-radius:999px;">42 BYTES ✓</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 70px 1.2fr;align-items:center;text-align:center;gap:10px;font-size:21px;font-weight:900;">
            <div style="background:rgba(92,230,188,0.2);border:2px solid #5CE6BC;padding:18px 10px;border-radius:14px;font-family:Consolas,monospace;font-size:18px;">${esc(data.good_payload || "s3://lake/dt.parquet")}</div>
            <span style="font-size:28px;color:#7CF5D0;">→</span>
            <div style="background:linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;padding:18px 10px;border-radius:14px;">${esc(data.good_result || "🗄 DB Fast & Clean ✓")}</div>
          </div>
        </div>
        <div class="clay-card clay-gold" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.note || "Rule: Big data in Object Storage • Tiny pointers in XCom ✓")}
        </div>
      </div>`;
  }

  /* ---- SQL VISUAL 1: OLYMPIC PODIUM TIE ANIMATION (ROW_NUMBER vs RANK vs DENSE_RANK) ---- */
  function renderRankPodiumSim(data, p) {
    const step = p < 0.28 ? 1 : (p < 0.56 ? 2 : 3);
    const items = Array.isArray(data.items) && data.items.length >= 3 ? data.items : [
      { name: "Amit", val: "₹100K" },
      { name: "Neha", val: "₹100K (TIE!)" },
      { name: "Raj", val: "₹90K" },
    ];
    const titles = Array.isArray(data.col_titles) && data.col_titles.length === 3 ? data.col_titles : [
      { name: "ROW_NUMBER()", tag: "UNIQUE", col: "#38BDF8" },
      { name: "RANK()", tag: "SKIPS GAP", col: "#FF6B57" },
      { name: "DENSE_RANK()", tag: "NO GAP ✓", col: "#5CE6BC" },
    ];
    const chip = (rank, name, val, bg, fg, show, extra = "") => `
      <div class="clay-card" style="padding:14px 12px;background:${bg};color:${fg};text-align:center;opacity:${show ? "1" : "0.18"};transform:scale(${show ? "1" : "0.92"});${extra}">
        <div style="font-size:28px;font-weight:900;line-height:1.1;">${esc(rank)}</div>
        <div style="font-size:21px;font-weight:900;margin-top:4px;">${esc(name)}</div>
        <div style="font-size:15px;font-weight:800;opacity:0.84;margin-top:2px;">${esc(val)}</div>
      </div>`;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:20px;">
        <div class="clay-card clay-gold" style="padding:14px 26px;border-radius:999px;text-align:center;font-size:24px;font-weight:900;">
          ${esc(step === 1 ? (data.s1_msg || "Step 1: Amit starts at ₹100K → All give #1") : (step === 2 ? (data.s2_msg || "Step 2: Neha TIES ₹100K! Watch #1 vs #2") : (data.s3_msg || "Step 3: Raj ₹90K → RANK skips #2 • DENSE_RANK = #2 ✓")))}
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;align-items:start;">
          <!-- Col 1: ROW_NUMBER -->
          <div style="background:rgba(56,189,248,0.08);border:2px solid rgba(56,189,248,0.45);border-radius:22px;padding:14px 10px;display:flex;flex-direction:column;gap:12px;">
            <div style="text-align:center;">
              <div style="font-size:20px;font-weight:900;color:#38BDF8;">${esc(titles[0].name)}</div>
              <div style="font-size:13px;font-weight:900;background:#38BDF8;color:#062033;display:inline-block;padding:3px 10px;border-radius:999px;margin-top:4px;">${esc(titles[0].tag)}</div>
            </div>
            ${chip("#1", items[0].name, items[0].val, "linear-gradient(145deg,#E0F2FE,#BAE6FD)", "#0C4A6E", step >= 1)}
            ${chip("#2", items[1].name, items[1].val, "linear-gradient(145deg,#FFE472,#F5B824)", "#231D08", step >= 2)}
            ${chip("#3", items[2].name, items[2].val, "linear-gradient(145deg,#E0F2FE,#BAE6FD)", "#0C4A6E", step >= 3)}
          </div>
          <!-- Col 2: RANK -->
          <div style="background:rgba(255,107,87,0.08);border:2px solid rgba(255,107,87,0.5);border-radius:22px;padding:14px 10px;display:flex;flex-direction:column;gap:12px;">
            <div style="text-align:center;">
              <div style="font-size:20px;font-weight:900;color:#FF8E72;">${esc(titles[1].name)}</div>
              <div style="font-size:13px;font-weight:900;background:#FF6B57;color:#fff;display:inline-block;padding:3px 10px;border-radius:999px;margin-top:4px;">${esc(titles[1].tag)}</div>
            </div>
            ${chip("🥇 #1", items[0].name, items[0].val, "linear-gradient(145deg,#FFE472,#F5B824)", "#231D08", step >= 1)}
            ${chip("🥇 #1", items[1].name, items[1].val, "linear-gradient(145deg,#FFE472,#F5B824)", "#231D08", step >= 2)}
            <div style="padding:12px 8px;border:2px dashed #FF5A4E;border-radius:16px;text-align:center;color:#FF9E8A;font-size:17px;font-weight:900;background:rgba(255,90,78,0.14);opacity:${step >= 3 ? "1" : "0.18"};">
              ✕ #2 SKIPPED!
            </div>
            ${chip("🥉 #3", items[2].name, items[2].val, "linear-gradient(145deg,#FF7E66,#C93524)", "#fff", step >= 3)}
          </div>
          <!-- Col 3: DENSE_RANK -->
          <div style="background:rgba(92,230,188,0.08);border:2px solid rgba(92,230,188,0.55);border-radius:22px;padding:14px 10px;display:flex;flex-direction:column;gap:12px;">
            <div style="text-align:center;">
              <div style="font-size:20px;font-weight:900;color:#7CF5D0;">${esc(titles[2].name)}</div>
              <div style="font-size:13px;font-weight:900;background:#5CE6BC;color:#092B20;display:inline-block;padding:3px 10px;border-radius:999px;margin-top:4px;">${esc(titles[2].tag)}</div>
            </div>
            ${chip("🥇 #1", items[0].name, items[0].val, "linear-gradient(145deg,#FFE472,#F5B824)", "#231D08", step >= 1)}
            ${chip("🥇 #1", items[1].name, items[1].val, "linear-gradient(145deg,#FFE472,#F5B824)", "#231D08", step >= 2)}
            ${chip("🥈 #2 ✓", items[2].name, items[2].val, "linear-gradient(145deg,#5CE6BC,#24A982)", "#092B20", step >= 3, step >= 3 ? "box-shadow:0 0 30px rgba(92,230,188,0.6);" : "")}
          </div>
        </div>
        <div class="clay-card clay-mint" style="padding:14px 24px;border-radius:999px;text-align:center;font-size:23px;font-weight:900;">
          ${esc(data.footer || "2 Gold Medals (1, 1) → RANK skips Silver • DENSE_RANK keeps #2 ✓")}
        </div>
      </div>`;
  }

  /* ---- SQL VISUAL 2: GROUP BY (COLLAPSE) vs WINDOW OVER() (KEEP ROWS) ---- */
  function renderGroupVsWindowSim(data, p) {
    const collapsed = p >= 0.42;
    const rows = Array.isArray(data.rows) && data.rows.length ? data.rows : [
      { name: "Amit", val: "₹100K", badge: "#1" },
      { name: "Neha", val: "₹100K", badge: "#1" },
      { name: "Raj", val: "₹90K", badge: "#2" },
      { name: "Priya", val: "₹80K", badge: "#3" },
    ];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:22px;align-items:stretch;">
          <!-- Left: GROUP BY collapses rows -->
          <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid #FF6B57;padding:22px;color:#fff;display:flex;flex-direction:column;justify-content:space-between;gap:14px;">
            <div style="text-align:center;">
              <div style="font-size:27px;font-weight:900;color:#FF9E8A;">${esc(data.left_title || "GROUP BY")}</div>
              <div style="font-size:17px;font-weight:800;color:#FECACA;margin-top:4px;">${esc(data.left_sub || "Squashes rows into 1!")}</div>
            </div>
            ${collapsed ? `
              <div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;">
                <div style="font-size:26px;color:#FF9E8A;">⬇ collapsed ⬇</div>
                <div class="clay-card" style="width:100%;padding:28px 16px;background:linear-gradient(145deg,#FF7E66,#C93524);color:#fff;text-align:center;">
                  <div style="font-size:28px;font-weight:900;">${esc(data.collapsed_val || "AVG: ₹92.5K")}</div>
                  <div style="font-size:18px;font-weight:800;margin-top:6px;">${esc(data.collapsed_sub || "1 row left • Names LOST ✕")}</div>
                </div>
              </div>
            ` : `
              <div style="display:flex;flex-direction:column;gap:10px;">
                ${rows.map(r => `<div style="background:rgba(255,255,255,0.12);padding:12px 16px;border-radius:12px;display:flex;justify-content:space-between;font-size:20px;font-weight:800;"><span>${esc(r.name)}</span><span>${esc(r.val)}</span></div>`).join("")}
              </div>
            `}
            <div style="text-align:center;font-size:18px;font-weight:900;color:#FF9E8A;background:rgba(255,90,78,0.16);padding:10px;border-radius:12px;">
              ${esc(data.left_note || "✕ Can't see who is #2!")}
            </div>
          </div>

          <!-- Right: WINDOW OVER() keeps all rows -->
          <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:22px;color:#fff;display:flex;flex-direction:column;justify-content:space-between;gap:14px;box-shadow:0 0 38px rgba(92,230,188,0.28);">
            <div style="text-align:center;">
              <div style="font-size:27px;font-weight:900;color:#7CF5D0;">${esc(data.right_title || "WINDOW OVER()")}</div>
              <div style="font-size:17px;font-weight:800;color:#B9F4E5;margin-top:4px;">${esc(data.right_sub || "Keeps ALL rows intact!")}</div>
            </div>
            <div style="display:flex;flex-direction:column;gap:10px;">
              ${rows.map(r => `
                <div style="background:rgba(92,230,188,0.15);border:2px solid rgba(92,230,188,0.45);padding:11px 14px;border-radius:12px;display:flex;justify-content:space-between;align-items:center;font-size:20px;font-weight:900;">
                  <span>${esc(r.name)} <small style="opacity:0.8;">${esc(r.val)}</small></span>
                  <span style="background:${collapsed ? "#FFD84D" : "rgba(255,255,255,0.2)"};color:${collapsed ? "#231D08" : "#fff"};padding:3px 10px;border-radius:999px;font-size:17px;">${collapsed ? esc(r.badge) : "…"}</span>
                </div>`).join("")}
            </div>
            <div style="text-align:center;font-size:18px;font-weight:900;color:#7CF5D0;background:rgba(92,230,188,0.18);padding:10px;border-radius:12px;">
              ${esc(data.right_note || "✓ All 4 names + ranks kept!")}
            </div>
          </div>
        </div>
        <div class="code-card" style="width:100%;padding:16px 24px;text-align:center;">
          <div class="code-line active" style="font-size:23px;">${esc(data.sql || "SELECT name, salary, DENSE_RANK() OVER(ORDER BY salary DESC) FROM emp;")}</div>
        </div>
      </div>`;
  }

  /* ---- BANK UPI 1: IMPOSSIBLE TRAVEL GEO-FRAUD DETECTOR ---- */
  function renderUpiGeoFraudSim(data, p) {
    const flagged = p >= 0.48;
    const riskStart = Number.isFinite(Number(data.risk_start)) ? Number(data.risk_start) : 15;
    const riskEnd = Number.isFinite(Number(data.risk_end)) ? Number(data.risk_end) : 94;
    const score = Math.round(riskStart + easeOutCubic(Math.min(1, Math.max(0, (p - 0.15) / 0.55))) * (riskEnd - riskStart));
    const arcLen = Math.round(Math.min(1, Math.max(0, (p - 0.1) / 0.42)) * 100);
    const barColor = score > 75 ? "#FF5A4E" : (score > 45 ? "#FFD84D" : "#5CE6BC");
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <!-- Two-Location Anomaly Card -->
        <div class="clay-card" style="background:linear-gradient(145deg,#13192B,#0B0F1A);border:3px solid ${flagged ? "#FF5A4E" : "#38BDF8"};padding:26px 28px;color:#fff;box-shadow:0 0 42px ${flagged ? "rgba(255,90,78,0.35)" : "rgba(56,189,248,0.2)"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;">
            <span style="font-size:24px;font-weight:900;color:#CBD5E1;letter-spacing:0.8px;">${esc(data.header || "SAME ACCOUNT • 2 MINUTES APART")}</span>
            <span style="font-size:18px;font-weight:900;background:${flagged ? "#FF5A4E" : "#38BDF8"};color:${flagged ? "#fff" : "#062033"};padding:6px 14px;border-radius:999px;">${flagged ? esc(data.flag_badge || "🚨 IMPOSSIBLE!") : esc(data.track_badge || "TRACKING…")}</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 180px 1fr;align-items:center;gap:6px;">
            <div class="clay-card clay-mint" style="padding:22px 18px;text-align:center;">
              <div style="font-size:34px;line-height:1;">${esc(data.ico_a || "📍")}</div>
              <div style="font-size:30px;font-weight:900;margin-top:6px;">${esc(data.loc_a || "Mumbai")}</div>
              <div style="font-size:20px;font-weight:800;opacity:0.85;margin-top:4px;">${esc(data.time_a || "10:00 AM")}</div>
              <div style="margin-top:10px;background:rgba(0,0,0,0.16);border-radius:12px;padding:8px;font-size:20px;font-weight:900;">${esc(data.action_a || "₹500 Coffee")}<br/><small style="font-size:15px;">${esc(data.sub_a || "Known Phone ✓")}</small></div>
            </div>
            <div style="text-align:center;">
              <svg width="180" height="90" viewBox="0 0 180 90">
                <path d="M 8 72 Q 90 -8 172 72" fill="none" stroke="${flagged ? "#FF5A4E" : "#FFD84D"}" stroke-width="6" stroke-dasharray="10 8" stroke-linecap="round" opacity="${(arcLen > 5 ? 1 : 0.25)}"/>
                <circle cx="${Math.round(8 + 1.64 * arcLen)}" cy="${Math.round(72 - 42 * Math.sin(Math.PI * arcLen / 100))}" r="10" fill="${flagged ? "#FF5A4E" : "#FFD84D"}" stroke="#fff" stroke-width="3"/>
              </svg>
              <div style="background:${flagged ? "#FF5A4E" : "#FFD84D"};color:${flagged ? "#fff" : "#231D08"};border-radius:999px;padding:6px 12px;font-size:19px;font-weight:900;white-space:nowrap;">${esc(data.jump_label || "920 km • 2 min!")}</div>
            </div>
            <div class="clay-card" style="background:linear-gradient(145deg,#FF7E66,#C93524);color:#fff;padding:22px 18px;text-align:center;opacity:${arcLen > 45 ? "1" : "0.4"};transform:scale(${flagged ? "1.04" : "0.96"});">
              <div style="font-size:34px;line-height:1;">${esc(data.ico_b || "📍")}</div>
              <div style="font-size:30px;font-weight:900;margin-top:6px;">${esc(data.loc_b || "Delhi")}</div>
              <div style="font-size:20px;font-weight:800;opacity:0.9;margin-top:4px;">${esc(data.time_b || "10:02 AM")}</div>
              <div style="margin-top:10px;background:rgba(0,0,0,0.24);border-radius:12px;padding:8px;font-size:20px;font-weight:900;">${esc(data.action_b || "₹45,000 Send")}<br/><small style="font-size:15px;">${esc(data.sub_b || "NEW Device! ✕")}</small></div>
            </div>
          </div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#1E1B2E,#141220);border:2px solid rgba(255,255,255,0.12);padding:24px 28px;color:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.risk_title || "⚡ Real-Time Risk Score (< 100ms)")}</span>
            <span style="font-size:32px;font-weight:900;color:${barColor};">${score} / 100</span>
          </div>
          <div style="height:34px;border-radius:999px;background:rgba(255,255,255,0.1);overflow:hidden;">
            <div style="width:${score}%;height:100%;border-radius:999px;background:${barColor};box-shadow:0 0 24px ${barColor};"></div>
          </div>
        </div>
        <div class="clay-card" style="padding:20px 30px;border-radius:999px;text-align:center;font-size:28px;font-weight:900;background:${flagged ? "linear-gradient(145deg,#FF5A4E,#C92A2A);color:#fff;" : "linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;"}">
          ${flagged ? esc(data.hold_text || "🛑 HOLD + OTP ALERT SENT!") : esc(data.monitor_text || "✓ Monitoring Event…")}
        </div>
      </div>`;
  }

  /* ---- BANK UPI 2: LIVE LEDGER RECONCILIATION MATCHER ---- */
  function renderLedgerMatchSim(data, p) {
    const rows = Array.isArray(data.rows) && data.rows.length ? data.rows : [
      { id: "UTR #101", left: "₹25,000", right: "₹25,000", state: "ok", label: "MATCH ✓" },
      { id: "UTR #102", left: "₹18,000", right: "₹18,000", state: "ok", label: "MATCH ✓" },
      { id: "UTR #103", left: "₹45,000", right: "MISSING", state: "bad", label: "MISSING ✕" },
      { id: "UTR #104", left: "₹10,000", right: "₹10K ×2", state: "bad", label: "DUP ✕" },
    ];
    const step = Math.min(rows.length - 1, Math.floor(p * rows.length * 0.999));
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:16px;">
        <div style="display:grid;grid-template-columns:1fr 170px 1fr;gap:12px;text-align:center;font-size:22px;font-weight:900;color:#FFD84D;">
          <div style="background:rgba(255,255,255,0.1);padding:12px;border-radius:14px;">${esc(data.left_title || "🏦 Bank CBS")}</div>
          <div style="padding:12px;">${esc(data.mid_title || "MATCH?")}</div>
          <div style="background:rgba(255,255,255,0.1);padding:12px;border-radius:14px;">${esc(data.right_title || "📱 UPI Switch")}</div>
        </div>
        ${rows.map((r, i) => {
          const shown = i <= step;
          const isBad = r.state === "bad";
          const midBg = !shown ? "rgba(255,255,255,0.08)" : (isBad ? "#FF5A4E" : "#5CE6BC");
          const midFg = !shown ? "#94A3B8" : (isBad ? "#fff" : "#092B20");
          return `
            <div style="display:grid;grid-template-columns:1fr 170px 1fr;gap:12px;align-items:center;opacity:${shown ? "1" : "0.42"};">
              <div class="clay-card clay-white" style="padding:18px 20px;display:flex;justify-content:space-between;align-items:center;font-size:22px;font-weight:900;color:#0F172A;">
                <span>${esc(r.id)}</span><span>${esc(r.left ?? r.cbs ?? "")}</span>
              </div>
              <div style="background:${midBg};color:${midFg};border-radius:999px;padding:12px 8px;text-align:center;font-size:19px;font-weight:900;white-space:nowrap;box-shadow:${shown && isBad ? "0 0 26px rgba(255,90,78,0.65)" : "none"};">
                ${shown ? esc(r.label || (isBad ? "MISMATCH ✕" : "MATCH ✓")) : "…"}
              </div>
              <div class="clay-card" style="padding:18px 20px;display:flex;justify-content:space-between;align-items:center;font-size:22px;font-weight:900;background:${shown && isBad ? "linear-gradient(145deg,#FF7E66,#C93524);color:#fff;" : "linear-gradient(145deg,#F8FAFC,#E2E8F0);color:#0F172A;"}">
                <span>${esc(r.id)}</span><span>${esc(r.right ?? r.upi ?? "")}</span>
              </div>
            </div>`;
        }).join("")}
        <div class="clay-card" style="margin-top:8px;padding:20px 28px;border-radius:20px;text-align:center;font-size:25px;font-weight:900;background:${step >= Math.min(2, rows.length - 1) ? "linear-gradient(145deg,#FF5A4E,#B91C1C);color:#fff;" : "linear-gradient(145deg,#1E293B,#0F172A);color:#CBD5E1;"}">
          ${step >= Math.min(2, rows.length - 1) ? esc(data.bad_summary || "⚖️ CBS (₹98K) ≠ UPI (₹63K) → PIPELINE BLOCKED & ALERTED!") : esc(data.wait_summary || "Matching source vs target records…")}
        </div>
      </div>`;
  }

  /* ---- BANK UPI 3: IDEMPOTENCY KEY (NO DOUBLE DEBIT) ---- */
  function renderIdempotencySim(data, p) {
    const tap2 = p >= 0.42;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card clay-mint" style="padding:24px 28px;display:flex;align-items:center;justify-content:space-between;gap:16px;">
          <div>
            <div style="font-size:28px;font-weight:900;">${esc(data.tap1_title || '1. User Taps "PAY ₹500"')}</div>
            <div style="font-family:Consolas,monospace;font-size:22px;font-weight:800;margin-top:6px;background:rgba(0,0,0,0.14);padding:6px 14px;border-radius:10px;display:inline-block;">${esc(data.tap1_key || 'key: "TXN_99" (NEW)')}</div>
          </div>
          <div style="text-align:right;white-space:nowrap;">
            <div style="font-size:26px;font-weight:900;">${esc(data.tap1_result || "DEBITED ₹500 ✓")}</div>
            <div style="font-size:18px;font-weight:800;opacity:0.85;">${esc(data.tap1_sub || "Key saved in DB")}</div>
          </div>
        </div>
        <div class="clay-card" style="padding:24px 28px;display:flex;align-items:center;justify-content:space-between;gap:16px;background:${tap2 ? "linear-gradient(145deg,#FFE472,#F5B824);color:#231D08;" : "rgba(30,41,59,0.55);color:#94A3B8;"}border:3px solid ${tap2 ? "#FFD84D" : "rgba(148,163,184,0.3)"};transform:scale(${tap2 ? "1.03" : "0.97"});box-shadow:${tap2 ? "0 0 42px rgba(255,216,77,0.45)" : "none"};">
          <div>
            <div style="font-size:28px;font-weight:900;">${esc(data.tap2_title || "2. Slow Net → Taps Again!")}</div>
            <div style="font-family:Consolas,monospace;font-size:22px;font-weight:800;margin-top:6px;background:rgba(0,0,0,0.14);padding:6px 14px;border-radius:10px;display:inline-block;">${esc(data.tap2_key || 'key: "TXN_99" (SAME!)')}</div>
          </div>
          <div style="text-align:right;white-space:nowrap;">
            <div style="font-size:26px;font-weight:900;">${tap2 ? esc(data.tap2_result || "🔒 BLOCKED (₹0)") : "Waiting…"}</div>
            <div style="font-size:18px;font-weight:800;opacity:0.86;">${tap2 ? esc(data.tap2_sub || "Key already exists!") : ""}</div>
          </div>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
          <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid #FF5A4E;padding:24px;text-align:center;color:#fff;">
            <div style="font-size:20px;font-weight:800;color:#FF9E8A;">${esc(data.bad_title || "WITHOUT KEY ✕")}</div>
            <div style="font-size:34px;font-weight:900;margin-top:8px;">${esc(data.bad_val || "₹1,000 → ₹0")}</div>
            <div style="font-size:19px;font-weight:700;color:#FF9E8A;margin-top:4px;">${esc(data.bad_sub || "Double Debited!")}</div>
          </div>
          <div class="clay-card clay-mint" style="padding:24px;text-align:center;box-shadow:0 0 36px rgba(92,230,188,0.4);">
            <div style="font-size:20px;font-weight:900;opacity:0.82;">${esc(data.good_title || "WITH IDEMPOTENCY ✓")}</div>
            <div style="font-size:34px;font-weight:900;margin-top:8px;">${esc(data.good_val || "₹1,000 → ₹500")}</div>
            <div style="font-size:19px;font-weight:800;margin-top:4px;">${esc(data.good_sub || "100% Safe!")}</div>
          </div>
        </div>
      </div>`;
  }

  /* ---- BANK UPI 4: 3-SHIELD VISUAL SAFETY PIPELINE ---- */
  function renderBankSafetyShield(data, p) {
    const shields = Array.isArray(data.shields) && data.shields.length ? data.shields : [
      { ico: "🛡️", t: "1. Fraud Score (< 100ms)", s: "Stops geo-jump & stolen phones" },
      { ico: "🔑", t: "2. Idempotency Key", s: "Prevents double debit on retries" },
      { ico: "⚖️", t: "3. T+0 Ledger Recon Gate", s: "Matches every CBS vs UPI rupee" },
    ];
    const step = Math.min(shields.length, Math.floor(p * (shields.length + 1) * 0.999));
    return `
      <div style="width:920px;display:flex;flex-direction:column;gap:18px;align-items:stretch;">
        <div class="clay-card clay-white" style="padding:18px 26px;text-align:center;font-size:26px;font-weight:900;color:#0F172A;">
          ${esc(data.start_label || "📱 User UPI Payment Starts")}
        </div>
        ${shields.map((sh, i) => {
          const active = i === step;
          const done = i < step;
          return `
            <div style="text-align:center;font-size:22px;font-weight:900;color:${done || active ? "#5CE6BC" : "#64748B"};line-height:0.6;">↓</div>
            <div class="clay-card ${active ? "clay-gold" : (done ? "clay-mint" : "clay-white")}" style="padding:22px 28px;display:flex;align-items:center;justify-content:space-between;${active ? "transform:scale(1.03);box-shadow:0 0 38px rgba(255,216,77,0.45);" : ""}">
              <div style="display:flex;align-items:center;gap:18px;">
                <span style="font-size:38px;">${esc(sh.ico || "🛡️")}</span>
                <div>
                  <div style="font-size:27px;font-weight:900;">${esc(sh.t || sh.title || "")}</div>
                  <div style="font-size:20px;font-weight:700;opacity:0.86;margin-top:3px;">${esc(sh.s || sh.sub || "")}</div>
                </div>
              </div>
              <span style="font-size:18px;font-weight:900;background:rgba(0,0,0,0.16);padding:7px 14px;border-radius:999px;white-space:nowrap;">${done ? "PASS ✓" : (active ? "CHECK…" : "GUARD")}</span>
            </div>`;
        }).join("")}
        <div style="text-align:center;font-size:22px;font-weight:900;color:#5CE6BC;line-height:0.6;">↓</div>
        <div class="clay-card clay-mint" style="padding:22px 28px;text-align:center;font-size:28px;font-weight:900;box-shadow:0 0 42px rgba(92,230,188,0.45);">
          ${esc(data.end_label || "🏦 Safe & Accurate UPI Settlement ✓")}
        </div>
      </div>`;
  }

  /* ---- PHASE 2: SPARK BROADCAST JOIN vs SORT MERGE JOIN ---- */
  function renderSparkJoinSim(data, p) {
    const showBroadcast = p >= 0.42;
    const pulse = (0.65 + 0.35 * Math.sin(p * Math.PI * 6)).toFixed(2);
    const workers = Array.isArray(data.workers) && data.workers.length ? data.workers : ["Worker 1", "Worker 2", "Worker 3"];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:24px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid ${showBroadcast ? "rgba(255,107,87,0.38)" : "#FF6B57"};padding:22px 26px;color:#fff;opacity:${showBroadcast ? "0.62" : "1"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:27px;font-weight:900;white-space:nowrap;">${esc(data.smj_title || "🔀 Sort Merge Join (Default)")}</span>
            <span style="font-size:17px;font-weight:900;background:#FF6B57;color:#fff;padding:5px 14px;border-radius:999px;white-space:nowrap;">${esc(data.smj_badge || "50 GB SHUFFLE ✕")}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(${workers.length},1fr);gap:18px;text-align:center;">
            ${workers.map(w => `
              <div style="background:rgba(255,107,87,0.16);border:2px solid rgba(255,107,87,0.45);border-radius:16px;padding:12px 10px;font-size:20px;font-weight:900;">${esc(w)}<br/><span style="font-size:15px;color:#FF9E8A;">${esc(data.smj_sub || "50GB + 8MB")}</span></div>`).join("")}
          </div>
          <svg width="880" height="72" viewBox="0 0 880 72" style="display:block;margin:4px auto;opacity:${pulse};">
            <path d="M 140 6 L 440 66 M 140 6 L 740 66 M 440 6 L 140 66 M 440 6 L 740 66 M 740 6 L 140 66 M 740 6 L 440 66" fill="none" stroke="#FF6B57" stroke-width="4" stroke-dasharray="10 8" stroke-linecap="round"/>
          </svg>
          <div style="text-align:center;font-size:20px;font-weight:800;color:#FF9E8A;">${esc(data.smj_note || "Both tables cross the network → Slow (18 min)")}</div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid ${showBroadcast ? "#5CE6BC" : "rgba(92,230,188,0.35)"};padding:22px 26px;color:#fff;transform:scale(${showBroadcast ? "1.02" : "0.98"});box-shadow:${showBroadcast ? "0 0 46px rgba(92,230,188,0.35)" : "none"};">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:27px;font-weight:900;white-space:nowrap;">${esc(data.bc_title || "⚡ Broadcast Hash Join")}</span>
            <span style="font-size:17px;font-weight:900;background:#5CE6BC;color:#092B20;padding:5px 14px;border-radius:999px;white-space:nowrap;">${esc(data.bc_badge || "0 SHUFFLE ✓")}</span>
          </div>
          <div style="display:flex;justify-content:center;margin-bottom:8px;">
            <div style="background:linear-gradient(145deg,#FFE472,#F5B824);color:#231D08;padding:10px 24px;border-radius:999px;font-size:21px;font-weight:900;box-shadow:0 0 24px rgba(255,216,77,0.45);">
              ${esc(data.bc_pill || "📦 users_small (8 MB) copied once →")}
            </div>
          </div>
          <svg width="880" height="54" viewBox="0 0 880 54" style="display:block;margin:2px auto;">
            <path d="M 440 4 L 140 50 M 440 4 L 440 50 M 440 4 L 740 50" fill="none" stroke="#5CE6BC" stroke-width="5" stroke-linecap="round"/>
          </svg>
          <div style="display:grid;grid-template-columns:repeat(${workers.length},1fr);gap:18px;text-align:center;">
            ${workers.map(w => `
              <div style="background:rgba(92,230,188,0.16);border:2px solid #5CE6BC;border-radius:16px;padding:12px 10px;font-size:20px;font-weight:900;">${esc(w)}<br/><span style="font-size:15px;color:#7CF5D0;">${esc(data.bc_sub || "Local Join ✓")}</span></div>`).join("")}
          </div>
          <div style="text-align:center;font-size:20px;font-weight:900;color:#7CF5D0;margin-top:12px;">${esc(data.bc_note || "Big table stays in place → Blazing Fast (2 min)!")}</div>
        </div>
      </div>`;
  }

  /* ---- PHASE 2: SNOWFLAKE ZERO-COPY CLONE (COPY-ON-WRITE) ---- */
  function renderSnowflakeCloneSim(data, p) {
    const edited = p >= 0.50;
    const blocks = Array.isArray(data.blocks) && data.blocks.length ? data.blocks : [
      { name: "MP1", size: "(3.3 TB)" },
      { name: "MP2", size: "(3.3 TB)" },
      { name: "MP3", size: "(3.4 TB)" },
    ];
    const newBlockName = data.new_block_name || "MP3_dev";
    const newBlockSize = data.new_block_size || "4 MB NEW";
    const statusText = edited
      ? (data.edit_note || "✏️ DEV EDITED 1 ROW → Only 1 New Micro-Partition (4 MB)!")
      : (data.clone_note || "❄️ ZERO-COPY CLONE → Both Tables Share Same Blocks (0 GB Extra!)");
    const statusBg = edited
      ? "linear-gradient(145deg,#FFE472,#F5B824);color:#231D08;"
      : "linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;";
    const bNames = blocks.map(b => b.name).join(" • ");
    const devNames = [...blocks.slice(0, -1).map(b => b.name), edited ? newBlockName : blocks[blocks.length - 1].name].join(" • ");
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:24px;">
        <div class="clay-card" style="padding:16px 26px;border-radius:999px;text-align:center;font-size:22px;font-weight:900;background:${statusBg}">
          ${esc(statusText)}
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:28px;">
          <div class="clay-card clay-white" style="padding:20px 24px;text-align:center;">
            <div style="font-size:26px;font-weight:900;color:#0F172A;">${esc(data.prod_name || "🏢 prod.orders")}</div>
            <div style="font-size:19px;font-weight:700;color:#475569;margin-top:4px;">Pointers: ${esc(bNames)}</div>
            <div style="margin-top:10px;display:inline-block;background:#E0F2FE;color:#0369A1;padding:6px 16px;border-radius:999px;font-size:18px;font-weight:900;">${esc(data.prod_badge || "10 TB • Live Prod 🔒")}</div>
          </div>
          <div class="clay-card ${edited ? "clay-gold" : "clay-mint"}" style="padding:20px 24px;text-align:center;box-shadow:0 0 38px rgba(92,230,188,0.4);">
            <div style="font-size:26px;font-weight:900;">${esc(data.dev_name || "🧪 dev.orders_clone")}</div>
            <div style="font-size:19px;font-weight:800;opacity:0.86;margin-top:4px;">Pointers: ${esc(devNames)}</div>
            <div style="margin-top:10px;display:inline-block;background:rgba(0,0,0,0.18);padding:6px 16px;border-radius:999px;font-size:18px;font-weight:900;">Extra Storage: ${edited ? esc(data.new_storage || "4 MB (CoW)") : "0 GB ✓"}</div>
          </div>
        </div>
        <svg width="900" height="84" viewBox="0 0 900 84" style="display:block;margin:-8px auto;">
          <path d="M 225 4 L 115 80" fill="none" stroke="#38BDF8" stroke-width="5" stroke-linecap="round"/>
          <path d="M 225 4 L 340 80" fill="none" stroke="#38BDF8" stroke-width="5" stroke-linecap="round"/>
          <path d="M 225 4 L 565 80" fill="none" stroke="#38BDF8" stroke-width="5" stroke-linecap="round"/>
          <path d="M 675 4 L 115 80" fill="none" stroke="#5CE6BC" stroke-width="4" stroke-dasharray="10 6" stroke-linecap="round"/>
          <path d="M 675 4 L 340 80" fill="none" stroke="#5CE6BC" stroke-width="4" stroke-dasharray="10 6" stroke-linecap="round"/>
          ${edited
            ? `<path d="M 675 4 L 785 80" fill="none" stroke="#FFD84D" stroke-width="7" stroke-linecap="round"/>`
            : `<path d="M 675 4 L 565 80" fill="none" stroke="#5CE6BC" stroke-width="4" stroke-dasharray="10 6" stroke-linecap="round"/>`}
        </svg>
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:14px;">
          ${blocks.map(b => `
            <div class="clay-card" style="background:linear-gradient(145deg,#1E293B,#0F172A);border:3px solid #38BDF8;padding:22px 12px;text-align:center;color:#fff;">
              <div style="font-size:22px;font-weight:900;color:#7CF5D0;">${esc(b.name)}</div>
              <div style="font-size:17px;color:#94A3B8;margin-top:4px;">${esc(b.size || "")}</div>
              <div style="font-size:15px;font-weight:900;color:#38BDF8;margin-top:8px;">SHARED 🔒</div>
            </div>`).join("")}
          <div class="clay-card" style="background:${edited ? "linear-gradient(145deg,#FFE472,#F5B824)" : "rgba(30,41,59,0.45)"};border:3px ${edited ? "solid #FFD84D" : "dashed rgba(148,163,184,0.35)"};padding:22px 12px;text-align:center;color:${edited ? "#231D08" : "#64748B"};${edited ? "transform:scale(1.05);" : ""}">
            <div style="font-size:22px;font-weight:900;">${esc(newBlockName)}</div>
            <div style="font-size:17px;font-weight:700;margin-top:4px;">${edited ? esc(newBlockSize) : "Not Needed"}</div>
            <div style="font-size:15px;font-weight:900;margin-top:8px;">${edited ? "COPY-ON-WRITE ✏️" : "0 GB"}</div>
          </div>
        </div>
        <div class="code-card" style="width:100%;padding:18px 24px;">
          <div class="code-line active" style="font-size:24px;">${esc(data.sql || "CREATE TABLE dev.orders_clone CLONE prod.orders;")}</div>
        </div>
      </div>`;
  }

  /* ---- PHASE 2: INDEX RACE (FULL SCAN vs B-TREE vs GIN) ---- */
  function renderIndexRace(data, p) {
    const seqPct = Math.round(Math.min(100, 12 + p * 88));
    const btreePct = Math.round(Math.min(100, easeOutCubic(Math.min(1, p / 0.35)) * 100));
    const ginPct = Math.round(Math.min(100, easeOutCubic(Math.min(1, p / 0.45)) * 100));
    const blocks = Number(data.blocks) || 10;
    const scanned = Math.min(blocks, Math.max(1, Math.ceil((seqPct / 100) * blocks)));
    const btSteps = Array.isArray(data.bt_steps) && data.bt_steps.length === 3 ? data.bt_steps : ["Root [100|500]", "Branch [350]", "Leaf id=342 ✓"];
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:24px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#2A1418,#1B0D10);border:3px solid #FF6B57;padding:22px 26px;color:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.seq_title || "🐢 Full Table Scan (No Index)")}</span>
            <span style="font-size:19px;font-weight:900;color:#FF9E8A;">${esc(data.seq_time || "120 ms • Reads ALL")}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(${blocks},1fr);gap:8px;">
            ${Array.from({ length: blocks }, (_, i) => `
              <div style="height:44px;border-radius:10px;background:${i < scanned ? "#FF6B57" : "rgba(255,255,255,0.1)"};display:flex;align-items:center;justify-content:center;font-size:14px;font-weight:900;color:#fff;">
                ${i + 1}
              </div>`).join("")}
          </div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:22px 26px;color:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.bt_title || "🌳 B-Tree Index (Range / =)")}</span>
            <span style="font-size:19px;font-weight:900;color:#7CF5D0;">${btreePct >= 100 ? esc(data.bt_time || "0.2 ms ✓") : "Hopping…"}</span>
          </div>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;">
            ${btSteps.map((lbl, i) => {
              const on = btreePct >= (i + 1) * 32;
              return `<div style="flex:1;padding:16px 10px;border-radius:14px;text-align:center;font-size:19px;font-weight:900;background:${on ? "linear-gradient(145deg,#5CE6BC,#24A982)" : "rgba(255,255,255,0.1)"};color:${on ? "#092B20" : "#CBD5E1"};">${esc(lbl)}</div>${i < 2 ? `<span style="font-size:24px;color:#7CF5D0;">→</span>` : ""}`;
            }).join("")}
          </div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#1A1638,#120F29);border:3px solid #A494FF;padding:22px 26px;color:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:26px;font-weight:900;">${esc(data.gin_title || "🔎 GIN Index (JSONB / Arrays)")}</span>
            <span style="font-size:19px;font-weight:900;color:#C4B5FD;">${ginPct >= 100 ? esc(data.gin_time || "0.4 ms ✓") : "Lookup…"}</span>
          </div>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:14px;">
            <div style="flex:1;padding:16px;border-radius:14px;text-align:center;font-family:Consolas,monospace;font-size:20px;font-weight:900;background:${ginPct > 25 ? "#FFD84D" : "rgba(255,255,255,0.1)"};color:${ginPct > 25 ? "#231D08" : "#CBD5E1"};">${esc(data.gin_key || 'key: "Pune"')}</div>
            <span style="font-size:26px;color:#A494FF;">→</span>
            <div style="flex:1.4;padding:16px;border-radius:14px;text-align:center;font-family:Consolas,monospace;font-size:20px;font-weight:900;background:${ginPct >= 95 ? "#A494FF" : "rgba(255,255,255,0.1)"};color:${ginPct >= 95 ? "#140B2D" : "#CBD5E1"};">${esc(data.gin_rows || "rows: [12, 87, 342] ✓")}</div>
          </div>
        </div>
      </div>`;
  }

  /* ---- PHASE 2: CACHE-ASIDE vs WRITE-THROUGH PACKET FLOW ---- */
  function renderCachePatternSim(data, p) {
    const topSteps = Array.isArray(data.top_steps) && data.top_steps.length ? data.top_steps : [
      { label: "📱 App", sub: "", bg: "#FFD84D" },
      { label: "⚡ Redis", sub: "MISS", bg: "#FF9E8A" },
      { label: "🗄 DB", sub: "READ", bg: "#7CF5D0" },
      { label: "⚡ Redis", sub: "SET TTL", bg: "#5CE6BC" },
    ];
    const botTargets = Array.isArray(data.bot_targets) && data.bot_targets.length ? data.bot_targets : ["⚡ Redis Updated ✓", "🗄 DB Updated ✓"];
    const s = Math.min(topSteps.length - 1, Math.floor(p * topSteps.length * 0.999));
    const nodeStyle = (active, bg) => `flex:1;padding:16px 8px;border-radius:16px;text-align:center;font-size:19px;font-weight:900;background:${active ? bg : "rgba(255,255,255,0.1)"};color:${active ? "#0F172A" : "#E2E8F0"};transform:scale(${active ? "1.06" : "1"});`;
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:26px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#122238,#0B1626);border:3px solid #38BDF8;padding:24px 26px;color:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;">
            <span style="font-size:27px;font-weight:900;">${esc(data.top_title || "1. Cache-Aside (Lazy Read)")}</span>
            <span style="font-size:17px;font-weight:900;background:#38BDF8;color:#062033;padding:5px 14px;border-radius:999px;">${esc(data.top_badge || "READ-HEAVY ✓")}</span>
          </div>
          <div style="display:flex;align-items:center;gap:10px;">
            ${topSteps.map((st, i) => `
              <div style="${nodeStyle(s === i, st.bg || "#FFD84D")}">${esc(st.label)}${st.sub ? `<br/><small style="font-size:13px;">${esc(st.sub)}</small>` : ""}</div>
              ${i < topSteps.length - 1 ? `<span style="font-size:22px;color:#38BDF8;">→</span>` : ""}`).join("")}
          </div>
          <div style="margin-top:16px;font-size:19px;font-weight:800;color:#BAE6FD;text-align:center;">${esc(data.top_note || "Fast writes • Next read hits Redis in 4ms!")}</div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#0F3D35);border:3px solid #5CE6BC;padding:24px 26px;color:#fff;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;">
            <span style="font-size:27px;font-weight:900;">${esc(data.bot_title || "2. Write-Through (Sync Write)")}</span>
            <span style="font-size:17px;font-weight:900;background:#5CE6BC;color:#092B20;padding:5px 14px;border-radius:999px;">${esc(data.bot_badge || "FRESH DATA ✓")}</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 70px 1fr;align-items:center;gap:10px;">
            <div style="background:#FFD84D;color:#231D08;border-radius:18px;padding:24px 14px;text-align:center;font-size:22px;font-weight:900;">${esc(data.bot_write || "📱 App Write")}<br/><span style="font-size:15px;">${esc(data.bot_write_sub || "update record")}</span></div>
            <div style="text-align:center;font-size:30px;font-weight:900;color:#7CF5D0;">⇒</div>
            <div style="display:flex;flex-direction:column;gap:12px;">
              ${botTargets.map((t, i) => `
                <div style="background:${s >= i + 1 ? "#5CE6BC" : "rgba(255,255,255,0.12)"};color:${s >= i + 1 ? "#092B20" : "#fff"};border-radius:14px;padding:14px;text-align:center;font-size:20px;font-weight:900;">${esc(t)}</div>`).join("")}
            </div>
          </div>
          <div style="margin-top:16px;font-size:19px;font-weight:800;color:#B9F4E5;text-align:center;">${esc(data.bot_note || "Zero stale reads • Slightly slower write latency")}</div>
        </div>
      </div>`;
  }

  /* ---- PHASE 2: MODERN ELT PIPELINE SIM (AIRFLOW + DBT + SNOWFLAKE) ---- */
  function renderEltPipelineSim(data, p) {
    const stages = Array.isArray(data.stages) && data.stages.length ? data.stages : [
      { brand: "airflow", title: "1. Airflow DAG", sub: "Schedule • Retry • Alert", badge: "ORCHESTRATE" },
      { brand: "postgresql", title: "2. Raw Load (EL)", sub: "Extract & Land Raw Tables", badge: "INGEST" },
      { brand: "python", title: "3. dbt Core Models", sub: "ref() SQL • unique & not_null ✓", badge: "TRANSFORM" },
      { brand: "snowflake", title: "4. Snowflake Gold", sub: "BI-Ready Revenue Marts", badge: "SERVE" },
    ];
    const step = Math.min(stages.length - 1, Math.floor(p * stages.length * 0.999));
    return `
      <div style="width:920px;display:flex;flex-direction:column;gap:14px;">
        ${stages.map((st, i) => {
          const active = i === step;
          const done = i < step;
          const cls = active ? "clay-gold" : (done ? "clay-mint" : "clay-white");
          return `
            <div class="clay-card ${cls}" style="padding:20px 26px;display:flex;align-items:center;justify-content:space-between;gap:18px;${active ? "transform:scale(1.03);box-shadow:0 0 40px rgba(255,216,77,0.48);" : ""}">
              <div style="display:flex;align-items:center;gap:20px;">
                ${logoTile(st.brand || "python", 68)}
                <div>
                  <div style="font-size:28px;font-weight:900;">${esc(st.title || "")}</div>
                  <div style="font-size:20px;font-weight:700;opacity:0.86;margin-top:4px;">${esc(st.sub || "")}</div>
                </div>
              </div>
              <span style="font-size:16px;font-weight:900;background:rgba(0,0,0,0.16);padding:7px 14px;border-radius:999px;white-space:nowrap;">${done ? "DONE ✓" : (active ? "RUNNING…" : esc(st.badge || "WAIT"))}</span>
            </div>
            ${i < stages.length - 1 ? `<div style="text-align:center;font-size:24px;font-weight:900;color:${done ? "#5CE6BC" : "#FFD84D"};line-height:0.9;">↓</div>` : ""}`;
        }).join("")}
      </div>`;
  }

  /* ---- ENGINE: LAKEHOUSE 3-LAYER ARCHITECTURE INTRO ---- */
  function renderLakehouseIntro(data, p) {
    const l3 = easeOutCubic(Math.min(1, p / 0.28));
    const l2 = easeOutCubic(Math.min(1, Math.max(0, (p - 0.22) / 0.28)));
    const l1 = easeOutCubic(Math.min(1, Math.max(0, (p - 0.48) / 0.28)));
    const engines = Array.isArray(data.engines) && data.engines.length ? data.engines : [
      { brand: "spark", name: "Spark" },
      { brand: "snowflake", name: "Snowflake" },
      { brand: "trino", name: "Trino" },
    ];
    const formats = Array.isArray(data.formats) && data.formats.length ? data.formats : [
      { ico: "🧊", name: "Apache Iceberg", sub: "Manifest Tree • Snapshots", bg: "linear-gradient(145deg,#0EA5E9,#0369A1)" },
      { ico: "🔺", name: "Delta Lake", sub: "_delta_log • JSON Commits", bg: "linear-gradient(145deg,#10B981,#047857)" },
    ];
    const files = Array.isArray(data.files) && data.files.length ? data.files : ["part_01.parquet", "part_02.parquet", "part_03.parquet"];
    const arrowUp = (show) => `
      <div style="display:flex;justify-content:center;gap:180px;height:44px;align-items:center;opacity:${show.toFixed(2)};transform:translateY(${Math.round((1 - show) * 10)}px);">
        <div style="width:6px;height:38px;border-radius:999px;background:linear-gradient(180deg,#7CF5D0,#FFD84D);box-shadow:0 0 18px rgba(124,245,208,0.6);"></div>
        <div style="width:6px;height:38px;border-radius:999px;background:linear-gradient(180deg,#7CF5D0,#FFD84D);box-shadow:0 0 18px rgba(124,245,208,0.6);"></div>
      </div>`;
    return `
      <div style="width:920px;display:flex;flex-direction:column;gap:8px;align-items:stretch;">
        <div class="clay-card clay-white" style="padding:22px 30px;opacity:${l1.toFixed(2)};transform:translateY(${Math.round((1 - l1) * 28)}px);">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
            <span style="font-size:21px;font-weight:900;color:#475569;letter-spacing:1.2px;">${esc(data.layer1_title || "LAYER 1 • COMPUTE / QUERY ENGINES")}</span>
            <span style="font-size:19px;font-weight:900;background:#E0F2FE;color:#0369A1;padding:6px 14px;border-radius:999px;">${esc(data.layer1_badge || "SQL & Python")}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(${engines.length},1fr);gap:18px;">
            ${engines.map(e => `
              <div style="background:#F1F5F9;border-radius:20px;padding:16px;display:flex;flex-direction:column;align-items:center;gap:8px;">
                ${logoTile(e.brand || "spark", 64)}
                <span style="font-size:23px;font-weight:900;color:#0F172A;">${esc(e.name || "")}</span>
              </div>`).join("")}
          </div>
        </div>
        ${arrowUp(l1)}
        <div class="clay-card clay-gold" style="padding:26px 30px;opacity:${l2.toFixed(2)};transform:scale(${(0.92 + 0.08 * l2).toFixed(3)});box-shadow:0 0 60px rgba(255,216,77,0.45),0 24px 48px rgba(0,0,0,0.45);">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;">
            <span style="font-size:22px;font-weight:900;color:#231D08;letter-spacing:1.2px;">${esc(data.layer2_title || "★ LAYER 2 • OPEN TABLE FORMAT")}</span>
            <span style="font-size:19px;font-weight:900;background:#231D08;color:#FFD84D;padding:6px 16px;border-radius:999px;">${esc(data.layer2_badge || "ACID + Snapshots")}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(${formats.length},1fr);gap:22px;">
            ${formats.map(f => `
              <div style="background:${f.bg || "linear-gradient(145deg,#0EA5E9,#0369A1)"};color:#fff;border-radius:24px;padding:24px 20px;text-align:center;box-shadow:inset 2px 2px 6px rgba(255,255,255,0.28),0 10px 20px rgba(0,0,0,0.25);">
                <div style="font-size:42px;line-height:1;">${esc(f.ico || "🧊")}</div>
                <div style="font-size:30px;font-weight:900;margin-top:8px;">${esc(f.name || "")}</div>
                <div style="font-size:19px;font-weight:700;opacity:0.9;margin-top:4px;">${esc(f.sub || "")}</div>
              </div>`).join("")}
          </div>
        </div>
        ${arrowUp(l2)}
        <div class="clay-card" style="background:linear-gradient(145deg,#1E293B,#0F172A);border:2px solid rgba(148,163,184,0.35);color:#fff;padding:22px 30px;opacity:${l3.toFixed(2)};transform:translateY(${Math.round((1 - l3) * 28)}px);">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
            <span style="font-size:21px;font-weight:900;color:#94A3B8;letter-spacing:1.2px;">${esc(data.layer3_title || "LAYER 3 • CLOUD STORAGE (S3 / ADLS)")}</span>
            <span style="font-size:19px;font-weight:900;color:#7CF5D0;">${esc(data.layer3_badge || "Immutable Files")}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(${files.length},1fr);gap:14px;">
            ${files.map(f => `
              <div style="background:rgba(124,245,208,0.12);border:2px dashed rgba(124,245,208,0.45);border-radius:16px;padding:14px 10px;text-align:center;font-family:Consolas,monospace;font-size:20px;font-weight:800;color:#B9F4E5;">
                📄 ${esc(f)}
              </div>`).join("")}
          </div>
        </div>
        <div class="clay-card clay-mint" style="margin-top:16px;padding:16px 28px;border-radius:999px;text-align:center;font-size:26px;font-weight:900;opacity:${l1.toFixed(2)};">
          ${esc(data.footer || "Dono layer 2 mein baithkar Parquet files manage karte hain!")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: ICEBERG / DELTA TIME TRAVEL POINTER ROLLBACK ---- */
  function renderIcebergSnapshot(data, p) {
    const rolledBack = p >= 0.42;
    const ptrT = easeOutCubic(Math.min(1, Math.max(0, (p - 0.35) / 0.25)));
    const yV1 = 78, yV2 = 236, yV3 = 394;
    const ptrY = Math.round(yV3 + (yV2 - yV3) * ptrT);
    const activeColor = rolledBack ? "#5CE6BC" : "#FF6B57";
    const snaps = Array.isArray(data.snaps) && data.snaps.length === 3 ? data.snaps : [
      { title: "🧊 Snapshot v1", sub: "10:00 AM • 1.0M rows" },
      { title: "🧊 Snapshot v2", sub: "12:00 PM • 1.2M rows" },
      { title: "🧊 Snapshot v3", sub: "02:00 PM • 0 rows (DROP!)" },
    ];
    const files = Array.isArray(data.files) && data.files.length === 3 ? data.files : [
      { name: "📄 f1.parquet", sub: "600K rows • 🔒 UNTOUCHED" },
      { name: "📄 f2.parquet", sub: "600K rows • 🔒 UNTOUCHED" },
      { name: "📄 f3_bad.parquet", sub: "0 rows" },
    ];
    const statusText = rolledBack
      ? (data.good_status || "⏪ POINTER ROLLED BACK: v3 → v2 (0 Files Rewritten!)")
      : (data.bad_status || "⚠️ BAD LOAD! v3 Points to Corrupt Data (0 rows)");
    const statusBg = rolledBack
      ? "linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;"
      : "linear-gradient(145deg,#FF7E66,#D63826);color:#fff;";
    return `
      <div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="padding:16px 28px;border-radius:999px;text-align:center;font-size:24px;font-weight:900;background:${statusBg}">
          ${esc(statusText)}
        </div>
        <div style="display:grid;grid-template-columns:390px 120px 390px;align-items:center;justify-content:center;gap:0;position:relative;height:472px;">
          <div style="display:flex;flex-direction:column;gap:22px;height:100%;justify-content:space-between;">
            <div class="clay-card clay-white" style="height:136px;padding:20px 22px;display:flex;flex-direction:column;justify-content:center;opacity:0.78;">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;">
                <span style="font-size:25px;font-weight:900;color:#0F172A;white-space:nowrap;">${esc(snaps[0].title)}</span>
                <span style="font-size:15px;font-weight:900;background:#E2E8F0;color:#334155;padding:5px 11px;border-radius:999px;white-space:nowrap;">OLD</span>
              </div>
              <div style="font-size:20px;font-weight:700;color:#475569;margin-top:8px;">${esc(snaps[0].sub)}</div>
            </div>
            <div class="clay-card ${rolledBack ? "clay-mint" : "clay-white"}" style="height:136px;padding:20px 22px;display:flex;flex-direction:column;justify-content:center;${rolledBack ? "transform:scale(1.03);box-shadow:0 0 42px rgba(92,230,188,0.65);" : ""}">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;">
                <span style="font-size:25px;font-weight:900;white-space:nowrap;">${esc(snaps[1].title)}</span>
                <span style="font-size:15px;font-weight:900;background:${rolledBack ? "#092B20" : "#DCFCE7"};color:${rolledBack ? "#7CF5D0" : "#166534"};padding:5px 11px;border-radius:999px;white-space:nowrap;">${rolledBack ? "CURRENT ✓" : "GOOD"}</span>
              </div>
              <div style="font-size:20px;font-weight:700;opacity:0.86;margin-top:8px;">${esc(snaps[1].sub)}</div>
            </div>
            <div class="clay-card" style="height:136px;padding:20px 22px;display:flex;flex-direction:column;justify-content:center;background:linear-gradient(145deg,#FF7E66,#C93524);color:#fff;opacity:${rolledBack ? "0.42" : "1"};${!rolledBack ? "transform:scale(1.03);box-shadow:0 0 42px rgba(255,107,87,0.65);" : ""}">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;">
                <span style="font-size:25px;font-weight:900;white-space:nowrap;">${esc(snaps[2].title)}</span>
                <span style="font-size:15px;font-weight:900;background:rgba(0,0,0,0.28);padding:5px 11px;border-radius:999px;white-space:nowrap;">${rolledBack ? "BYPASSED" : "CURRENT ✕"}</span>
              </div>
              <div style="font-size:20px;font-weight:700;opacity:0.92;margin-top:8px;">${esc(snaps[2].sub)}</div>
            </div>
          </div>
          <svg width="120" height="472" viewBox="0 0 120 472" style="overflow:visible;">
            <path d="M 4 ${yV2} C 58 ${yV2}, 58 ${yV1}, 116 ${yV1}" fill="none" stroke="${rolledBack ? "#5CE6BC" : "rgba(148,163,184,0.35)"}" stroke-width="${rolledBack ? 7 : 3}" stroke-linecap="round"/>
            <path d="M 4 ${yV2} L 116 ${yV2}" fill="none" stroke="${rolledBack ? "#5CE6BC" : "rgba(148,163,184,0.35)"}" stroke-width="${rolledBack ? 7 : 3}" stroke-linecap="round"/>
            <path d="M 4 ${yV3} L 116 ${yV3}" fill="none" stroke="${rolledBack ? "rgba(255,126,102,0.32)" : "#FF6B57"}" stroke-width="${rolledBack ? 4 : 8}" stroke-dasharray="${rolledBack ? "10 10" : "none"}" stroke-linecap="round"/>
            <circle cx="10" cy="${ptrY}" r="13" fill="${activeColor}" stroke="#fff" stroke-width="4"/>
          </svg>
          <div style="display:flex;flex-direction:column;gap:22px;height:100%;justify-content:space-between;">
            <div class="clay-card" style="height:136px;padding:18px 22px;display:flex;flex-direction:column;justify-content:center;background:linear-gradient(145deg,#1E293B,#0F172A);border:3px solid ${rolledBack ? "#5CE6BC" : "rgba(148,163,184,0.35)"};color:#fff;">
              <div style="font-family:Consolas,monospace;font-size:25px;font-weight:900;color:#B9F4E5;">${esc(files[0].name)}</div>
              <div style="font-size:20px;font-weight:800;color:#7CF5D0;margin-top:8px;">${esc(files[0].sub)}</div>
            </div>
            <div class="clay-card" style="height:136px;padding:18px 22px;display:flex;flex-direction:column;justify-content:center;background:linear-gradient(145deg,#1E293B,#0F172A);border:3px solid ${rolledBack ? "#5CE6BC" : "rgba(148,163,184,0.35)"};color:#fff;">
              <div style="font-family:Consolas,monospace;font-size:25px;font-weight:900;color:#B9F4E5;">${esc(files[1].name)}</div>
              <div style="font-size:20px;font-weight:800;color:#7CF5D0;margin-top:8px;">${esc(files[1].sub)}</div>
            </div>
            <div class="clay-card" style="height:136px;padding:18px 22px;display:flex;flex-direction:column;justify-content:center;background:linear-gradient(145deg,#1E293B,#0F172A);border:3px dashed ${rolledBack ? "rgba(255,126,102,0.35)" : "#FF6B57"};color:#fff;opacity:${rolledBack ? "0.45" : "1"};">
              <div style="font-family:Consolas,monospace;font-size:25px;font-weight:900;color:#FF9E8A;">${esc(files[2].name)}</div>
              <div style="font-size:20px;font-weight:800;color:#FF9E8A;margin-top:8px;">${esc(files[2].sub)} • ${rolledBack ? "IGNORED" : "ACTIVE ✕"}</div>
            </div>
          </div>
        </div>
        <div class="code-card" style="width:100%;padding:20px 26px;">
          <div class="code-line active" style="font-size:25px;">${esc(data.sql || "SELECT * FROM orders VERSION AS OF 2;")}</div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: ANIMATED SCHEMA EVOLUTION (COLUMN IDs, NO REWRITE) ---- */
  function renderSchemaEvolution(data, p) {
    const renamed = p >= 0.30;
    const added = p >= 0.54;
    const c1 = data.id_col || "id";
    const oldCol = data.old_col || "user";
    const newCol = data.new_col || "customer";
    const addCol = data.added_col || "city";
    const col2Name = renamed ? newCol : oldCol;
    const colsGrid = added ? "0.7fr 1.2fr 1.1fr" : "0.8fr 1.4fr";
    const rows = Array.isArray(data.rows) && data.rows.length ? data.rows : [["101", "Amit"], ["102", "Neha"]];
    const newRow = Array.isArray(data.new_row) && data.new_row.length >= 3 ? data.new_row : ["103", "Raj", "Mumbai ✓"];
    return `
      <div style="width:920px;display:flex;flex-direction:column;gap:26px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#1E1B3A,#141226);border:2px solid rgba(164,148,255,0.45);padding:22px 26px;color:#fff;">
          <div style="font-size:19px;font-weight:900;color:#B8ACFF;letter-spacing:1.2px;margin-bottom:14px;">${esc(data.map_title || "METADATA COLUMN-ID MAP (SAFE!)")}</div>
          <div style="display:flex;gap:14px;flex-wrap:wrap;align-items:center;">
            <span style="background:rgba(255,255,255,0.12);padding:10px 18px;border-radius:14px;font-family:Consolas,monospace;font-size:23px;font-weight:900;">#1 → ${esc(c1)}</span>
            <span style="background:${renamed ? "linear-gradient(145deg,#FFE472,#F5B824)" : "rgba(255,255,255,0.12)"};color:${renamed ? "#231D08" : "#fff"};padding:10px 18px;border-radius:14px;font-family:Consolas,monospace;font-size:23px;font-weight:900;">#2 → ${esc(col2Name)}${renamed ? " (renamed!)" : ""}</span>
            ${added ? `<span style="background:linear-gradient(145deg,#5CE6BC,#24A982);color:#092B20;padding:10px 18px;border-radius:14px;font-family:Consolas,monospace;font-size:23px;font-weight:900;${popStyle(p, 0.54, 0.2)}">+ #3 → ${esc(addCol)}</span>` : ""}
          </div>
        </div>
        <div class="dtable" style="width:100%;">
          <div class="dtable-row" style="grid-template-columns:${colsGrid};background:rgba(255,255,255,0.16);font-size:26px;">
            <span style="color:#FFD84D;">${esc(c1)} (#1)</span>
            <span style="color:${renamed ? "#FFD84D" : "#FFFFFF"};">${esc(col2Name)} (#2)</span>
            ${added ? `<span style="color:#7CF5D0;${popStyle(p, 0.54, 0.2)}">${esc(addCol)} (#3) +</span>` : ""}
          </div>
          ${rows.map(r => `
            <div class="dtable-row" style="grid-template-columns:${colsGrid};font-size:26px;">
              <span>${esc(r[0])}</span>
              <span>${esc(r[1])}</span>
              ${added ? `<span style="color:#94A3B8;font-style:italic;">NULL <small style="font-size:16px;font-style:normal;">(old f1)</small></span>` : ""}
            </div>`).join("")}
          ${added ? `
          <div class="dtable-row" style="grid-template-columns:${colsGrid};font-size:26px;background:rgba(92,230,188,0.16);${popStyle(p, 0.62, 0.2)}">
            <span>${esc(newRow[0])}</span>
            <span>${esc(newRow[1])}</span>
            <span style="color:#7CF5D0;font-weight:900;">${esc(newRow[2])} <small style="font-size:16px;">(new f2)</small></span>
          </div>` : ""}
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
          <div class="clay-card clay-mint" style="padding:22px 24px;text-align:center;">
            <div style="font-family:Consolas,monospace;font-size:22px;font-weight:900;">📄 ${esc(data.old_file || "old_f1.parquet")}</div>
            <div style="font-size:24px;font-weight:900;margin-top:6px;">🔒 0 Bytes Rewritten!</div>
          </div>
          <div class="clay-card ${added ? "clay-gold" : "clay-white"}" style="padding:22px 24px;text-align:center;opacity:${added ? "1" : "0.55"};">
            <div style="font-family:Consolas,monospace;font-size:22px;font-weight:900;">📄 ${esc(data.new_file || "new_f2.parquet")}</div>
            <div style="font-size:24px;font-weight:900;margin-top:6px;">${added ? `✓ Writes ${esc(addCol)} (#3)` : "Waiting new writes"}</div>
          </div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: LAKEHOUSE MULTI-ENGINE ECOSYSTEM VERDICT ---- */
  function renderLakehouseEngines(data, p) {
    const a1 = easeOutCubic(Math.min(1, p / 0.35));
    const a2 = easeOutCubic(Math.min(1, Math.max(0, (p - 0.30) / 0.35)));
    const topTools = Array.isArray(data.top_tools) && data.top_tools.length ? data.top_tools : [
      { brand: "spark", label: "Spark" },
      { brand: "trino", label: "Trino" },
      { brand: "snowflake", label: "Snowflake" },
      { brand: "python", label: "PyIceberg" },
    ];
    const botTools = Array.isArray(data.bot_tools) && data.bot_tools.length ? data.bot_tools : [
      { brand: "databricks", label: "Databricks" },
      { brand: "spark", label: "Apache Spark" },
    ];
    return `
      <div style="width:920px;display:flex;flex-direction:column;gap:28px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2540,#0F3D5E);border:3px solid #38BDF8;padding:28px 30px;color:#fff;opacity:${a1.toFixed(2)};transform:translateY(${Math.round((1 - a1) * 24)}px);box-shadow:0 0 46px rgba(56,189,248,0.28);">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;">
            <span style="font-size:32px;font-weight:900;">${esc(data.top_title || "🧊 Apache Iceberg")}</span>
            <span style="font-size:20px;font-weight:900;background:#38BDF8;color:#062033;padding:7px 18px;border-radius:999px;">${esc(data.top_badge || "MULTI-ENGINE ✓")}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(${topTools.length},1fr);gap:14px;">
            ${topTools.map(t => `
              <div style="background:rgba(255,255,255,0.12);border:2px solid rgba(124,245,208,0.45);border-radius:20px;padding:16px 10px;display:flex;flex-direction:column;align-items:center;gap:8px;">
                ${logoTile(t.brand || "spark", 60)}
                <span style="font-size:21px;font-weight:900;">${esc(t.label || "")}</span>
              </div>`).join("")}
          </div>
          <div style="margin-top:18px;background:rgba(92,230,188,0.18);border-radius:14px;padding:12px 18px;text-align:center;font-size:23px;font-weight:900;color:#7CF5D0;">
            ${esc(data.top_note || "Pick when you want Multi-Cloud & No Vendor Lock-in ✓")}
          </div>
        </div>
        <div class="clay-card" style="background:linear-gradient(145deg,#0B2B26,#114B40);border:3px solid #5CE6BC;padding:28px 30px;color:#fff;opacity:${a2.toFixed(2)};transform:translateY(${Math.round((1 - a2) * 24)}px);box-shadow:0 0 46px rgba(92,230,188,0.25);">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;">
            <span style="font-size:32px;font-weight:900;">${esc(data.bot_title || "🔺 Delta Lake")}</span>
            <span style="font-size:20px;font-weight:900;background:#FFD84D;color:#231D08;padding:7px 18px;border-radius:999px;">${esc(data.bot_badge || "SPARK-FIRST")}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(${botTools.length},1fr);gap:22px;">
            ${botTools.map(t => `
              <div style="background:rgba(255,255,255,0.12);border:2px solid rgba(255,216,77,0.55);border-radius:20px;padding:18px;display:flex;flex-direction:column;align-items:center;gap:8px;">
                ${logoTile(t.brand || "spark", 72)}
                <span style="font-size:24px;font-weight:900;">${esc(t.label || "")}</span>
              </div>`).join("")}
          </div>
          <div style="margin-top:18px;background:rgba(255,216,77,0.18);border-radius:14px;padding:12px 18px;text-align:center;font-size:23px;font-weight:900;color:#FFE066;">
            ${esc(data.bot_note || "Pick when your team runs on Databricks & Spark ✓")}
          </div>
        </div>
      </div>`;
  }

  /* ---- ENGINE: ZERO-DOWNTIME CANARY / BLUE-GREEN DEPLOY ---- */
  function renderZeroDowntimeDeploy(data, p) {
    const greenPct = Math.round(10 + easeOutCubic(p) * 90);
    const bluePct = 100 - greenPct;
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:30px;">
        <div class="clay-card clay-sky" style="padding:32px 36px;display:flex;flex-direction:column;gap:16px;">
          <div style="display:flex;justify-content:space-between;font-size:32px;font-weight:900;">
            <span>${esc(data.old_label || "🔵 Blue (v1.0 Old)")}</span><span>${bluePct}%</span>
          </div>
          <div style="height:40px;border-radius:999px;background:rgba(0,0,0,0.16);overflow:hidden;">
            <div style="width:${bluePct}%;height:100%;border-radius:999px;background:#FFFFFF;"></div>
          </div>
        </div>
        <div class="clay-card clay-mint" style="padding:32px 36px;display:flex;flex-direction:column;gap:16px;">
          <div style="display:flex;justify-content:space-between;font-size:32px;font-weight:900;">
            <span>${esc(data.new_label || "🟢 Green (v2.0 New)")}</span><span>${greenPct}%</span>
          </div>
          <div style="height:40px;border-radius:999px;background:rgba(0,0,0,0.16);overflow:hidden;">
            <div style="width:${greenPct}%;height:100%;border-radius:999px;background:#FFD84D;"></div>
          </div>
        </div>
        <div style="text-align:center;font-size:34px;font-weight:900;color:#FFD84D;">
          ${esc(data.footer || "✓ 0 Seconds Downtime • Instant Rollback Ready!")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: MCP ARCHITECTURE (MODEL CONTEXT PROTOCOL) ---- */
  function renderMcpArchitecture(data, p) {
    const tools = Array.isArray(data.tools) && data.tools.length ? data.tools : [
      { b: "postgresql", t: "SQL Server", s: "query_db()" },
      { b: "github", t: "GitHub MCP", s: "open_pr()" },
      { b: "snowflake", t: "Warehouse", s: "get_kpi()" },
    ];
    return `
      <div style="width:920px;display:flex;flex-direction:column;align-items:center;gap:24px;">
        <div class="clay-card clay-gold" style="width:740px;padding:30px 38px;display:flex;align-items:center;gap:24px;${popStyle(p, 0, 0.25)}">
          ${logoTile(data.host_brand || "gemini", 86)}
          <div>
            <div style="font-size:34px;font-weight:900;">${esc(data.host_title || "AI Host + MCP Client")}</div>
            <div style="font-size:22px;font-weight:700;opacity:0.78;">${esc(data.host_sub || "Standardized JSON-RPC Protocol")}</div>
          </div>
        </div>
        <div style="font-size:34px;font-weight:900;color:#7CF5D0;">${esc(data.mid_label || "↙   MCP Tools   ↘")}</div>
        <div style="display:grid;grid-template-columns:repeat(${tools.length},1fr);gap:20px;width:100%;">
          ${tools.map((m, i) => `
            <div class="clay-card clay-white" style="padding:26px 16px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:12px;${popStyle(p, 0.12 + i * 0.08, 0.25)}">
              ${logoTile(m.b || m.brand || "python", 72)}
              <div style="font-size:25px;font-weight:900;">${esc(m.t || m.title || "")}</div>
              <div style="font-family:Consolas,monospace;font-size:19px;font-weight:800;color:#5B47C7;">${esc(m.s || m.sub || "")}</div>
            </div>`).join("")}
        </div>
        <div class="clay-card clay-mint" style="padding:20px 38px;font-size:27px;font-weight:900;${popStyle(p, 0.36, 0.25)}">
          ${esc(data.footer || "1 Protocol • Plug Any Tool Instantly! ⚡")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: VECTOR SEARCH / EMBEDDING SPACE ---- */
  function renderVectorSearch(data, p) {
    const dots = [
      { x: 48, y: 46, label: "QUERY", col: "#FFD84D", hit: true, big: true },
      { x: 63, y: 31, label: "Doc #1 (0.94)", col: "#5CE6BC", hit: true },
      { x: 31, y: 58, label: "Doc #2 (0.91)", col: "#5CE6BC", hit: true },
      { x: 62, y: 63, label: "Doc #3 (0.87)", col: "#5CE6BC", hit: true },
      { x: 16, y: 18, label: "off-topic", col: "rgba(255,255,255,0.3)", hit: false },
      { x: 83, y: 82, label: "noise", col: "rgba(255,255,255,0.3)", hit: false },
    ];
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:26px;">
        <div style="position:relative;width:100%;height:660px;border-radius:38px;background:rgba(16,14,30,0.78);border:2px solid rgba(124,245,208,0.45);box-shadow:0 24px 48px rgba(0,0,0,0.42);">
          <div style="position:absolute;left:48%;top:48%;width:410px;height:410px;border-radius:50%;transform:translate(-50%,-50%);border:4px dashed #FFD84D;background:rgba(255,216,77,0.08);"></div>
          ${dots.map((d, i) => `
            <div style="position:absolute;left:${d.x}%;top:${d.y}%;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;gap:8px;${popStyle(p, i * 0.04, 0.2)}">
              <div style="width:${d.big ? 48 : 32}px;height:${d.big ? 48 : 32}px;border-radius:50%;background:${d.col};box-shadow:${d.hit ? `0 0 26px ${d.col}` : "none"};"></div>
              <span style="font-family:Consolas,monospace;font-size:${d.big ? 26 : 23}px;font-weight:900;color:${d.hit ? "#FFFFFF" : "rgba(255,255,255,0.55)"};white-space:nowrap;text-shadow:0 3px 8px rgba(0,0,0,0.7);">${d.label}</span>
            </div>`).join("")}
        </div>
        <div class="clay-card clay-mint" style="padding:22px 36px;text-align:center;font-size:29px;font-weight:900;">
          Cosine Similarity • Nearest Top-3 Matches ✓
        </div>
      </div>`;
  }

  /* ---- ENGINE: SAGA PATTERN (DISTRIBUTED ROLLBACK) ---- */
  function renderSagaPattern(data, p) {
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:24px;">
        <div class="clay-card clay-mint" style="padding:28px 36px;display:flex;justify-content:space-between;align-items:center;${popStyle(p, 0, 0.25)}">
          <span style="font-size:33px;font-weight:900;">${esc(data.step1 || "1. Reserve Inventory")}</span>
          <span style="font-size:23px;font-weight:900;padding:8px 20px;border-radius:999px;background:rgba(0,0,0,0.14);">${esc(data.badge1 || "✓ OK")}</span>
        </div>
        <div style="text-align:center;font-size:34px;font-weight:900;color:#FF8E72;">↓</div>
        <div class="clay-card" style="padding:28px 36px;background:linear-gradient(145deg,#FF7E66,#D63826);color:#fff;display:flex;justify-content:space-between;align-items:center;${popStyle(p, 0.14, 0.25)}">
          <span style="font-size:33px;font-weight:900;">${esc(data.step2 || "2. Charge Payment")}</span>
          <span style="font-size:23px;font-weight:900;padding:8px 20px;border-radius:999px;background:rgba(0,0,0,0.2);">${esc(data.badge2 || "✕ FAILED")}</span>
        </div>
        <div style="text-align:center;font-size:32px;font-weight:900;color:#FFD84D;">${esc(data.rollback_label || "↺ Compensating Transaction")}</div>
        <div class="clay-card clay-gold" style="padding:30px 36px;display:flex;justify-content:space-between;align-items:center;${popStyle(p, 0.28, 0.25)}">
          <span style="font-size:33px;font-weight:900;">${esc(data.step3 || "3. Release Inventory")}</span>
          <span style="font-size:23px;font-weight:900;padding:8px 20px;border-radius:999px;background:rgba(0,0,0,0.14);">${esc(data.badge3 || "↩ UNDONE")}</span>
        </div>
      </div>`;
  }

  /* ---- ENGINE: MULTI-AGENT CREW ORCHESTRATION ---- */
  function renderMultiAgentCrew(data, p) {
    const crew = Array.isArray(data.crew) && data.crew.length ? data.crew : [
      { ico: "🔍", role: "Researcher", task: "Reads docs" },
      { ico: "💻", role: "Coder", task: "Writes SQL/Py" },
      { ico: "🧪", role: "Reviewer", task: "Verifies output" },
    ];
    const active = Math.min(crew.length - 1, Math.floor(p * crew.length * 0.999));
    return `
      <div style="width:920px;display:flex;flex-direction:column;align-items:center;gap:28px;">
        <div class="clay-card clay-gold" style="width:660px;padding:28px 36px;text-align:center;font-size:35px;font-weight:900;${popStyle(p, 0, 0.16)}">
          ${esc(data.manager || "🧠 Manager Agent (Planner)")}
        </div>
        <div style="font-size:34px;font-weight:900;color:#7CF5D0;">${esc(data.mid_label || "↙   Parallel Crew   ↘")}</div>
        <div style="display:grid;grid-template-columns:repeat(${crew.length},1fr);gap:20px;width:100%;">
          ${crew.map((c, i) => `
            <div class="clay-card ${i === active ? "clay-gold" : "clay-white"}" style="padding:30px 16px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:12px;${popStyle(p, 0.05 + i * 0.05, 0.18)}${i === active ? "transform:scale(1.06);" : ""}">
              <div style="font-size:50px;">${esc(c.ico || "🤖")}</div>
              <div style="font-size:27px;font-weight:900;">${esc(c.role || "")}</div>
              <div style="font-size:20px;font-weight:700;opacity:0.78;">${esc(c.task || "")}</div>
            </div>`).join("")}
        </div>
        <div class="clay-card clay-mint" style="width:680px;padding:24px 36px;text-align:center;font-size:31px;font-weight:900;${popStyle(p, 0.22, 0.18)}">
          ${esc(data.footer || "✓ Merged & Verified Final Answer!")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: VIRAL HOOK (SCROLL-STOPPER INTRO: VS SHOWDOWN / SHOCK) ---- */
  function renderViralHook(data, p) {
    const slam = easeOutCubic(p / 0.25);
    const leftB = data.left_brand;
    const rightB = data.right_brand;
    if (leftB && rightB) {
      const lx = Math.round((1 - slam) * -260);
      const rx = Math.round((1 - slam) * 260);
      return `
        <div style="width:920px;display:flex;flex-direction:column;align-items:center;gap:42px;text-align:center;">
          <div class="clay-card" style="background:linear-gradient(145deg,#FF7E66,#F24822);color:#fff;padding:16px 38px;border-radius:999px;font-size:28px;font-weight:900;letter-spacing:1.2px;${popStyle(p, 0, 0.2)}">
            ${esc(data.kicker || "🔥 WHO WINS?")}
          </div>
          <div style="display:flex;align-items:center;justify-content:center;gap:36px;width:100%;">
            <div class="clay-card clay-white" style="width:310px;padding:38px 20px;display:flex;flex-direction:column;align-items:center;gap:18px;transform:translateX(${lx}px) scale(${(0.85 + 0.15 * slam).toFixed(3)});">
              ${logoTile(leftB, 118)}
              <div style="font-size:32px;font-weight:900;color:#1D2436;">${esc(data.left_label || leftB.toUpperCase())}</div>
            </div>
            <div class="clay-card clay-gold" style="width:120px;height:120px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:44px;font-weight:900;flex-shrink:0;box-shadow:0 0 54px rgba(255,216,77,0.8);">
              VS
            </div>
            <div class="clay-card clay-white" style="width:310px;padding:38px 20px;display:flex;flex-direction:column;align-items:center;gap:18px;transform:translateX(${rx}px) scale(${(0.85 + 0.15 * slam).toFixed(3)});">
              ${logoTile(rightB, 118)}
              <div style="font-size:32px;font-weight:900;color:#1D2436;">${esc(data.right_label || rightB.toUpperCase())}</div>
            </div>
          </div>
          <div style="font-size:56px;font-weight:900;line-height:1.18;text-shadow:0 10px 24px rgba(0,0,0,0.45);${popStyle(p, 0.14, 0.22)}">
            ${esc(data.headline || "Stop Guessing. Know the Difference!")}
          </div>
        </div>`;
    }
    const heroScale = (0.76 + 0.24 * slam + Math.sin(p * Math.PI * 5) * 0.025).toFixed(3);
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:38px;text-align:center;">
        <div class="clay-card" style="background:linear-gradient(145deg,#FF7E66,#E63E28);color:#fff;padding:16px 40px;border-radius:999px;font-size:30px;font-weight:900;letter-spacing:1.2px;${popStyle(p, 0, 0.18)}">
          ${esc(data.kicker || "⚠️ 90% DEs MISS THIS!")}
        </div>
        <div class="clay-card clay-gold" style="padding:54px 66px;border-radius:52px;font-size:94px;font-weight:900;line-height:1.05;transform:scale(${heroScale});box-shadow:0 0 70px rgba(255,216,77,0.6),0 28px 54px rgba(0,0,0,0.45);">
          ${esc(data.hero || "STOP! 🚨")}
        </div>
        <div style="font-size:50px;font-weight:900;line-height:1.25;text-shadow:0 10px 24px rgba(0,0,0,0.45);${popStyle(p, 0.14, 0.22)}">
          ${esc(data.headline || "1 mistake is costing you 10× speed & money!")}
        </div>
        <div class="clay-card clay-mint" style="padding:18px 42px;border-radius:999px;font-size:28px;font-weight:900;${popStyle(p, 0.24, 0.2)}">
          ${esc(data.cta || "Watch 20 sec → Fixed Forever ✓")}
        </div>
      </div>`;
  }

  /* ---- ENGINE: CTA OUTRO CARD (FOLLOW / SAVE / COMMENT — ZERO MISSING GLYPHS) ---- */
  function renderCtaOutro(data, p) {
    const head = data.headline || data.heading || "Save This Reel!";
    const sub = data.sub || data.subheading || "Daily Data Engineering, SQL & AI Reels";
    return `
      <div style="width:900px;display:flex;flex-direction:column;align-items:center;gap:34px;text-align:center;">
        <div class="clay-card clay-gold" style="padding:36px 56px;border-radius:46px;font-size:56px;font-weight:900;${popStyle(p, 0, 0.22)}">
          ${esc(head)}
        </div>
        <div class="clay-card clay-white" style="width:760px;padding:34px 40px;display:flex;flex-direction:column;align-items:center;gap:14px;${popStyle(p, 0.1, 0.22)}">
          <div style="font-size:44px;font-weight:900;color:#1D2436;">${esc(data.handle || "@MangeshDataAI")}</div>
          <div style="font-size:26px;font-weight:700;color:#5A6278;">${esc(sub)}</div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:20px;width:100%;">
          <div class="clay-card clay-mint" style="padding:26px 14px;font-size:28px;font-weight:900;${popStyle(p, 0.18, 0.2)}">♥ LIKE</div>
          <div class="clay-card clay-sky" style="padding:26px 14px;font-size:28px;font-weight:900;${popStyle(p, 0.24, 0.2)}">★ SAVE</div>
          <div class="clay-card" style="padding:26px 14px;font-size:28px;font-weight:900;background:linear-gradient(145deg,#FF8E72,#F24822);color:#fff;${popStyle(p, 0.3, 0.2)}">+ FOLLOW</div>
        </div>
        <div class="clay-card" style="background:rgba(0,0,0,0.34);border:2px solid #FFD84D;padding:20px 38px;border-radius:999px;font-size:27px;font-weight:900;color:#FFD84D;${popStyle(p, 0.36, 0.2)}">
          ${esc(data.comment_cta || '>> Comment "CODE" for free repo link!')}
        </div>
      </div>`;
  }

  /* ---- CORE 53: RADIAL HUB (1 CENTER + 6 SATELLITES) ---- */
  function renderRadialHub(data, p) {
    const center = data.center || "CORE HUB";
    const sats = (data.satellites || ["Auth", "Cache", "Queue", "DB", "Logs", "AI"]).slice(0, 6);
    const coords = [
      [50, 12], [84, 31], [84, 69],
      [50, 88], [16, 69], [16, 31],
    ];
    return `
      <div style="position:relative;width:900px;height:760px;">
        <svg viewBox="0 0 900 760" style="position:absolute;inset:0;width:900px;height:760px;">
          ${coords.map(([x, y]) => `<line x1="450" y1="380" x2="${x * 9}" y2="${y * 7.6}" stroke="rgba(255,216,77,0.5)" stroke-width="6" stroke-dasharray="14 10"/>`).join("")}
        </svg>
        <div class="clay-card clay-gold" style="position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:260px;height:260px;border-radius:50%;display:flex;align-items:center;justify-content:center;text-align:center;font-size:32px;font-weight:900;box-shadow:0 0 60px rgba(255,216,77,0.65);">
          ${esc(center)}
        </div>
        ${sats.map((s, i) => `
          <div class="clay-card ${i % 2 === 0 ? "clay-white" : "clay-mint"}" style="position:absolute;left:${coords[i][0]}%;top:${coords[i][1]}%;transform:translate(-50%,-50%);padding:20px 32px;border-radius:999px;font-size:26px;font-weight:900;white-space:nowrap;${popStyle(p, i * 0.05, 0.2)}">
            ${esc(s)}
          </div>`).join("")}
      </div>`;
  }

  /* ---- CORE 54: COMPARISON MATRIX ---- */
  function renderComparisonMatrix(data, p) {
    const cols = data.cols || ["Feature", "Tool A", "Tool B"];
    const rows = data.rows || [
      ["Throughput", "1M/s ✓", "50K/s"],
      ["Replay Log", "Yes ✓", "No ✕"],
      ["Latency", "5ms", "1ms ✓"],
      ["Setup", "Hard", "Easy ✓"],
    ];
    return `
      <div class="dtable" style="width:920px;">
        <div class="dtable-row" style="grid-template-columns:1.3fr 1fr 1fr;background:rgba(255,255,255,0.16);color:#FFD84D;font-size:28px;">
          ${cols.map(c => `<span>${esc(c)}</span>`).join("")}
        </div>
        ${rows.map((r, i) => `
          <div class="dtable-row" style="grid-template-columns:1.3fr 1fr 1fr;font-size:27px;${popStyle(p, i * 0.06, 0.2)}">
            <span style="color:#CFD8FF;">${esc(r[0])}</span>
            <span style="color:${String(r[1]).includes("✓") ? "#7CF5D0" : (String(r[1]).includes("✕") ? "#FF9E8A" : "#fff")};font-weight:900;">${esc(r[1])}</span>
            <span style="color:${String(r[2]).includes("✓") ? "#7CF5D0" : (String(r[2]).includes("✕") ? "#FF9E8A" : "#F0F4FF")};font-weight:900;">${esc(r[2])}</span>
          </div>`).join("")}
      </div>`;
  }

  /* ---- CORE 55: FUNNEL CHART ---- */
  function renderFunnelChart(data, p) {
    const stages = data.stages || [
      { label: "Raw Events", val: "10M", w: 98, bg: "linear-gradient(145deg,#87C5FF,#4A94EE)", fg: "#0B2542" },
      { label: "Valid Schema", val: "6.4M", w: 80, bg: "linear-gradient(145deg,#A494FF,#7662EC)", fg: "#fff" },
      { label: "Deduplicated", val: "4.1M", w: 64, bg: "linear-gradient(145deg,#FFE472,#F5B824)", fg: "#241D06" },
      { label: "Gold Mart", val: "1.2M ✓", w: 48, bg: "linear-gradient(145deg,#5CE6BC,#24A982)", fg: "#092B20" },
    ];
    return `
      <div style="width:920px;display:flex;flex-direction:column;align-items:center;gap:22px;">
        ${stages.map((s, i) => `
          <div class="clay-card" style="width:${s.w}%;padding:32px 34px;background:${s.bg};color:${s.fg};display:flex;justify-content:space-between;align-items:center;${popStyle(p, i * 0.08, 0.22)}">
            <span style="font-size:31px;font-weight:900;">${esc(s.label)}</span>
            <span style="font-family:Consolas,monospace;font-size:30px;font-weight:900;">${esc(s.val)}</span>
          </div>`).join("")}
      </div>`;
  }

  /* ---- CORE 56: PYRAMID TIER ---- */
  function renderPyramidTier(data, p) {
    const tiers = data.tiers || [
      { label: "E2E Tests (10%)", w: 42, bg: "linear-gradient(145deg,#FF8E72,#E04836)", fg: "#fff" },
      { label: "Integration (20%)", w: 60, bg: "linear-gradient(145deg,#FFE472,#F5B824)", fg: "#241D06" },
      { label: "Contract (20%)", w: 78, bg: "linear-gradient(145deg,#87C5FF,#4A94EE)", fg: "#0B2542" },
      { label: "Unit Tests (50%)", w: 96, bg: "linear-gradient(145deg,#5CE6BC,#24A982)", fg: "#092B20" },
    ];
    return `
      <div style="width:920px;display:flex;flex-direction:column;align-items:center;gap:22px;">
        ${tiers.map((t, i) => `
          <div class="clay-card" style="width:${t.w}%;padding:32px 24px;text-align:center;background:${t.bg};color:${t.fg};font-size:31px;font-weight:900;${popStyle(p, (3 - i) * 0.07, 0.22)}">
            ${esc(t.label)}
          </div>`).join("")}
      </div>`;
  }

  /* ---- CORE 57: KANBAN BOARD ---- */
  function renderKanbanBoard(data, p) {
    const cols = data.columns || [
      { title: "QUEUED", items: ["Ingest", "Validate"], bg: "rgba(255,255,255,0.16)" },
      { title: "RUNNING", items: ["Spark Job"], bg: "rgba(255,216,77,0.28)" },
      { title: "DONE ✓", items: ["Bronze", "Silver"], bg: "rgba(92,230,188,0.28)" },
    ];
    return `
      <div style="width:930px;display:grid;grid-template-columns:repeat(3,1fr);gap:20px;">
        ${cols.map((c, i) => `
          <div style="background:${c.bg};border-radius:30px;padding:24px 18px;display:flex;flex-direction:column;gap:18px;border:2px solid rgba(255,255,255,0.18);${popStyle(p, i * 0.08, 0.22)}">
            <div style="text-align:center;font-size:24px;font-weight:900;color:#FFD84D;">${esc(c.title)}</div>
            ${c.items.map(it => `<div class="clay-card clay-white" style="padding:26px 14px;text-align:center;font-size:26px;font-weight:900;color:#1D2436;">${esc(it)}</div>`).join("")}
          </div>`).join("")}
      </div>`;
  }

  /* ---- CORE 58: KPI QUAD DASHBOARD ---- */
  function renderKpiQuad(data, p) {
    const kpis = data.kpis || [
      { label: "QPS", val: "120K", sub: "+42% ↑", cls: "clay-gold" },
      { label: "P99 LATENCY", val: "18ms", sub: "-70% ↓", cls: "clay-mint" },
      { label: "UPTIME SLA", val: "99.99%", sub: "0 errors", cls: "clay-white" },
      { label: "COST / TB", val: "$1.20", sub: "saved 65%", cls: "clay-sky" },
    ];
    return `
      <div style="width:900px;display:grid;grid-template-columns:1fr 1fr;gap:28px;">
        ${kpis.map((k, i) => `
          <div class="clay-card ${k.cls}" style="padding:46px 32px;text-align:center;display:flex;flex-direction:column;gap:12px;${popStyle(p, i * 0.07, 0.2)}">
            <div style="font-size:22px;font-weight:900;opacity:0.72;">${esc(k.label)}</div>
            <div style="font-size:62px;font-weight:900;line-height:1;">${esc(k.val)}</div>
            <div style="font-size:24px;font-weight:800;opacity:0.84;">${esc(k.sub)}</div>
          </div>`).join("")}
      </div>`;
  }

  /* ---- CORE 59: VENN OVERLAP (CAP THEOREM / TRIAD) ---- */
  function renderVennOverlap(data, p) {
    const labels = data.labels || ["Consistency", "Availability", "Partition Tol."];
    return `
      <div style="position:relative;width:820px;height:700px;">
        <div style="position:absolute;left:50%;top:28%;transform:translate(-50%,-50%);width:360px;height:360px;border-radius:50%;background:rgba(255,216,77,0.42);border:5px solid #FFD84D;display:flex;align-items:flex-start;justify-content:center;padding-top:66px;font-size:30px;font-weight:900;${popStyle(p, 0, 0.2)}">${esc(labels[0])}</div>
        <div style="position:absolute;left:32%;top:62%;transform:translate(-50%,-50%);width:360px;height:360px;border-radius:50%;background:rgba(92,230,188,0.42);border:5px solid #5CE6BC;display:flex;align-items:flex-end;justify-content:center;padding-bottom:76px;font-size:28px;font-weight:900;${popStyle(p, 0.1, 0.2)}">${esc(labels[1])}</div>
        <div style="position:absolute;left:68%;top:62%;transform:translate(-50%,-50%);width:360px;height:360px;border-radius:50%;background:rgba(135,197,255,0.42);border:5px solid #87C5FF;display:flex;align-items:flex-end;justify-content:center;padding-bottom:76px;font-size:28px;font-weight:900;${popStyle(p, 0.2, 0.2)}">${esc(labels[2])}</div>
        <div class="clay-card clay-white" style="position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);padding:16px 26px;border-radius:999px;font-size:24px;font-weight:900;color:#1D2436;">${esc(data.center || "PICK 2!")}</div>
      </div>`;
  }

  /* ---- CORE 60: HEATMAP GRID ---- */
  function renderHeatmapGrid(data, p) {
    const vals = data.values || [20, 35, 78, 95, 40, 15, 62, 88, 52, 25, 30, 48, 92, 66, 18, 22, 55, 74, 41, 12];
    const colorOf = (v) => v > 80 ? "#E04836" : (v > 60 ? "#F5A623" : (v > 35 ? "#FFD84D" : "#24A982"));
    return `
      <div style="width:900px;background:rgba(18,16,32,0.78);border-radius:36px;padding:34px;border:2px solid rgba(255,255,255,0.16);display:flex;flex-direction:column;gap:24px;">
        <div style="display:flex;justify-content:space-between;font-size:28px;font-weight:900;color:#FFD84D;">
          <span>${esc(data.heading || "Latency / Skew Heatmap")}</span>
          <span>HOTSPOT 🔥</span>
        </div>
        <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:14px;">
          ${vals.map((v, i) => `
            <div class="clay-card" style="padding:32px 0;text-align:center;font-size:28px;font-weight:900;background:${colorOf(v)};color:${v > 35 && v <= 60 ? "#231D08" : "#fff"};border-radius:20px;${popStyle(p, i * 0.015, 0.2)}">
              ${v}%
            </div>`).join("")}
        </div>
      </div>`;
  }

  /* ---- CORE 61: HORIZONTAL STEPPER ---- */
  function renderStepStepper(data, p) {
    const steps = data.steps || ["Plan", "Build", "Test", "Ship"];
    const active = Math.min(steps.length - 1, Math.floor(p * steps.length * 0.999));
    return `
      <div style="width:920px;display:flex;flex-direction:column;gap:42px;">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:14px;">
          ${steps.map((s, i) => `
            <div class="clay-card ${i === active ? "clay-gold" : (i < active ? "clay-mint" : "clay-dim")}" style="flex:1;padding:28px 10px;text-align:center;border-radius:28px;font-size:28px;font-weight:900;${i === active ? "transform:scale(1.08);" : ""}">
              ${i < active ? "✓" : i + 1}. ${esc(s)}
            </div>`).join("")}
        </div>
        <div class="clay-card clay-white" style="padding:46px 40px;text-align:center;color:#1D2436;">
          <div style="font-size:24px;font-weight:900;color:#5B47C7;">ACTIVE STAGE 0${active + 1}</div>
          <div style="font-size:48px;font-weight:900;margin-top:12px;">${esc(steps[active])}</div>
          <div style="font-size:26px;font-weight:600;color:#525970;margin-top:10px;">${esc(data.note || "Automated progressive workflow!")}</div>
        </div>
      </div>`;
  }

  /* ---- CORE 62: MYTH vs REALITY ---- */
  function renderQuoteMyth(data, p) {
    return `
      <div style="width:900px;display:flex;flex-direction:column;gap:34px;">
        <div class="clay-card" style="background:linear-gradient(145deg,#FF7E66,#C93828);color:#fff;padding:42px 44px;${popStyle(p, 0, 0.22)}">
          <div style="font-size:24px;font-weight:900;opacity:0.88;">❌ MYTH</div>
          <div style="font-size:38px;font-weight:900;margin-top:10px;line-height:1.28;">${esc(data.myth || "NoSQL is always faster than SQL.")}</div>
        </div>
        <div class="clay-card clay-mint" style="padding:42px 44px;${popStyle(p, 0.16, 0.22)}">
          <div style="font-size:24px;font-weight:900;opacity:0.82;">✅ REALITY</div>
          <div style="font-size:38px;font-weight:900;margin-top:10px;line-height:1.28;">${esc(data.reality || "Indexed SQL crushes joins & analytics!")}</div>
        </div>
      </div>`;
  }

  const presets = Object.assign({}, window.__PRESETS_200__ || {}, window.__DOMAIN_PRESETS_200__ || {}, window.__CATEGORY_PACKS_1400__ || {}, window.__CLAY_TOPOLOGIES_500__ || {});

  const CORE_PRIORITY_ENGINES = new Set([
    "lakehouse_intro", "iceberg_snapshot", "schema_evolution", "lakehouse_engines",
    "spark_join_sim", "snowflake_clone_sim", "index_race", "cache_pattern_sim", "elt_pipeline_sim",
    "upi_geo_fraud_sim", "ledger_match_sim", "idempotency_sim", "bank_safety_shield",
    "rank_podium_sim", "group_vs_window_sim",
    "sql_join_anim", "pii_masking_lens_sim", "privatelink_vs_nat_sim", "warehouse_autoscale_sim", "xcom_vs_s3_sim",
    "data_skew_salting_sim", "memory_vs_lazy_sim", "batch_vs_stream_sim", "scd_history_timeline_sim",
    "cohort_retention_sim", "ab_test_split_sim", "double_entry_ledger_sim", "serverless_event_sim", "async_vs_sync_sim",
    "cte_vs_subquery_sim", "star_vs_snowflake_sim", "tls_handshake_sim", "snowpipe_ingest_sim",
    "sharding_vs_replication_sim", "oauth_jwt_flow_sim", "python_gil_vs_mp_sim", "airflow_sensor_vs_defer_sim", "sql_normalization_sim", "rate_limit_bucket_sim",
    "partition_vs_cluster_sim", "cap_theorem_sim", "python_generator_vs_list_sim", "zero_trust_mesh_sim", "airflow_dynamic_mapping_sim", "live_packet_pipeline_sim",
    "clay_orbit_mesh", "clay_diamond_split", "clay_star_spoke", "clay_tree_hierarchy", "clay_ring_token",
    "clay_mesh_matrix", "clay_diagonal_stair", "clay_hourglass_funnel", "clay_bridge_tunnel", "clay_cascade_waves",
  ]);

  function renderBeat(beat, idx, p) {
    window.__CUR_BEAT__ = beat;
    window.__CUR_BEAT_IDX__ = idx;
    const preset = CORE_PRIORITY_ENGINES.has(beat.engine) ? null : presets[beat.engine];
    const effectiveEngine = preset ? preset.base : beat.engine;
    const d = { ...(preset?.data || {}), ...(beat.data || {}) };
    document.getElementById("topTag").textContent = `● ${(d.tag || preset?.tag || beat.engine || "REEL").toUpperCase().replace(/_/g, " ")}`;
    const topStepEl = document.getElementById("topStep");
    if (topStepEl) topStepEl.textContent = `STEP ${idx + 1} / ${beats.length || 1}`;
    document.getElementById("headTitle").textContent = preset?.title || project.title || "ClayReel Studio";
    document.getElementById("headSub").textContent = preset?.sub || beat.label || project.subtitle || "";

    const canvas = document.getElementById("canvas");
    switch (effectiveEngine) {
      case "vertical_stack": canvas.innerHTML = renderVerticalStack(d, p); break;
      case "fork_join": canvas.innerHTML = renderForkJoin(d, p); break;
      case "s_curve": canvas.innerHTML = renderSCurve(d, p); break;
      case "sql_table_sim": canvas.innerHTML = renderSqlTableSim(d, p); break;
      case "data_table": canvas.innerHTML = renderDataTable(d, p); break;
      case "code_sql":
      case "code_python": canvas.innerHTML = renderCode(d, p, beat.engine); break;
      case "metric_duel": canvas.innerHTML = renderMetricDuel(d, p); break;
      case "portal_walkthrough": canvas.innerHTML = renderPortalWalkthrough(d, p); break;
      case "sequence": canvas.innerHTML = renderSequence(d, p); break;
      case "er_schema": canvas.innerHTML = renderErSchema(d, p); break;
      case "dag_graph": canvas.innerHTML = renderDagGraph(d, p); break;
      case "state_machine": canvas.innerHTML = renderStateMachine(d, p); break;
      case "query_plan": canvas.innerHTML = renderQueryPlan(d, p); break;
      case "cluster_shards": canvas.innerHTML = renderClusterShards(d, p); break;
      case "medallion_stack": canvas.innerHTML = renderMedallionStack(d, p); break;
      case "flowchart": canvas.innerHTML = renderFlowchart(d, p); break;
      case "git_flow": canvas.innerHTML = renderGitFlow(d, p); break;
      case "timeline_race": canvas.innerHTML = renderTimelineRace(d, p); break;
      case "load_balancer": canvas.innerHTML = renderLoadBalancer(d, p); break;
      case "fan_out": canvas.innerHTML = renderFanOut(d, p); break;
      case "swimlane": canvas.innerHTML = renderSwimlane(d, p); break;
      case "horizontal_pan": canvas.innerHTML = renderHorizontalPan(d, p); break;
      case "json_tree": canvas.innerHTML = renderJsonTree(d, p); break;
      case "terminal_error": canvas.innerHTML = renderTerminalError(d, p); break;
      case "diff_compare": canvas.innerHTML = renderDiffCompare(d, p); break;
      case "rate_limiter": canvas.innerHTML = renderRateLimiter(d, p); break;
      case "cdc_log": canvas.innerHTML = renderCdcLog(d, p); break;
      case "checklist_rules": canvas.innerHTML = renderChecklistRules(d, p); break;
      case "recon_gate": canvas.innerHTML = renderReconGate(d, p); break;
      case "lineage_map": canvas.innerHTML = renderLineageMap(d, p); break;
      case "vpc_network": canvas.innerHTML = renderVpcNetwork(d, p); break;
      case "agent_loop": canvas.innerHTML = renderAgentLoop(d, p); break;
      case "cache_miss": canvas.innerHTML = renderCacheMiss(d, p); break;
      case "kafka_partitions": canvas.innerHTML = renderKafkaPartitions(d, p); break;
      case "scd_type2": canvas.innerHTML = renderScdType2(d, p); break;
      case "window_func": canvas.innerHTML = renderWindowFunc(d, p); break;
      case "btree_index": canvas.innerHTML = renderBtreeIndex(d, p); break;
      case "dns_lookup": canvas.innerHTML = renderDnsLookup(d, p); break;
      case "rag_pipeline": canvas.innerHTML = renderRagPipeline(d, p); break;
      case "cqrs_pattern": canvas.innerHTML = renderCqrsPattern(d, p); break;
      case "circuit_breaker": canvas.innerHTML = renderCircuitBreaker(d, p); break;
      case "consistent_hashing": canvas.innerHTML = renderConsistentHashing(d, p); break;
      case "bloom_filter": canvas.innerHTML = renderBloomFilter(d, p); break;
      case "iceberg_snapshot": canvas.innerHTML = renderIcebergSnapshot(d, p); break;
      case "lakehouse_intro": canvas.innerHTML = renderLakehouseIntro(d, p); break;
      case "schema_evolution": canvas.innerHTML = renderSchemaEvolution(d, p); break;
      case "lakehouse_engines": canvas.innerHTML = renderLakehouseEngines(d, p); break;
      case "spark_join_sim": canvas.innerHTML = renderSparkJoinSim(d, p); break;
      case "snowflake_clone_sim": canvas.innerHTML = renderSnowflakeCloneSim(d, p); break;
      case "index_race": canvas.innerHTML = renderIndexRace(d, p); break;
      case "cache_pattern_sim": canvas.innerHTML = renderCachePatternSim(d, p); break;
      case "elt_pipeline_sim": canvas.innerHTML = renderEltPipelineSim(d, p); break;
      case "upi_geo_fraud_sim": canvas.innerHTML = renderUpiGeoFraudSim(d, p); break;
      case "ledger_match_sim": canvas.innerHTML = renderLedgerMatchSim(d, p); break;
      case "idempotency_sim": canvas.innerHTML = renderIdempotencySim(d, p); break;
      case "bank_safety_shield": canvas.innerHTML = renderBankSafetyShield(d, p); break;
      case "rank_podium_sim": canvas.innerHTML = renderRankPodiumSim(d, p); break;
      case "group_vs_window_sim": canvas.innerHTML = renderGroupVsWindowSim(d, p); break;
      case "self_join_matrix_sim": canvas.innerHTML = renderSelfJoinMatrixSim(d, p); break;
      case "fixture_schedule_sim": canvas.innerHTML = renderFixtureScheduleSim(d, p); break;
      case "sql_formula_step_sim": canvas.innerHTML = renderSqlFormulaStepSim(d, p); break;
      case "mental_model_flow_sim": canvas.innerHTML = renderMentalModelFlowSim(d, p); break;
      case "sql_execution_order_sim": canvas.innerHTML = renderSqlExecutionOrderSim(d, p); break;
      case "code_builder_walkthrough_sim": canvas.innerHTML = renderCodeBuilderWalkthroughSim(d, p); break;
      case "arrow_pipeline_trace_sim": canvas.innerHTML = renderArrowPipelineTraceSim(d, p); break;
      case "tips_traps_cards_sim": canvas.innerHTML = renderTipsTrapsCardsSim(d, p); break;
      case "analogy_metaphor_sim": canvas.innerHTML = renderAnalogyMetaphorSim(d, p); break;
      case "story_comic_3panel_sim": canvas.innerHTML = renderStoryComic3PanelSim(d, p); break;
      case "memory_box_sim": canvas.innerHTML = renderMemoryBoxSim(d, p); break;
      case "traffic_funnel_filter_sim": canvas.innerHTML = renderTrafficFunnelFilterSim(d, p); break;
      case "balance_seesaw_sim": canvas.innerHTML = renderBalanceSeesawSim(d, p); break;
      case "snapshot_time_strip_sim": canvas.innerHTML = renderSnapshotTimeStripSim(d, p); break;
      case "infinite_canvas_zoom_sim": canvas.innerHTML = renderInfiniteCanvasZoomSim(d, p); break;
      case "kinetic_cut_hook_sim": canvas.innerHTML = renderKineticCutHookSim(d, p); break;
      case "whiteboard_sketch_sim": canvas.innerHTML = renderWhiteboardSketchSim(d, p); break;
      case "split_race_sim": canvas.innerHTML = renderSplitRaceSim(d, p); break;
      case "toy_clay_diorama_sim": canvas.innerHTML = renderToyClayDioramaSim(d, p); break;
      case "sql_join_anim": canvas.innerHTML = renderSqlJoinAnim(d, p); break;
      case "pii_masking_lens_sim": canvas.innerHTML = renderPiiMaskingLensSim(d, p); break;
      case "privatelink_vs_nat_sim": canvas.innerHTML = renderPrivatelinkVsNatSim(d, p); break;
      case "warehouse_autoscale_sim": canvas.innerHTML = renderWarehouseAutoscaleSim(d, p); break;
      case "xcom_vs_s3_sim": canvas.innerHTML = renderXcomVsS3Sim(d, p); break;
      case "data_skew_salting_sim": canvas.innerHTML = renderDataSkewSaltingSim(d, p); break;
      case "memory_vs_lazy_sim": canvas.innerHTML = renderMemoryVsLazySim(d, p); break;
      case "batch_vs_stream_sim": canvas.innerHTML = renderBatchVsStreamSim(d, p); break;
      case "scd_history_timeline_sim": canvas.innerHTML = renderScdHistoryTimelineSim(d, p); break;
      case "cohort_retention_sim": canvas.innerHTML = renderCohortRetentionSim(d, p); break;
      case "ab_test_split_sim": canvas.innerHTML = renderAbTestSplitSim(d, p); break;
      case "double_entry_ledger_sim": canvas.innerHTML = renderDoubleEntryLedgerSim(d, p); break;
      case "serverless_event_sim": canvas.innerHTML = renderServerlessEventSim(d, p); break;
      case "async_vs_sync_sim": canvas.innerHTML = renderAsyncVsSyncSim(d, p); break;
      case "cte_vs_subquery_sim": canvas.innerHTML = renderCteVsSubquerySim(d, p); break;
      case "star_vs_snowflake_sim": canvas.innerHTML = renderStarVsSnowflakeSim(d, p); break;
      case "tls_handshake_sim": canvas.innerHTML = renderTlsHandshakeSim(d, p); break;
      case "snowpipe_ingest_sim": canvas.innerHTML = renderSnowpipeIngestSim(d, p); break;
      case "sharding_vs_replication_sim": canvas.innerHTML = renderShardingVsReplicationSim(d, p); break;
      case "oauth_jwt_flow_sim": canvas.innerHTML = renderOauthJwtFlowSim(d, p); break;
      case "python_gil_vs_mp_sim": canvas.innerHTML = renderPythonGilVsMpSim(d, p); break;
      case "airflow_sensor_vs_defer_sim": canvas.innerHTML = renderAirflowSensorVsDeferSim(d, p); break;
      case "sql_normalization_sim": canvas.innerHTML = renderSqlNormalizationSim(d, p); break;
      case "rate_limit_bucket_sim": canvas.innerHTML = renderRateLimitBucketSim(d, p); break;
      case "partition_vs_cluster_sim": canvas.innerHTML = renderPartitionVsClusterSim(d, p); break;
      case "cap_theorem_sim": canvas.innerHTML = renderCapTheoremSim(d, p); break;
      case "python_generator_vs_list_sim": canvas.innerHTML = renderPythonGeneratorVsListSim(d, p); break;
      case "zero_trust_mesh_sim": canvas.innerHTML = renderZeroTrustMeshSim(d, p); break;
      case "airflow_dynamic_mapping_sim": canvas.innerHTML = renderAirflowDynamicMappingSim(d, p); break;
      case "live_packet_pipeline_sim": canvas.innerHTML = renderLivePacketPipelineSim(d, p); break;
      case "clay_orbit_mesh": canvas.innerHTML = renderClayOrbitMesh(d, p); break;
      case "clay_diamond_split": canvas.innerHTML = renderClayDiamondSplit(d, p); break;
      case "clay_star_spoke": canvas.innerHTML = renderClayStarSpoke(d, p); break;
      case "clay_tree_hierarchy": canvas.innerHTML = renderClayTreeHierarchy(d, p); break;
      case "clay_ring_token": canvas.innerHTML = renderClayRingToken(d, p); break;
      case "clay_mesh_matrix": canvas.innerHTML = renderClayMeshMatrix(d, p); break;
      case "clay_diagonal_stair": canvas.innerHTML = renderClayDiagonalStair(d, p); break;
      case "clay_hourglass_funnel": canvas.innerHTML = renderClayHourglassFunnel(d, p); break;
      case "clay_bridge_tunnel": canvas.innerHTML = renderClayBridgeTunnel(d, p); break;
      case "clay_cascade_waves": canvas.innerHTML = renderClayCascadeWaves(d, p); break;
      case "zero_downtime_deploy": canvas.innerHTML = renderZeroDowntimeDeploy(d, p); break;
      case "mcp_architecture": canvas.innerHTML = renderMcpArchitecture(d, p); break;
      case "vector_search": canvas.innerHTML = renderVectorSearch(d, p); break;
      case "saga_pattern": canvas.innerHTML = renderSagaPattern(d, p); break;
      case "multi_agent_crew": canvas.innerHTML = renderMultiAgentCrew(d, p); break;
      case "viral_hook": canvas.innerHTML = renderViralHook(d, p); break;
      case "cta_outro": canvas.innerHTML = renderCtaOutro(d, p); break;
      case "radial_hub": canvas.innerHTML = renderRadialHub(d, p); break;
      case "comparison_matrix": canvas.innerHTML = renderComparisonMatrix(d, p); break;
      case "funnel_chart": canvas.innerHTML = renderFunnelChart(d, p); break;
      case "pyramid_tier": canvas.innerHTML = renderPyramidTier(d, p); break;
      case "kanban_board": canvas.innerHTML = renderKanbanBoard(d, p); break;
      case "kpi_quad": canvas.innerHTML = renderKpiQuad(d, p); break;
      case "venn_overlap": canvas.innerHTML = renderVennOverlap(d, p); break;
      case "heatmap_grid": canvas.innerHTML = renderHeatmapGrid(d, p); break;
      case "step_stepper": canvas.innerHTML = renderStepStepper(d, p); break;
      case "quote_myth": canvas.innerHTML = renderQuoteMyth(d, p); break;
      default:
        if (window.__PIPELINE_AI_PACK_12__ && typeof window.__PIPELINE_AI_PACK_12__[effectiveEngine] === "function") {
          canvas.innerHTML = window.__PIPELINE_AI_PACK_12__[effectiveEngine](d, p, { esc, logoTile });
        } else if (window.__INTERVIEW_PACK_12__ && typeof window.__INTERVIEW_PACK_12__[effectiveEngine] === "function") {
          canvas.innerHTML = window.__INTERVIEW_PACK_12__[effectiveEngine](d, p, { esc, logoTile });
        } else if (window.__CLAY_CORE_184__ && typeof window.__CLAY_CORE_184__[effectiveEngine] === "function") {
          canvas.innerHTML = window.__CLAY_CORE_184__[effectiveEngine](d, p, { esc, logoTile });
        } else {
          canvas.innerHTML = renderVerticalStack(d, p);
        }
        break;
    }

    // Auto Packet Flow Rail overlay for 8+ core pipeline/networking engines
    const AUTO_PACKET_ENGINES = {
      elt_pipeline_sim: ["#38BDF8", "ELT"],
      snowpipe_ingest_sim: ["#38BDF8", "PIPE"],
      oauth_jwt_flow_sim: ["#A78BFA", "JWT"],
      tls_handshake_sim: ["#5CE6BC", "TLS"],
      privatelink_vs_nat_sim: ["#5CE6BC", "VPC"],
      batch_vs_stream_sim: ["#38BDF8", "STRM"],
      xcom_vs_s3_sim: ["#FBBF24", "S3"],
      airflow_dynamic_mapping_sim: ["#5CE6BC", "DAG"],
    };
    if (AUTO_PACKET_ENGINES[effectiveEngine]) {
      const [railColor, railLabel] = AUTO_PACKET_ENGINES[effectiveEngine];
      canvas.insertAdjacentHTML(
        "beforeend",
        `<div style="width:940px;margin-top:14px;padding:0 10px;">${flowPacketSVG(p, railColor, railLabel)}</div>`
      );
    }
  }

  window.seekToFrame = function (t) {
    const clamped = Math.max(0, Math.min(totalDur, Number(t) || 0));
    const pf = document.getElementById("progressFill");
    if (pf) {
      const pct = (clamped / totalDur) * 100;
      pf.style.width = pct.toFixed(2) + "%";
    }

    // Drift ambient bokeh orbs smoothly for subtle 5x cinema depth
    const oA = document.getElementById("orbA");
    const oB = document.getElementById("orbB");
    const oC = document.getElementById("orbC");
    if (oA) oA.style.transform = `translate(${Math.round(Math.sin(clamped * 0.5) * 36)}px, ${Math.round(Math.cos(clamped * 0.4) * 26)}px)`;
    if (oB) oB.style.transform = `translate(${Math.round(Math.cos(clamped * 0.45) * 40)}px, ${Math.round(Math.sin(clamped * 0.35) * 30)}px)`;
    if (oC) oC.style.transform = `translate(${Math.round(Math.sin(clamped * 0.6) * 28)}px, ${Math.round(Math.cos(clamped * 0.5) * 28)}px)`;

    const { beat, index, progress } = getBeatAt(clamped);
    // Global 3D Motion VFX layer (3-layer Z-parallax grid + scanner + mood glow)
    const vfx = ensureVfxLayer();
    const grid = document.getElementById("vfxGrid");
    const scan = document.getElementById("vfxScanner");
    const karaokeEl = document.getElementById("karaoke");
    const mood = detectSemanticMood(beat, progress);
    const parX = Math.sin(clamped * 0.55) * 18;
    const parY = Math.cos(clamped * 0.45) * 12;
    if (grid) {
      grid.style.backgroundPosition = `${Math.round(clamped * 18 + parX * 0.3)}px ${Math.round(clamped * 24 + parY * 0.3)}px`;
    }
    if (karaokeEl) {
      karaokeEl.style.transform = `translate3d(${(parX * -0.25).toFixed(1)}px, ${(parY * -0.2).toFixed(1)}px, 0)`;
    }
    if (scan) {
      const scanY = Math.round(((progress * 1.15) % 1) * 100);
      scan.style.top = `${scanY}%`;
      scan.style.background = mood === "error"
        ? "linear-gradient(90deg,transparent,#FF5A4E,transparent)"
        : mood === "success"
          ? "linear-gradient(90deg,transparent,#5CE6BC,transparent)"
          : "linear-gradient(90deg,transparent,#38BDF8,transparent)";
      scan.style.opacity = mood === "error" ? "0.62" : "0.35";
    }
    if (vfx) {
      vfx.style.boxShadow = mood === "error"
        ? "inset 0 0 110px rgba(255,90,78,0.34)"
        : mood === "success"
          ? "inset 0 0 90px rgba(92,230,188,0.20)"
          : "none";
    }
    // Pro Polish: Floating ambient data particles
    const dots = document.querySelectorAll("#vfxParticles .vfx-dot");
    dots.forEach((dot, i) => {
      const speed = 0.08 + (i % 4) * 0.025;
      const yPct = ((clamped * speed + i * 0.13) % 1) * 105;
      const xSway = Math.sin(clamped * 0.9 + i * 1.4) * 18;
      dot.style.bottom = `${yPct.toFixed(1)}%`;
      dot.style.transform = `translateX(${xSway.toFixed(1)}px)`;
      dot.style.opacity = (0.22 + 0.35 * Math.sin(yPct / 105 * Math.PI)).toFixed(2);
      dot.style.background = mood === "error" ? "rgba(255,110,96,0.72)" : mood === "success" ? "rgba(92,230,188,0.68)" : "rgba(165,243,252,0.58)";
    });
    // Pro Polish: Diagonal glass reflection sheen sweep once per beat
    const sheen = document.getElementById("vfxSheen");
    if (sheen) {
      const sheenLeft = -45 + progress * 175;
      sheen.style.left = `${sheenLeft.toFixed(1)}%`;
    }

    // 8 Smooth Beat Transitions + Virtual 3D Camera (clean, zero shake/vibration!)
    const canvas = document.getElementById("canvas");
    const tr = easeOutBack(progress / 0.28);
    const transMode = ["zoom_punch", "slide_left", "slide_up", "pop_bounce", "slide_right", "zoom_out", "tilt_in", "fade_glow"][index % 8];
    const driftY = Math.round(Math.sin(clamped * 1.4) * 5);
    const focusZoom = 1 + Math.sin(progress * Math.PI) * 0.032;
    const camPanX = Math.round((progress - 0.5) * -14);
    const camRotY = (Math.sin(clamped * 0.7 + index) * 1.8).toFixed(2);
    const camRotX = (Math.cos(clamped * 0.55 + index) * 1.2).toFixed(2);
    const panAndShake = camPanX;
    const camPrefix = `perspective(1400px) rotateX(${camRotX}deg) rotateY(${camRotY}deg) `;
    if (transMode === "slide_left") {
      canvas.style.transform = `${camPrefix}translateX(${Math.round((1 - tr) * 110) + panAndShake}px) translateY(${driftY}px) scale(${focusZoom.toFixed(4)})`;
    } else if (transMode === "slide_right") {
      canvas.style.transform = `${camPrefix}translateX(${Math.round((1 - tr) * -110) + panAndShake}px) translateY(${driftY}px) scale(${focusZoom.toFixed(4)})`;
    } else if (transMode === "slide_up") {
      canvas.style.transform = `${camPrefix}translateX(${panAndShake}px) translateY(${Math.round((1 - tr) * 90) + driftY}px) scale(${focusZoom.toFixed(4)})`;
    } else if (transMode === "pop_bounce") {
      canvas.style.transform = `${camPrefix}translateX(${panAndShake}px) translateY(${driftY}px) scale(${((0.88 + 0.12 * tr) * focusZoom).toFixed(4)})`;
    } else if (transMode === "zoom_out") {
      canvas.style.transform = `${camPrefix}translateX(${panAndShake}px) translateY(${driftY}px) scale(${((1.1 - 0.1 * tr) * focusZoom).toFixed(4)})`;
    } else if (transMode === "tilt_in") {
      canvas.style.transform = `${camPrefix}translateX(${panAndShake}px) translateY(${driftY}px) rotate(${((1 - tr) * -3.5).toFixed(2)}deg) scale(${((0.94 + 0.06 * tr) * focusZoom).toFixed(4)})`;
    } else if (transMode === "fade_glow") {
      canvas.style.transform = `${camPrefix}translateX(${panAndShake}px) translateY(${driftY}px) scale(${focusZoom.toFixed(4)})`;
    } else {
      canvas.style.transform = `${camPrefix}translateX(${panAndShake}px) translateY(${driftY}px) scale(${((1.06 - 0.06 * tr) * focusZoom).toFixed(4)})`;
    }
    canvas.style.opacity = Math.min(1, 0.32 + Math.min(1, tr) * 0.68).toFixed(3);
    renderBeat(beat, index, progress);
    const dv = document.getElementById("clayDioramaVid");
    if (dv && dv.duration && Number.isFinite(dv.duration)) {
      const targetT = Math.min(dv.duration - 0.05, Math.max(0, (clamped - (beat.start || 0)) % dv.duration));
      if (Math.abs(dv.currentTime - targetT) > 0.04) dv.currentTime = targetT;
    }
    renderKaraoke(clamped, beat);
  };

  // Render frame 0 immediately
  window.seekToFrame(0);
})();
