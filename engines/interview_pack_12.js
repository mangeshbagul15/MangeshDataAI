/* MangeshDataAI — 12 Viral Tech Interview & Quiz Core Engines (300 -> 312 EXACT!) */
(function () {
  window.__INTERVIEW_PACK_12__ = {
    mcq_quiz: function (d, p, { esc }) {
      const reveal = p >= 0.58;
      const opts = Array.isArray(d.options) && d.options.length ? d.options.slice(0, 4) : [
        "A. CROSS JOIN",
        "B. INNER JOIN (deduped key)",
        "C. Full Table Scan",
        "D. UNION ALL",
      ];
      const ans = Number.isInteger(d.correct_idx) ? d.correct_idx : 1;
      return `<div style="width:940px;display:flex;flex-direction:column;gap:20px;">
        <div class="clay-card" style="padding:26px 30px;background:linear-gradient(145deg,#13192B,#0B1120);border:3px solid #38BDF8;color:#fff;">
          <div style="font-size:15px;font-weight:900;color:#38BDF8;letter-spacing:1.2px;margin-bottom:8px;">${esc(d.tag || "INTERVIEW MCQ QUIZ")}</div>
          <div style="font-size:30px;font-weight:900;line-height:1.28;">${esc(d.question || "Which join strategy avoids duplicate rows & preserves clean grain?")}</div>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;">
          ${opts.map((o, i) => {
            const isOk = reveal && i === ans;
            const isDim = reveal && i !== ans;
            return `<div class="clay-card" style="padding:24px 22px;font-size:22px;font-weight:900;color:${isOk ? "#092B20" : "#fff"};background:${isOk ? "linear-gradient(145deg,#5CE6BC,#24A982)" : "rgba(15,23,42,0.92)"};border:3px solid ${isOk ? "#5CE6BC" : "rgba(255,255,255,0.18)"};opacity:${isDim ? "0.45" : "1"};transform:scale(${isOk ? "1.04" : "1"});display:flex;justify-content:space-between;align-items:center;">
              <span>${esc(o)}</span>${isOk ? `<span style="font-size:26px;">✓</span>` : ""}
            </div>`;
          }).join("")}
        </div>
        <div class="clay-card" style="padding:16px 24px;border-radius:999px;text-align:center;font-size:21px;font-weight:900;background:${reveal ? "#5CE6BC;color:#092B20;" : "#FDE047;color:#1E293B;"}">
          ${reveal ? esc(d.explain || "✓ Option B is correct! Unique join keys prevent row explosion.") : "⏱ Comment your answer before the reveal!"}
        </div>
      </div>`;
    },

    fill_in_blank: function (d, p, { esc }) {
      const filled = p >= 0.52;
      const tokens = Array.isArray(d.tokens) && d.tokens.length ? d.tokens : ["ROW_NUMBER()", "RANK()", "GROUP BY", "COUNT(*)"];
      const answer = d.answer || tokens[0];
      return `<div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="padding:28px 30px;background:#0B1120;border:3px solid #A78BFA;color:#fff;font-family:Consolas,monospace;">
          <div style="font-size:15px;font-weight:900;color:#C4B5FD;margin-bottom:14px;font-family:Inter,sans-serif;">${esc(d.tag || "FILL IN THE SQL BLANK")}</div>
          <div style="font-size:27px;font-weight:900;line-height:1.6;">
            ${esc(d.prefix || "SELECT user_id,")}
            <span style="display:inline-block;padding:4px 18px;border-radius:12px;margin:0 8px;border:3px dashed ${filled ? "#5CE6BC" : "#FDE047"};background:${filled ? "rgba(92,230,188,0.22)" : "rgba(253,224,71,0.14)"};color:${filled ? "#5CE6BC" : "#FDE047"};">
              ${filled ? esc(answer) : "__________"}
            </span>
            ${esc(d.suffix || "OVER (PARTITION BY dept ORDER BY sal DESC);")}
          </div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:14px;">
          ${tokens.map((t) => {
            const ok = filled && t === answer;
            return `<div class="clay-card" style="padding:18px 10px;text-align:center;font-family:Consolas,monospace;font-size:18px;font-weight:900;background:${ok ? "#5CE6BC;color:#092B20;" : "#1E293B;color:#E2E8F0;"}border:2.5px solid ${ok ? "#5CE6BC" : "rgba(255,255,255,0.18)"};transform:scale(${ok ? "1.06" : "1"});">${esc(t)}</div>`;
          }).join("")}
        </div>
      </div>`;
    },

    match_the_pairs: function (d, p, { esc }) {
      const left = Array.isArray(d.left) && d.left.length ? d.left.slice(0, 3) : ["SCD Type 2", "Deadlock", "Idempotency"];
      const right = Array.isArray(d.right) && d.right.length ? d.right.slice(0, 3) : ["Cycle Wait Graph", "No Double Debit", "History End Date"];
      const map = Array.isArray(d.pairs) && d.pairs.length ? d.pairs : [2, 0, 1];
      const colors = ["#38BDF8", "#FB7185", "#5CE6BC"];
      const lit = Math.floor(p * 3.6);
      const ys = [65, 195, 325];
      return `<div style="width:940px;display:flex;flex-direction:column;gap:16px;">
        <div class="clay-card" style="padding:18px 24px;background:#0B1120;border:2.5px solid #38BDF8;color:#fff;text-align:center;font-size:26px;font-weight:900;">${esc(d.title || "Match the Pairs — Core Concepts")}</div>
        <div style="position:relative;width:940px;height:390px;">
          <svg viewBox="0 0 940 390" style="position:absolute;inset:0;width:100%;height:100%;">
            ${map.map((ri, li) => `<path d="M 300 ${ys[li]} C 470 ${ys[li]}, 470 ${ys[ri]}, 640 ${ys[ri]}" fill="none" stroke="${li <= lit ? colors[li] : "rgba(255,255,255,0.16)"}" stroke-width="${li <= lit ? "6" : "3"}" stroke-linecap="round"/>`).join("")}
          </svg>
          ${left.map((t, i) => `<div class="clay-card" style="position:absolute;left:16px;top:${ys[i]-40}px;width:280px;padding:24px 16px;text-align:center;font-size:22px;font-weight:900;color:#fff;background:#111827;border:3px solid ${colors[i]};">${esc(t)}</div>`).join("")}
          ${right.map((t, i) => `<div class="clay-card" style="position:absolute;left:644px;top:${ys[i]-40}px;width:280px;padding:24px 16px;text-align:center;font-size:20px;font-weight:900;color:#fff;background:#111827;border:3px solid rgba(255,255,255,0.28);">${esc(t)}</div>`).join("")}
        </div>
      </div>`;
    },

    odd_one_out: function (d, p, { esc }) {
      const reveal = p >= 0.55;
      const items = Array.isArray(d.items) && d.items.length ? d.items.slice(0, 4) : ["Parquet", "ORC", "Avro", "JSON"];
      const odd = Number.isInteger(d.odd_idx) ? d.odd_idx : 3;
      return `<div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="padding:20px 26px;background:#0B1120;border:3px solid #FB7185;color:#fff;text-align:center;font-size:28px;font-weight:900;">${esc(d.title || "Odd One Out — Which Doesn't Belong?")}</div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:18px;">
          ${items.map((it, i) => {
            const isOdd = reveal && i === odd;
            return `<div class="clay-card" style="padding:36px 20px;text-align:center;font-size:28px;font-weight:900;color:#fff;background:${isOdd ? "linear-gradient(145deg,#FF5A4E,#B91C1C)" : "#111827"};border:3.5px solid ${isOdd ? "#FF8A80" : "rgba(255,255,255,0.22)"};transform:scale(${isOdd ? "1.06" : reveal ? "0.94" : "1"});opacity:${reveal && !isOdd ? "0.55" : "1"};">${esc(it)}${isOdd ? `<div style="font-size:15px;margin-top:8px;">✕ ODD ONE OUT!</div>` : ""}</div>`;
          }).join("")}
        </div>
        <div class="clay-card" style="padding:16px 24px;border-radius:999px;text-align:center;font-size:21px;font-weight:900;background:${reveal ? "#5CE6BC;color:#092B20;" : "#FDE047;color:#1E293B;"}">
          ${reveal ? esc(d.reason || "JSON is text row-based; Parquet, ORC & Avro are binary big-data formats!") : "Spot the odd format in 3 seconds!"}
        </div>
      </div>`;
    },

    two_truths_one_lie: function (d, p, { esc }) {
      const reveal = p >= 0.55;
      const stmts = Array.isArray(d.statements) && d.statements.length ? d.statements.slice(0, 3) : [
        "Snowflake separates storage & compute.",
        "Zero-Copy Clone duplicates all S3 bytes.",
        "Micro-partitions prune unread blocks.",
      ];
      const lieIdx = Number.isInteger(d.lie_idx) ? d.lie_idx : 1;
      return `<div style="width:940px;display:flex;flex-direction:column;gap:18px;">
        <div class="clay-card" style="padding:18px 24px;background:#0B1120;border:3px solid #FBBF24;color:#fff;text-align:center;font-size:27px;font-weight:900;">${esc(d.title || "Two Truths & One Lie!")}</div>
        ${stmts.map((s, i) => {
          const isLie = i === lieIdx;
          const bg = !reveal ? "#111827" : isLie ? "linear-gradient(145deg,#7F1D1D,#991B1B)" : "linear-gradient(145deg,#064E3B,#047857)";
          const bdr = !reveal ? "rgba(255,255,255,0.2)" : isLie ? "#FF6B57" : "#5CE6BC";
          return `<div class="clay-card" style="padding:24px 26px;background:${bg};border:3px solid ${bdr};color:#fff;display:flex;justify-content:space-between;align-items:center;font-size:23px;font-weight:900;">
            <span>${i + 1}. ${esc(s)}</span>
            ${reveal ? `<span style="padding:6px 14px;border-radius:999px;font-size:15px;background:${isLie ? "#FF5A4E" : "#5CE6BC;color:#092B20;"};">${isLie ? "LIE ✕" : "TRUTH ✓"}</span>` : ""}
          </div>`;
        }).join("")}
      </div>`;
    },

    roleplay_split: function (d, p, { esc }) {
      const showAns = p >= 0.42;
      return `<div style="width:940px;display:flex;flex-direction:column;gap:20px;">
        <div class="clay-card" style="padding:16px 24px;background:#0B1120;border:2.5px solid #38BDF8;color:#fff;text-align:center;font-size:26px;font-weight:900;">${esc(d.title || "Interviewer vs Candidate Roleplay")}</div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
          <div class="clay-card" style="padding:28px 24px;background:linear-gradient(145deg,#1E1B4B,#312E81);border:3px solid #818CF8;color:#fff;">
            <div style="font-size:15px;font-weight:900;color:#C7D2FE;margin-bottom:10px;">🎙 INTERVIEWER ASKS</div>
            <div style="font-size:24px;font-weight:900;line-height:1.38;">${esc(d.question || "How would you design a 10M req/s UPI ledger with zero double-debit?")}</div>
          </div>
          <div class="clay-card" style="padding:28px 24px;background:linear-gradient(145deg,#064E3B,#065F46);border:3px solid #5CE6BC;color:#fff;opacity:${showAns ? "1" : "0.38"};transform:scale(${showAns ? "1.03" : "0.96"});">
            <div style="font-size:15px;font-weight:900;color:#A7F3D0;margin-bottom:10px;">💡 SENIOR CANDIDATE</div>
            <div style="font-size:22px;font-weight:900;line-height:1.42;">${esc(d.answer || "1. Idempotency key at API GW\n2. CP double-entry ledger\n3. Kafka + T+0 recon gate ✓")}</div>
          </div>
        </div>
      </div>`;
    },

    bigo_curve: function (d, p, { esc }) {
      const k = Math.max(0.15, Math.min(1, p * 1.15));
      const labels = Array.isArray(d.labels) && d.labels.length >= 4 ? d.labels : ["O(1) Hash", "O(log N)", "O(N) Scan", "O(N²) Loop ✕"];
      return `<div style="width:940px;display:flex;flex-direction:column;gap:18px;">
        <div class="clay-card" style="padding:18px 24px;background:#0B1120;border:2.5px solid #22D3EE;color:#fff;text-align:center;font-size:26px;font-weight:900;">${esc(d.title || "Big-O Complexity Scale")}</div>
        <div class="clay-card" style="padding:26px;background:#0B1120;border:2px solid rgba(255,255,255,0.16);">
          <svg viewBox="0 0 860 360" style="width:100%;height:360px;">
            <line x1="60" y1="310" x2="820" y2="310" stroke="#475569" stroke-width="3"/>
            <line x1="60" y1="30" x2="60" y2="310" stroke="#475569" stroke-width="3"/>
            <path d="M60 285 L${60 + 740 * k} 285" fill="none" stroke="#5CE6BC" stroke-width="7" stroke-linecap="round"/>
            <path d="M60 310 Q 320 265, ${60 + 740 * k} 230" fill="none" stroke="#38BDF8" stroke-width="7" stroke-linecap="round"/>
            <path d="M60 310 L${60 + 740 * k} ${310 - 170 * k}" fill="none" stroke="#FBBF24" stroke-width="7" stroke-linecap="round"/>
            <path d="M60 310 Q 420 290, ${60 + 500 * k} ${310 - 275 * k}" fill="none" stroke="#FF5A4E" stroke-width="8" stroke-linecap="round"/>
            <text x="720" y="275" fill="#5CE6BC" font-size="22" font-weight="900">${esc(labels[0])}</text>
            <text x="690" y="218" fill="#38BDF8" font-size="22" font-weight="900">${esc(labels[1])}</text>
            <text x="690" y="130" fill="#FBBF24" font-size="22" font-weight="900">${esc(labels[2])}</text>
            <text x="455" y="45" fill="#FF5A4E" font-size="24" font-weight="900">${esc(labels[3])}</text>
          </svg>
        </div>
      </div>`;
    },

    stack_exploded_3d: function (d, p, { esc }) {
      const gap = 16 + Math.round(p * 32);
      const layers = Array.isArray(d.layers) && d.layers.length ? d.layers.slice(0, 3) : [
        { name: "Memory Cache (Redis)", sub: "0.2ms Ultra-Fast", col: "#38BDF8" },
        { name: "Compute Engine (Spark)", sub: "Parallel Transform", col: "#A78BFA" },
        { name: "Storage Cluster (S3 / Iceberg)", sub: "Durable Parquet", col: "#5CE6BC" },
      ];
      return `<div style="width:940px;display:flex;flex-direction:column;gap:18px;align-items:center;">
        <div class="clay-card" style="width:100%;padding:18px 24px;background:#0B1120;border:2.5px solid #A78BFA;color:#fff;text-align:center;font-size:26px;font-weight:900;">${esc(d.title || "3D Server & DB Exploded Stack")}</div>
        <div style="display:flex;flex-direction:column;gap:${gap}px;width:760px;transform:perspective(1200px) rotateX(18deg) rotateZ(-4deg);margin-top:20px;">
          ${layers.map((l, i) => `<div class="clay-card" style="padding:26px 32px;background:linear-gradient(145deg,#111827,#0F172A);border:3.5px solid ${l.col};color:#fff;display:flex;justify-content:space-between;align-items:center;box-shadow:0 22px 40px rgba(0,0,0,0.5),0 0 24px ${l.col}55;">
            <span style="font-size:24px;font-weight:900;">0${i + 1}. ${esc(l.name)}</span>
            <span style="font-size:17px;font-weight:900;color:${l.col};">${esc(l.sub)}</span>
          </div>`).join("")}
        </div>
      </div>`;
    },

    tradeoff_slider: function (d, p, { esc }) {
      const pct = Math.round(18 + p * 68);
      return `<div style="width:940px;display:flex;flex-direction:column;gap:22px;">
        <div class="clay-card" style="padding:20px 26px;background:#0B1120;border:2.5px solid #FBBF24;color:#fff;text-align:center;font-size:27px;font-weight:900;">${esc(d.title || "Engineering Trade-Off Meter")}</div>
        <div class="clay-card" style="padding:36px 34px;background:#111827;border:3px solid rgba(255,255,255,0.18);color:#fff;">
          <div style="display:flex;justify-content:space-between;font-size:22px;font-weight:900;margin-bottom:26px;">
            <span style="color:#38BDF8;">⚡ ${esc(d.left_label || "Low Latency (Real-Time)")}</span>
            <span style="color:#5CE6BC;">💰 ${esc(d.right_label || "Low Cost (Batch)")}</span>
          </div>
          <div style="position:relative;height:28px;border-radius:999px;background:linear-gradient(90deg,#38BDF8,#A78BFA,#5CE6BC);">
            <div style="position:absolute;top:-14px;left:${pct}%;transform:translateX(-50%);width:56px;height:56px;border-radius:50%;background:#FFFFFF;border:6px solid #0B1120;box-shadow:0 0 28px rgba(255,255,255,0.7);"></div>
          </div>
          <div style="text-align:center;margin-top:34px;font-size:22px;font-weight:900;color:#FDE047;">
            ${pct < 50 ? esc(d.left_note || "Fastest response — higher compute spend") : esc(d.right_note || "Lowest cloud bill — minutes/hourly delay")}
          </div>
        </div>
      </div>`;
    },

    code_dry_run: function (d, p, { esc }) {
      const rows = Array.isArray(d.rows) && d.rows.length ? d.rows.slice(0, 4) : [
        ["1", "x = [1, 2, 3], total = 0", "total=0"],
        ["2", "i = 1 → total += 1", "total=1"],
        ["3", "i = 2 → total += 2", "total=3"],
        ["4", "i = 3 → total += 3", "total=6 ✓"],
      ];
      const active = Math.min(rows.length - 1, Math.floor(p * rows.length));
      return `<div style="width:940px;display:flex;flex-direction:column;gap:18px;">
        <div class="clay-card" style="padding:18px 24px;background:#0B1120;border:2.5px solid #5CE6BC;color:#fff;font-size:26px;font-weight:900;text-align:center;">${esc(d.title || "Code Dry Run — Step-by-Step Trace")}</div>
        <div class="clay-card" style="padding:18px;background:#0B1120;border:2px solid rgba(255,255,255,0.16);font-family:Consolas,monospace;">
          ${rows.map((r, i) => `<div style="display:grid;grid-template-columns:80px 1fr 180px;gap:12px;padding:18px 18px;margin-bottom:8px;border-radius:14px;font-size:21px;font-weight:900;background:${i === active ? "linear-gradient(145deg,#064E3B,#047857)" : "rgba(255,255,255,0.04)"};border:2px solid ${i === active ? "#5CE6BC" : "transparent"};color:#fff;">
            <span style="color:#94A3B8;">#${esc(r[0])}</span><span>${esc(r[1])}</span><span style="text-align:right;color:#FDE047;">${esc(r[2])}</span>
          </div>`).join("")}
        </div>
      </div>`;
    },

    live_telemetry: function (d, p, { esc }) {
      const baseTps = Number(d.base_tps) > 0 ? Number(d.base_tps) : 38000;
      const tps = Math.round(baseTps + Math.sin(p * 6) * (baseTps * 0.18)).toLocaleString();
      const baseLat = Number(d.base_latency) > 0 ? Number(d.base_latency) : 6;
      const lat = (baseLat + Math.abs(Math.cos(p * 5)) * 4).toFixed(1);
      const loss = d.loss || "0.0%";
      const k1 = d.kpi1_label || "THROUGHPUT";
      const k2 = d.kpi2_label || "P99 LATENCY";
      const k3 = d.kpi3_label || "PACKET LOSS";
      return `<div style="width:940px;display:flex;flex-direction:column;gap:18px;">
        <div class="clay-card" style="padding:16px 24px;background:#0B1120;border:2.5px solid #22D3EE;color:#fff;display:flex;justify-content:space-between;align-items:center;">
          <span style="font-size:25px;font-weight:900;">${esc(d.title || "Live Telemetry Dashboard")}</span>
          <span style="font-size:14px;font-weight:900;background:#5CE6BC;color:#092B20;padding:5px 14px;border-radius:999px;">● LIVE</span>
        </div>
        <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;">
          <div class="clay-card" style="padding:22px;background:#111827;border:3px solid #38BDF8;text-align:center;color:#fff;"><div style="font-size:14px;color:#94A3B8;font-weight:800;">${esc(k1)}</div><div style="font-size:34px;font-weight:900;color:#38BDF8;">${tps}/s</div></div>
          <div class="clay-card" style="padding:22px;background:#111827;border:3px solid #FBBF24;text-align:center;color:#fff;"><div style="font-size:14px;color:#94A3B8;font-weight:800;">${esc(k2)}</div><div style="font-size:34px;font-weight:900;color:#FBBF24;">${lat}ms</div></div>
          <div class="clay-card" style="padding:22px;background:#111827;border:3px solid #5CE6BC;text-align:center;color:#fff;"><div style="font-size:14px;color:#94A3B8;font-weight:800;">${esc(k3)}</div><div style="font-size:34px;font-weight:900;color:#5CE6BC;">${esc(loss)}</div></div>
        </div>
        <div class="clay-card" style="padding:20px;background:#0B1120;border:2px solid rgba(255,255,255,0.16);">
          <svg viewBox="0 0 860 150" style="width:100%;height:150px;">
            <path d="M10 110 Q 140 ${40 + Math.sin(p*6)*20}, 280 85 T 560 ${55 + Math.cos(p*5)*22} T 850 65" fill="none" stroke="#22D3EE" stroke-width="6" stroke-linecap="round"/>
            <path d="M10 125 Q 160 95, 300 115 T 600 92 T 850 105" fill="none" stroke="#5CE6BC" stroke-width="5" stroke-linecap="round" opacity=".8"/>
          </svg>
        </div>
      </div>`;
    },

    dlq_magnet_routing: function (d, p, { esc }) {
      const pull = p >= 0.4;
      const okTitle = d.ok_title || "✓ Main Kafka Topic";
      const okSub = d.ok_sub || "Valid JSON → Processed 0 lag";
      const dlqTitle = d.dlq_title || "🧲 Dead Letter Queue";
      const dlqSub = d.dlq_sub || "Corrupt Event Isolated → Retry Later";
      return `<div style="width:940px;display:flex;flex-direction:column;gap:20px;">
        <div class="clay-card" style="padding:18px 24px;background:#0B1120;border:2.5px solid #FF5A4E;color:#fff;text-align:center;font-size:26px;font-weight:900;">${esc(d.title || "Dead Letter Queue (DLQ) Routing")}</div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:22px;">
          <div class="clay-card" style="padding:28px 22px;background:#064E3B;border:3px solid #5CE6BC;color:#fff;text-align:center;">
            <div style="font-size:22px;font-weight:900;margin-bottom:10px;">${esc(okTitle)}</div>
            <div style="font-size:19px;font-weight:800;color:#A7F3D0;">${esc(okSub)}</div>
          </div>
          <div class="clay-card" style="padding:28px 22px;background:${pull ? "#7F1D1D" : "#1E293B"};border:3px solid ${pull ? "#FF5A4E" : "rgba(255,255,255,0.2)"};color:#fff;text-align:center;transform:scale(${pull ? "1.05" : "0.97"});box-shadow:${pull ? "0 0 36px rgba(255,90,78,0.48)" : "none"};">
            <div style="font-size:22px;font-weight:900;margin-bottom:10px;">${esc(dlqTitle)}</div>
            <div style="font-size:19px;font-weight:800;color:#FECACA;">${esc(dlqSub)}</div>
          </div>
        </div>
        <div class="clay-card" style="padding:16px 24px;border-radius:999px;text-align:center;font-size:21px;font-weight:900;background:#FDE047;color:#1E293B;">
          ${esc(d.footer || "1 Bad Message Never Crashes the Whole Pipeline ✓")}
        </div>
      </div>`;
    },
  };
})();
