// Escenarios dibujados en el mismo estilo plano de los personajes.
// Cada uno recibe (t, mood, W, H, piso) y pinta el fondo completo.
// piso = altura donde apoyan los pies en el plano general.
(() => {
  const rnd = (s) => { const x = Math.sin(s * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const rr = (x, y, w, h, r) => drawRoundedRect(x, y, w, h, r);
  const grad = (y0, y1, stops) => {
    const g = ctx.createLinearGradient(0, y0, 0, y1);
    stops.forEach(([o, c]) => g.addColorStop(o, c)); return g;
  };
  const brillo = (x, y, r, color) => {
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, color); g.addColorStop(1, 'transparent');
    ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2);
  };
  // Suelo con perspectiva hacia un punto de fuga.
  function suelo(W, H, piso, c1, c2, lineas) {
    ctx.fillStyle = grad(piso - 40, H, [[0, c1], [1, c2]]);
    ctx.fillRect(0, piso - 40, W, H - piso + 40);
    ctx.strokeStyle = lineas; ctx.lineWidth = 3;
    for (let i = -8; i <= 8; i++) {
      ctx.beginPath(); ctx.moveTo(W / 2 + i * 60, piso - 40); ctx.lineTo(W / 2 + i * 420, H); ctx.stroke();
    }
    for (let k = 0; k < 7; k++) {
      const y = piso - 40 + Math.pow(k / 6, 1.8) * (H - piso + 40);
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
    }
  }
  function ventanaNoche(x, y, w, h, t, semilla) {
    ctx.save(); rr(x, y, w, h, w / 2); ctx.clip();
    ctx.fillStyle = grad(y, y + h, [[0, '#0b1a3a'], [1, '#1e1b4b']]); ctx.fillRect(x, y, w, h);
    for (let i = 0; i < 18; i++) {
      ctx.fillStyle = `rgba(255,255,255,${.4 + .6 * Math.abs(Math.sin(t * 2 + i))})`;
      ctx.fillRect(x + rnd(semilla + i) * w, y + rnd(semilla + i * 3) * h * .7, 3, 3);
    }
    ctx.fillStyle = '#0a0f1f';
    for (let i = 0; i < 5; i++) { const bw = w / 5; const bh = 80 + rnd(semilla + i * 9) * 200; ctx.fillRect(x + i * bw, y + h - bh, bw - 6, bh); }
    ctx.restore();
  }

  const E = {};

  E.mansion = (t, mood, W, H, piso) => {
    ctx.fillStyle = grad(0, piso, [[0, '#3a1a0b'], [1, '#1c0b04']]); ctx.fillRect(0, 0, W, piso);
    // Ventanales y cortinas.
    [[110, 360], [700, 360]].forEach(([x, y], i) => {
      ventanaNoche(x, y, 270, 760, t, i * 50);
      ctx.strokeStyle = '#d4a017'; ctx.lineWidth = 12; rr(x, y, 270, 760, 135); ctx.stroke();
      ctx.fillStyle = '#7f1d1d';
      ctx.beginPath(); ctx.moveTo(x - 60, 300); ctx.lineTo(x + 40, 300); ctx.quadraticCurveTo(x - 10, 700, x + 30, 1180); ctx.lineTo(x - 60, 1180); ctx.fill();
      ctx.beginPath(); ctx.moveTo(x + 330, 300); ctx.lineTo(x + 230, 300); ctx.quadraticCurveTo(x + 280, 700, x + 240, 1180); ctx.lineTo(x + 330, 1180); ctx.fill();
    });
    // Cuadro dorado entre ventanas.
    ctx.fillStyle = '#d4a017'; ctx.fillRect(455, 520, 170, 220); ctx.fillStyle = '#1f2937'; ctx.fillRect(470, 535, 140, 190);
    ctx.fillStyle = '#f1c29b'; ctx.beginPath(); ctx.arc(540, 600, 32, 0, 7); ctx.fill(); ctx.fillStyle = '#581c87'; ctx.fillRect(500, 640, 80, 85);
    // Zócalo.
    ctx.fillStyle = '#2a1206'; ctx.fillRect(0, piso - 330, W, 290);
    ctx.strokeStyle = 'rgba(212,160,23,.6)'; ctx.lineWidth = 4;
    for (let x = 30; x < W; x += 180) ctx.strokeRect(x, piso - 300, 150, 220);
    suelo(W, H, piso, '#e7dcc8', '#8b7d6b', 'rgba(60,40,20,.35)');
    // Alfombra roja.
    ctx.fillStyle = '#991b1b'; ctx.beginPath(); ctx.moveTo(W / 2 - 160, piso - 40); ctx.lineTo(W / 2 + 160, piso - 40); ctx.lineTo(W / 2 + 420, H); ctx.lineTo(W / 2 - 420, H); ctx.fill();
    // Lámpara de araña que se balancea.
    ctx.save(); ctx.translate(W / 2, 0); ctx.rotate(Math.sin(t * 1.3) * (mood === 'crash' ? .12 : .04));
    ctx.strokeStyle = '#a16207'; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, 170); ctx.stroke();
    brillo(0, 230, 330, mood === 'crash' ? 'rgba(239,68,68,.25)' : 'rgba(253,224,71,.35)');
    ctx.fillStyle = '#d4a017'; ctx.beginPath(); ctx.ellipse(0, 230, 170, 34, 0, 0, 7); ctx.fill();
    for (let i = -3; i <= 3; i++) {
      ctx.fillStyle = '#fef3c7'; ctx.fillRect(i * 50 - 6, 170, 12, 40);
      ctx.fillStyle = `rgba(253,224,71,${.7 + .3 * Math.sin(t * 12 + i)})`; ctx.beginPath(); ctx.ellipse(i * 50, 160, 8, 14, 0, 0, 7); ctx.fill();
      ctx.fillStyle = 'rgba(255,255,255,.7)'; ctx.beginPath(); ctx.moveTo(i * 50, 265); ctx.lineTo(i * 50 - 9, 290); ctx.lineTo(i * 50, 315); ctx.lineTo(i * 50 + 9, 290); ctx.fill();
    }
    ctx.restore();
  };

  E.tienda = (t, mood, W, H, piso) => {
    ctx.fillStyle = grad(0, piso, [[0, '#1a0b1f'], [1, '#0d0612']]); ctx.fillRect(0, 0, W, piso);
    // Letrero de neón.
    const parpadeo = mood === 'crash' ? (Math.sin(t * 23) > 0 ? 1 : .25) : 1;
    ctx.save(); ctx.globalAlpha = parpadeo; ctx.shadowColor = '#ec4899'; ctx.shadowBlur = 50;
    ctx.fillStyle = '#f9a8d4'; ctx.font = '900 150px Cinzel, serif'; ctx.textAlign = 'center'; ctx.fillText('LUXE', W / 2, 260);
    ctx.restore();
    // Estanterías con bolsos y cajas.
    const colores = ['#f59e0b', '#ec4899', '#a855f7', '#22d3ee', '#ef4444', '#f8fafc'];
    [470, 760, 1050].forEach((y, fila) => {
      ctx.fillStyle = 'rgba(253,224,71,.15)'; ctx.fillRect(60, y - 210, W - 120, 210);
      ctx.fillStyle = '#d4a017'; ctx.fillRect(60, y, W - 120, 14);
      for (let i = 0; i < 6; i++) {
        const x = 110 + i * 150, c = colores[(i + fila * 2) % 6];
        if ((i + fila) % 2) { ctx.fillStyle = c; rr(x, y - 120, 100, 120, 14); ctx.fill(); ctx.strokeStyle = c; ctx.lineWidth = 8; ctx.beginPath(); ctx.arc(x + 50, y - 120, 30, Math.PI, 0); ctx.stroke(); }
        else { ctx.fillStyle = c; ctx.fillRect(x, y - 70, 110, 70); ctx.fillStyle = 'rgba(0,0,0,.25)'; ctx.fillRect(x, y - 70, 110, 14); }
      }
    });
    // Focos.
    for (let i = 0; i < 3; i++) {
      const x = 200 + i * 340;
      ctx.fillStyle = `rgba(255,240,200,${.07 + .03 * Math.sin(t * 2 + i)})`;
      ctx.beginPath(); ctx.moveTo(x - 30, 0); ctx.lineTo(x + 30, 0); ctx.lineTo(x + 260, piso); ctx.lineTo(x - 260, piso); ctx.fill();
    }
    suelo(W, H, piso, '#1f1024', '#050205', 'rgba(236,72,153,.18)');
    // Bolsas de compra en el suelo.
    [[90, '#ec4899'], [870, '#f59e0b'], [960, '#f8fafc']].forEach(([x, c]) => {
      ctx.fillStyle = c; ctx.fillRect(x, piso + 60, 110, 140); ctx.strokeStyle = c; ctx.lineWidth = 7; ctx.beginPath(); ctx.arc(x + 55, piso + 60, 32, Math.PI, 0); ctx.stroke();
    });
  };

  E.calle = (t, mood, W, H, piso) => {
    ctx.fillStyle = grad(0, piso, [[0, '#120726'], [1, '#2a0d3d']]); ctx.fillRect(0, 0, W, piso);
    ctx.fillStyle = 'rgba(255,255,255,.9)'; ctx.beginPath(); ctx.arc(820, 260, 70, 0, 7); ctx.fill();
    // Rascacielos con ventanas encendidas.
    for (let i = 0; i < 9; i++) {
      const bw = 140, x = i * 125 - 30, bh = 500 + rnd(i * 4.1) * 700, y = piso - 40 - bh;
      ctx.fillStyle = i % 2 ? '#0c0618' : '#140a24'; ctx.fillRect(x, y, bw, bh);
      for (let fy = y + 30; fy < piso - 80; fy += 55) for (let fx = x + 18; fx < x + bw - 20; fx += 36)
        if (rnd(fx * 3 + fy) > .45) { ctx.fillStyle = rnd(fx + fy) > .8 ? '#f472b6' : 'rgba(253,224,71,.8)'; ctx.fillRect(fx, fy, 18, 26); }
    }
    // Asfalto con rayas que corren.
    ctx.fillStyle = '#111014'; ctx.fillRect(0, piso - 40, W, H - piso + 40);
    ctx.fillStyle = '#facc15';
    for (let k = 0; k < 8; k++) {
      const p = ((k / 8 + t * .6) % 1), y = piso - 40 + p * p * (H - piso + 40), w = 10 + p * 50, h = 10 + p * 90;
      ctx.fillRect(W / 2 - w / 2, y, w, h);
    }
    // Deportivo al fondo con faros.
    ctx.save(); ctx.translate(780 + Math.sin(t * .7) * 20, piso - 30);
    ctx.fillStyle = mood === 'crash' ? '#374151' : '#dc2626';
    ctx.beginPath(); ctx.moveTo(-200, 0); ctx.lineTo(-190, -60); ctx.lineTo(-90, -80); ctx.lineTo(-30, -130); ctx.lineTo(90, -130); ctx.lineTo(160, -75); ctx.lineTo(210, -60); ctx.lineTo(215, 0); ctx.fill();
    ctx.fillStyle = '#93c5fd'; ctx.beginPath(); ctx.moveTo(-20, -120); ctx.lineTo(80, -120); ctx.lineTo(135, -78); ctx.lineTo(-70, -78); ctx.fill();
    ctx.fillStyle = '#0a0a0a'; [-120, 130].forEach((x) => { ctx.beginPath(); ctx.arc(x, 0, 38, 0, 7); ctx.fill(); });
    if (mood !== 'crash') brillo(205, -45, 160, 'rgba(254,249,195,.55)');
    ctx.restore();
    // Lluvia si hay pánico.
    if (mood === 'crash') {
      ctx.strokeStyle = 'rgba(148,163,184,.45)'; ctx.lineWidth = 3;
      for (let i = 0; i < 90; i++) { const x = rnd(i) * W, y = (rnd(i * 2) * H + t * 1800) % H; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - 12, y + 50); ctx.stroke(); }
    }
  };

  E.bolsa = (t, mood, W, H, piso) => {
    ctx.fillStyle = '#05070c'; ctx.fillRect(0, 0, W, H);
    const sube = mood !== 'crash';
    const color = sube ? '#22c55e' : '#ef4444';
    // Muro de monitores con velas japonesas.
    for (let f = 0; f < 3; f++) for (let c = 0; c < 2; c++) {
      const x = 60 + c * 495, y = 320 + f * 360, w = 465, h = 330;
      ctx.fillStyle = '#0f172a'; rr(x, y, w, h, 14); ctx.fill(); ctx.strokeStyle = '#1e293b'; ctx.lineWidth = 8; ctx.stroke();
      const sem = f * 7 + c * 3;
      let v = h * .5;
      for (let i = 0; i < 12; i++) {
        const paso = (sube ? -1 : 1) * (rnd(sem + i) * 30 - 6);
        const visible = i < ((t * 6 + sem) % 16);
        if (!visible) break;
        const alto = 20 + rnd(sem * 2 + i) * 50, up = paso < 0;
        ctx.fillStyle = up ? '#22c55e' : '#ef4444';
        ctx.fillRect(x + 25 + i * 36, y + Math.min(Math.max(v, 30), h - 80), 22, alto);
        v += paso;
      }
      ctx.fillStyle = color; ctx.font = '800 34px "JetBrains Mono", monospace';
      ctx.fillText((sube ? '+' : '-') + (3 + rnd(sem) * 40).toFixed(1) + '%', x + 24, y + 50);
    }
    brillo(W / 2, 900, 900, sube ? 'rgba(34,197,94,.12)' : 'rgba(239,68,68,.2)');
    // Cinta de cotizaciones arriba.
    ctx.fillStyle = '#000'; ctx.fillRect(0, 170, W, 80);
    ctx.font = '800 40px "JetBrains Mono", monospace'; ctx.fillStyle = color;
    const tc = (window.TEXTOS_VIDEO || {}).cinta || { oro: 'ORO', acciones: 'ACCIONES', deuda: 'DEUDA' };
    const cinta = sube ? `${tc.oro} +4.2%  ▲  BTC +12%  ▲  S&P +1.8%  ▲  ${tc.acciones} +9%  ▲  ` : `${tc.oro} -4.2%  ▼  BTC -31%  ▼  S&P -8.8%  ▼  ${tc.deuda} +98%  ▼  `;
    const ancho = ctx.measureText(cinta).width, off = -(t * 260) % ancho;
    for (let x = off; x < W; x += ancho) ctx.fillText(cinta, x, 225);
    suelo(W, H, piso, '#0b1220', '#020306', 'rgba(56,189,248,.12)');
  };

  E.oficina = (t, mood, W, H, piso) => {
    ctx.fillStyle = grad(0, piso, [[0, '#334155'], [1, '#1e293b']]); ctx.fillRect(0, 0, W, piso);
    // Ventanal de día con ciudad.
    ctx.fillStyle = grad(250, 1100, [[0, '#7dd3fc'], [1, '#e0f2fe']]); ctx.fillRect(420, 250, 600, 850);
    for (let i = 0; i < 6; i++) { const bh = 250 + rnd(i * 6) * 400; ctx.fillStyle = i % 2 ? '#94a3b8' : '#64748b'; ctx.fillRect(420 + i * 100, 1100 - bh, 92, bh); }
    ctx.strokeStyle = '#0f172a'; ctx.lineWidth = 16; ctx.strokeRect(420, 250, 600, 850); ctx.beginPath(); ctx.moveTo(720, 250); ctx.lineTo(720, 1100); ctx.stroke();
    // Estantería con libros.
    ctx.fillStyle = '#3f2a1d'; ctx.fillRect(40, 300, 320, 820);
    for (let f = 0; f < 4; f++) {
      ctx.fillStyle = '#291b12'; ctx.fillRect(40, 300 + f * 205 + 190, 320, 15);
      for (let i = 0; i < 7; i++) { ctx.fillStyle = ['#065f46', '#1e3a8a', '#7c2d12', '#334155', '#10b981'][(i + f) % 5]; ctx.fillRect(60 + i * 42, 300 + f * 205 + 50 + rnd(i + f * 9) * 40, 34, 140 - rnd(i + f * 9) * 40); }
    }
    // Reloj de pared con segundero.
    ctx.save(); ctx.translate(200, 200); ctx.fillStyle = '#f8fafc'; ctx.beginPath(); ctx.arc(0, 0, 70, 0, 7); ctx.fill();
    ctx.strokeStyle = '#0f172a'; ctx.lineWidth = 6; ctx.stroke(); ctx.rotate(Math.floor(t) * Math.PI / 30);
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -55); ctx.stroke(); ctx.restore();
    suelo(W, H, piso, '#475569', '#1e293b', 'rgba(15,23,42,.35)');
    // Planta.
    ctx.fillStyle = '#78350f'; ctx.fillRect(900, piso - 150, 110, 120);
    ctx.fillStyle = '#16a34a';
    for (let i = 0; i < 7; i++) { ctx.save(); ctx.translate(955, piso - 150); ctx.rotate(-1.2 + i * .4 + Math.sin(t + i) * .05); ctx.beginPath(); ctx.ellipse(0, -90, 24, 90, 0, 0, 7); ctx.fill(); ctx.restore(); }
  };

  E.ruina = (t, mood, W, H, piso) => {
    ctx.fillStyle = grad(0, piso, [[0, '#262626'], [1, '#141414']]); ctx.fillRect(0, 0, W, piso);
    ctx.strokeStyle = 'rgba(0,0,0,.6)'; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(150, 400); ctx.lineTo(220, 520); ctx.lineTo(190, 640); ctx.lineTo(260, 760); ctx.moveTo(850, 300); ctx.lineTo(800, 420); ctx.lineTo(860, 520); ctx.stroke();
    // Bombilla colgante que oscila y parpadea.
    const ang = Math.sin(t * 1.7) * .25, bx = W / 2 + Math.sin(ang) * 520, by = Math.cos(ang) * 520;
    ctx.strokeStyle = '#000'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(W / 2, 0); ctx.lineTo(bx, by); ctx.stroke();
    const on = Math.sin(t * 31) > -.7 ? 1 : .2;
    ctx.save(); ctx.globalAlpha = on;
    ctx.fillStyle = 'rgba(254,240,138,.10)'; ctx.beginPath(); ctx.moveTo(bx - 20, by); ctx.lineTo(bx + 20, by); ctx.lineTo(bx + 520, piso + 300); ctx.lineTo(bx - 520, piso + 300); ctx.fill();
    brillo(bx, by + 20, 200, 'rgba(254,240,138,.5)');
    ctx.fillStyle = '#fef08a'; ctx.beginPath(); ctx.arc(bx, by + 20, 22, 0, 7); ctx.fill();
    ctx.restore();
    suelo(W, H, piso, '#3f3f46', '#18181b', 'rgba(0,0,0,.3)');
    // Cajas de mudanza y cinta de embargo.
    [[60, 0], [180, 1], [880, 0]].forEach(([x, k]) => { ctx.fillStyle = '#a16207'; ctx.fillRect(x, piso - 140 - k * 120, 160, 120); ctx.fillStyle = '#854d0e'; ctx.fillRect(x + 70, piso - 140 - k * 120, 20, 120); });
    ctx.save(); ctx.translate(W / 2, 330); ctx.rotate(-.18); ctx.fillStyle = '#facc15'; ctx.fillRect(-700, -40, 1400, 80);
    ctx.fillStyle = '#000'; ctx.font = '900 52px Inter, sans-serif'; ctx.textAlign = 'center';
    const emb = (window.TEXTOS_VIDEO || {}).embargo || 'EMBARGADO'; ctx.fillText(`${emb}  ·  ${emb}  ·  ${emb}`, 0, 18); ctx.restore();
  };

  E.banco = (t, mood, W, H, piso) => {
    ctx.fillStyle = grad(0, piso, [[0, '#1c1917'], [1, '#0c0a09']]); ctx.fillRect(0, 0, W, piso);
    // Columnas de mármol.
    [40, 880].forEach((x) => { ctx.fillStyle = '#d6d3d1'; ctx.fillRect(x, 150, 160, piso - 190); ctx.fillStyle = 'rgba(0,0,0,.12)'; for (let i = 0; i < 4; i++) ctx.fillRect(x + 20 + i * 36, 170, 12, piso - 230); ctx.fillStyle = '#a8a29e'; ctx.fillRect(x - 20, 130, 200, 40); });
    // Puerta de bóveda redonda con volante que gira.
    ctx.save(); ctx.translate(W / 2, 700);
    brillo(0, 0, 520, mood === 'crash' ? 'rgba(239,68,68,.25)' : 'rgba(250,204,21,.35)');
    ctx.fillStyle = '#57534e'; ctx.beginPath(); ctx.arc(0, 0, 330, 0, 7); ctx.fill();
    ctx.fillStyle = '#78716c'; ctx.beginPath(); ctx.arc(0, 0, 280, 0, 7); ctx.fill();
    for (let i = 0; i < 16; i++) { ctx.fillStyle = '#d6d3d1'; ctx.beginPath(); ctx.arc(Math.cos(i * Math.PI / 8) * 305, Math.sin(i * Math.PI / 8) * 305, 10, 0, 7); ctx.fill(); }
    ctx.rotate(t * (mood === 'crash' ? -2 : .8)); ctx.strokeStyle = '#e7e5e4'; ctx.lineWidth = 22;
    for (let i = 0; i < 3; i++) { ctx.rotate(Math.PI / 3); ctx.beginPath(); ctx.moveTo(-150, 0); ctx.lineTo(150, 0); ctx.stroke(); }
    ctx.fillStyle = '#a8a29e'; ctx.beginPath(); ctx.arc(0, 0, 50, 0, 7); ctx.fill();
    ctx.restore();
    suelo(W, H, piso, '#e7e5e4', '#78716c', 'rgba(0,0,0,.2)');
    // Pilas de lingotes.
    [[90, 4], [830, 3]].forEach(([x, n]) => {
      for (let i = 0; i < n; i++) for (let j = 0; j < n - i; j++) {
        ctx.fillStyle = mood === 'crash' ? '#78716c' : '#eab308';
        ctx.beginPath(); const bx = x + j * 50 + i * 25, by = piso + 120 - i * 34;
        ctx.moveTo(bx, by); ctx.lineTo(bx + 46, by); ctx.lineTo(bx + 38, by - 30); ctx.lineTo(bx + 8, by - 30); ctx.fill();
      }
    });
  };

  E.yate = (t, mood, W, H, piso) => {
    // Atardecer en el mar.
    ctx.fillStyle = grad(0, piso - 250, [[0, '#7c2d12'], [.5, '#f97316'], [1, '#fde68a']]); ctx.fillRect(0, 0, W, piso - 250);
    brillo(W / 2, piso - 300, 260, 'rgba(254,243,199,.9)');
    ctx.fillStyle = '#fef3c7'; ctx.beginPath(); ctx.arc(W / 2, piso - 300, 110, 0, 7); ctx.fill();
    ctx.fillStyle = grad(piso - 300, piso, [[0, '#0e7490'], [1, '#164e63']]); ctx.fillRect(0, piso - 300, W, 300);
    ctx.strokeStyle = 'rgba(254,243,199,.6)'; ctx.lineWidth = 5;
    for (let k = 0; k < 7; k++) {
      const y = piso - 280 + k * 40; ctx.beginPath();
      for (let x = 0; x <= W; x += 30) { const yy = y + Math.sin(x * .02 + t * 3 + k) * 6; x ? ctx.lineTo(x, yy) : ctx.moveTo(x, yy); }
      ctx.stroke();
    }
    // Cubierta de madera y barandilla.
    ctx.fillStyle = grad(piso - 40, H, [[0, '#b45309'], [1, '#78350f']]); ctx.fillRect(0, piso - 40, W, H - piso + 40);
    ctx.strokeStyle = 'rgba(69,26,3,.5)'; ctx.lineWidth = 4;
    for (let i = -8; i <= 8; i++) { ctx.beginPath(); ctx.moveTo(W / 2 + i * 70, piso - 40); ctx.lineTo(W / 2 + i * 400, H); ctx.stroke(); }
    ctx.strokeStyle = '#f8fafc'; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(0, piso - 160); ctx.lineTo(W, piso - 160); ctx.stroke();
    for (let x = 30; x < W; x += 110) { ctx.beginPath(); ctx.moveTo(x, piso - 160); ctx.lineTo(x, piso - 40); ctx.stroke(); }
    // Gaviotas.
    ctx.strokeStyle = '#1f2937'; ctx.lineWidth = 5;
    for (let i = 0; i < 4; i++) { const x = (i * 300 + t * 80) % (W + 200) - 100, y = 300 + i * 70 + Math.sin(t * 2 + i) * 20; ctx.beginPath(); ctx.moveTo(x - 30, y); ctx.quadraticCurveTo(x - 15, y - 18, x, y); ctx.quadraticCurveTo(x + 15, y - 18, x + 30, y); ctx.stroke(); }
    // Balanceo del barco.
    if (mood === 'crash') { ctx.fillStyle = 'rgba(15,23,42,.35)'; ctx.fillRect(0, 0, W, H); }
  };

  E.casino = (t, mood, W, H, piso) => {
    ctx.fillStyle = grad(0, piso, [[0, '#14001f'], [1, '#2e0636']]); ctx.fillRect(0, 0, W, piso);
    // Neones.
    const on = mood === 'crash' ? (Math.sin(t * 19) > 0 ? 1 : .2) : 1;
    ctx.save(); ctx.globalAlpha = on; ctx.textAlign = 'center';
    ctx.shadowBlur = 45; ctx.shadowColor = '#facc15'; ctx.fillStyle = '#fde047'; ctx.font = '900 130px Cinzel, serif'; ctx.fillText('CASINO', W / 2, 250);
    ctx.shadowColor = '#22d3ee'; ctx.fillStyle = '#a5f3fc'; ctx.font = '900 70px Inter, sans-serif'; ctx.fillText('★ 7 7 7 ★', W / 2, 360);
    ctx.restore();
    // Bombillas alrededor del letrero.
    for (let i = 0; i < 22; i++) { ctx.fillStyle = (i + Math.floor(t * 8)) % 2 ? '#fde047' : '#78350f'; ctx.beginPath(); ctx.arc(110 + i * 41, 120, 10, 0, 7); ctx.fill(); ctx.beginPath(); ctx.arc(110 + i * 41, 400, 10, 0, 7); ctx.fill(); }
    // Ruleta gigante girando.
    ctx.save(); ctx.translate(W / 2, 780); ctx.rotate(t * (mood === 'crash' ? .6 : 2.4));
    ctx.fillStyle = '#78350f'; ctx.beginPath(); ctx.arc(0, 0, 300, 0, 7); ctx.fill();
    for (let i = 0; i < 24; i++) { ctx.fillStyle = i === 0 ? '#16a34a' : i % 2 ? '#dc2626' : '#111827'; ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, 270, i * Math.PI / 12, (i + 1) * Math.PI / 12); ctx.fill(); }
    ctx.fillStyle = '#d4a017'; ctx.beginPath(); ctx.arc(0, 0, 90, 0, 7); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(200, 0, 16, 0, 7); ctx.fill();
    ctx.restore();
    // Mesa de paño verde con fichas.
    ctx.fillStyle = '#065f46'; ctx.fillRect(0, piso - 40, W, H - piso + 40);
    ctx.strokeStyle = '#d4a017'; ctx.lineWidth = 8; ctx.strokeRect(30, piso, W - 60, H - piso - 30);
    const fichas = ['#dc2626', '#1d4ed8', '#111827', '#f8fafc', '#16a34a'];
    [[120, 6], [260, 4], [820, 7], [940, 3]].forEach(([x, n], k) => { for (let i = 0; i < n; i++) { ctx.fillStyle = fichas[(k + i) % 5]; ctx.beginPath(); ctx.ellipse(x, piso + 260 - i * 16, 55, 20, 0, 0, 7); ctx.fill(); ctx.strokeStyle = 'rgba(255,255,255,.6)'; ctx.lineWidth = 3; ctx.stroke(); } });
  };

  E.aeropuerto = (t, mood, W, H, piso) => {
    ctx.fillStyle = grad(0, piso, [[0, '#38bdf8'], [1, '#e0f2fe']]); ctx.fillRect(0, 0, W, piso);
    // Nubes que pasan.
    ctx.fillStyle = 'rgba(255,255,255,.9)';
    for (let i = 0; i < 4; i++) { const x = (i * 330 + t * 40) % (W + 400) - 200, y = 200 + i * 110; [0, 60, 120].forEach((d, j) => { ctx.beginPath(); ctx.arc(x + d, y - (j === 1 ? 30 : 0), 60, 0, 7); ctx.fill(); }); }
    // Torre de control.
    ctx.fillStyle = '#64748b'; ctx.fillRect(80, piso - 700, 70, 660); ctx.fillStyle = '#334155'; ctx.fillRect(40, piso - 780, 150, 90);
    ctx.fillStyle = '#7dd3fc'; ctx.fillRect(55, piso - 765, 120, 45);
    // Pista.
    ctx.fillStyle = '#334155'; ctx.fillRect(0, piso - 40, W, H - piso + 40);
    ctx.fillStyle = '#f8fafc';
    for (let k = 0; k < 8; k++) { const p = (k / 8 + t * .4) % 1, y = piso - 40 + p * p * (H - piso + 40); ctx.fillRect(W / 2 - 8 - p * 30, y, 16 + p * 60, 10 + p * 70); }
    // Jet privado.
    ctx.save(); ctx.translate(680, piso - 330 + Math.sin(t * 2) * 6); ctx.scale(1.25, 1.25);
    ctx.fillStyle = '#f8fafc'; rr(-260, -40, 520, 80, 40); ctx.fill();
    ctx.beginPath(); ctx.moveTo(200, -30); ctx.lineTo(300, -150); ctx.lineTo(330, -150); ctx.lineTo(280, -30); ctx.fill();
    ctx.fillStyle = '#e2e8f0'; ctx.beginPath(); ctx.moveTo(-40, 20); ctx.lineTo(120, 20); ctx.lineTo(40, 120); ctx.lineTo(-10, 120); ctx.fill();
    ctx.fillStyle = mood === 'crash' ? '#dc2626' : '#d4a017'; ctx.fillRect(-250, 5, 500, 10);
    ctx.fillStyle = '#0f172a'; for (let i = 0; i < 6; i++) { rr(-180 + i * 55, -22, 30, 22, 8); ctx.fill(); }
    ctx.beginPath(); ctx.moveTo(-260, -10); ctx.quadraticCurveTo(-245, -38, -215, -35); ctx.lineTo(-215, -10); ctx.fill();
    ctx.restore();
    if (mood === 'crash') { ctx.fillStyle = 'rgba(30,41,59,.45)'; ctx.fillRect(0, 0, W, H); }
  };

  E.lounge = (t, mood, W, H, piso) => {
    // Salón privado en penumbra: paneles de madera, lámparas cálidas y humo.
    ctx.fillStyle = grad(0, piso, [[0, '#120c08'], [1, '#1f140c']]); ctx.fillRect(0, 0, W, piso);
    for (let x = 0; x < W; x += 135) { ctx.fillStyle = x % 270 ? '#1a110a' : '#21160d'; ctx.fillRect(x, 120, 128, piso - 160); ctx.strokeStyle = 'rgba(201,162,75,.25)'; ctx.lineWidth = 2; ctx.strokeRect(x + 14, 160, 100, piso - 260); }
    // Barra con botellas al fondo.
    ctx.fillStyle = '#2b1d12'; ctx.fillRect(0, piso - 380, W, 60);
    for (let i = 0; i < 14; i++) { const x = 40 + i * 74, h = 90 + rnd(i * 3) * 50; ctx.fillStyle = ['#7c2d12', '#14532d', '#78350f', '#1e3a8a'][i % 4]; rr(x, piso - 380 - h, 34, h, 8); ctx.fill(); brillo(x + 17, piso - 380 - h * .6, 26, 'rgba(253,230,138,.25)'); }
    // Lámparas colgantes que parpadean levemente.
    [220, 540, 860].forEach((x, i) => {
      const on = .75 + .25 * Math.sin(t * 2.3 + i * 2) * (mood === 'crash' ? 2 : .4);
      ctx.strokeStyle = '#0a0705'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 300); ctx.stroke();
      ctx.save(); ctx.globalAlpha = Math.max(.2, on);
      ctx.fillStyle = 'rgba(253,224,150,.07)'; ctx.beginPath(); ctx.moveTo(x - 40, 340); ctx.lineTo(x + 40, 340); ctx.lineTo(x + 300, piso + 200); ctx.lineTo(x - 300, piso + 200); ctx.fill();
      brillo(x, 330, 170, 'rgba(253,224,150,.45)'); ctx.restore();
      ctx.fillStyle = '#C9A24B'; ctx.beginPath(); ctx.moveTo(x - 55, 345); ctx.lineTo(x + 55, 345); ctx.lineTo(x + 30, 295); ctx.lineTo(x - 30, 295); ctx.fill();
    });
    suelo(W, H, piso, '#2a1a10', '#0c0805', 'rgba(201,162,75,.12)');
    // Mesas con copas en primer término.
    [[140, piso + 230], [940, piso + 260]].forEach(([x, y]) => {
      ctx.fillStyle = '#0d0906'; ctx.beginPath(); ctx.ellipse(x, y, 150, 38, 0, 0, 7); ctx.fill();
      ctx.fillStyle = '#C9A24B'; ctx.fillRect(x - 6, y, 12, 120);
      ctx.fillStyle = 'rgba(253,230,138,.6)'; ctx.beginPath(); ctx.moveTo(x - 50, y - 70); ctx.lineTo(x - 26, y - 70); ctx.lineTo(x - 34, y - 36); ctx.lineTo(x - 42, y - 36); ctx.fill();
    });
    // Humo tenue que sube.
    for (let i = 0; i < 5; i++) {
      const x = W * (.15 + i * .18) + Math.sin(t * .4 + i) * 40, y = H * .5 - ((t * 25 + i * 160) % (H * .45));
      const g = ctx.createRadialGradient(x, y, 10, x, y, 190); g.addColorStop(0, 'rgba(200,190,180,.07)'); g.addColorStop(1, 'transparent');
      ctx.fillStyle = g; ctx.fillRect(x - 190, y - 190, 380, 380);
    }
  };

  window.ESCENARIOS = E;
})();
true;
