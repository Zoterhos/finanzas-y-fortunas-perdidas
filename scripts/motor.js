// Motor de video para redes. Se inyecta en el HTML del elenco y usa solo su
// función drawCharacter (los personajes), nunca las fichas, textos ni colores
// de la hoja de diseño. Python le pasa una línea de tiempo y pide cuadros con
// __cuadro(t).
(() => {
  let W = 1080, H = 1920, TL = null;

  // El saldo que lleva cada personaje sobre la cabeza lo marca la historia:
  // copiamos drawCharacter cambiando solo el color de esa etiqueta.
  const fuente = drawCharacter.toString()
    .replace("ctx.strokeStyle=char.accent;ctx.lineWidth=2;drawRoundedRect(-72", "ctx.strokeStyle=(char.tickerColor||char.accent);ctx.lineWidth=2;drawRoundedRect(-72")
    .replace("ctx.fillStyle=char.accent;ctx.font='bold 12px", "ctx.fillStyle=(char.tickerColor||char.accent);ctx.font='bold 12px");
  window.drawCharacter = eval('(' + fuente + ')');
  const ORIGINAL = CAST.map((c) => c.ticker);
  const dinero = (v) => (v < 0 ? '-' : '') + '$' + Math.round(Math.abs(v)).toLocaleString('en-US');

  window.__configurar = (tl) => {
    TL = tl; W = tl.ancho; H = tl.alto;
    canvas.width = W; canvas.height = H;
  };

  const ease = (x) => 1 - Math.pow(1 - Math.min(Math.max(x, 0), 1), 3);
  const easeBack = (x) => { x = Math.min(Math.max(x, 0), 1); const c = 1.9; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  const rnd = (s) => { const x = Math.sin(s * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const PALETA = {
    win:     { a: '#1c1402', b: '#050403', luz: '234,179,8',  linea: '34,197,94' },
    crash:   { a: '#2b0404', b: '#070101', luz: '239,68,68',  linea: '239,68,68' },
    neutral: { a: '#0b1322', b: '#03050a', luz: '96,165,250', linea: '148,163,184' },
  };

  function fondo(mood, t, semilla, lugar) {
    const p = PALETA[mood] || PALETA.neutral;
    if (lugar && window.ESCENARIOS[lugar]) {
      window.ESCENARIOS[lugar](t, mood, W, H, H * .76);
      atmosfera(mood, t);
      return;
    }
    const g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, p.a); g.addColorStop(1, p.b);
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);

    // Rayos giratorios (euforia) o pulso de alarma (pánico).
    ctx.save(); ctx.translate(W / 2, H * 0.42);
    if (mood === 'win') {
      ctx.rotate(t * 0.25);
      for (let i = 0; i < 18; i++) {
        ctx.rotate(Math.PI * 2 / 18);
        ctx.fillStyle = `rgba(${p.luz},${i % 2 ? .09 : .035})`;
        ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-170, -2200); ctx.lineTo(170, -2200); ctx.closePath(); ctx.fill();
      }
    }
    const pulso = mood === 'crash' ? .35 + .25 * Math.sin(t * 9) : .25;
    const r = ctx.createRadialGradient(0, 0, 50, 0, 0, H * .7);
    r.addColorStop(0, `rgba(${p.luz},${pulso})`); r.addColorStop(1, 'transparent');
    ctx.fillStyle = r; ctx.fillRect(-W, -H, W * 2, H * 2);
    ctx.restore();

    // Gráfica de bolsa que se dibuja en vivo: sube en euforia, se desploma en pánico.
    const tendencia = mood === 'win' ? -1 : mood === 'crash' ? 1.4 : 0;
    const prog = Math.min(1, ((t % 3.2) / 2.4));
    ctx.save(); ctx.lineWidth = 9; ctx.lineJoin = 'round';
    ctx.strokeStyle = `rgba(${p.linea},.55)`; ctx.shadowColor = `rgba(${p.linea},.8)`; ctx.shadowBlur = 25;
    ctx.beginPath();
    const pasos = 26;
    for (let i = 0; i <= pasos * prog; i++) {
      const x = -40 + i * (W + 80) / pasos;
      const y = H * .55 + tendencia * (i / pasos - .5) * H * .35 + (rnd(semilla + i) - .5) * 140;
      i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    }
    ctx.stroke(); ctx.restore();

    atmosfera(mood, t, true);
  }

  // Encima del escenario: billetes en euforia, flechas rojas y tinte en pánico.
  function atmosfera(mood, t, generico) {
    const p = PALETA[mood] || PALETA.neutral;
    if (!generico) {
      if (mood === 'crash') { ctx.fillStyle = 'rgba(127,29,29,.28)'; ctx.fillRect(0, 0, W, H); }
      if (mood === 'win') { const r = ctx.createRadialGradient(W / 2, H * .45, 50, W / 2, H * .45, H * .6); r.addColorStop(0, 'rgba(250,204,21,.18)'); r.addColorStop(1, 'transparent'); ctx.fillStyle = r; ctx.fillRect(0, 0, W, H); }
      if (mood === 'neutral') return;
    }
    const n = mood === 'neutral' ? 10 : generico ? 26 : 14;
    for (let i = 0; i < n; i++) {
      const vel = 260 + rnd(i * 3.1) * 520;
      const x = rnd(i * 7.7) * W;
      const y = ((rnd(i * 1.3) * (H + 300) + t * vel) % (H + 300)) - 150;
      ctx.save(); ctx.translate(x, y); ctx.rotate(t * (rnd(i) - .5) * 4 + i);
      const esc = .7 + rnd(i * 5.5) * .9;
      ctx.scale(esc, esc);
      if (mood === 'crash') {
        ctx.fillStyle = 'rgba(239,68,68,.55)';
        ctx.beginPath(); ctx.moveTo(-18, -30); ctx.lineTo(18, -30); ctx.lineTo(18, 5); ctx.lineTo(34, 5); ctx.lineTo(0, 40); ctx.lineTo(-34, 5); ctx.lineTo(-18, 5); ctx.closePath(); ctx.fill();
      } else {
        ctx.fillStyle = mood === 'win' ? 'rgba(34,197,94,.75)' : 'rgba(148,163,184,.25)';
        ctx.fillRect(-46, -22, 92, 44);
        ctx.fillStyle = 'rgba(5,46,22,.8)'; ctx.font = '900 30px Inter, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText('$', 0, 2);
      }
      ctx.restore();
    }
  }

  // Dónde va cada personaje según el tipo de plano.
  function colocar(plano) {
    const cs = plano.personajes;
    if (plano.tipo === 'primer') {
      const c = cs[plano.foco % cs.length];
      return [{ c, x: W / 2, y: H * .37 + 340 * 3.1, s: 3.1 }];
    }
    if (plano.tipo === 'medio') {
      const c = cs[plano.foco % cs.length];
      return [{ c, x: W / 2, y: H * .80, s: 2.15 }];
    }
    const n = cs.length, s = n === 1 ? 2.3 : n === 2 ? 2.15 : n === 3 ? 1.55 : 1.0;
    const margen = n === 2 ? W * .27 : W / (n + 1);
    return cs.map((c, i) => ({ c, x: n === 1 ? W / 2 : margen + i * (W - 2 * margen) / (n - 1), y: H * .76, s }));
  }

  function personajes(plano, t, local) {
    const dur = plano.fin - plano.inicio, k = ease(local / dur);
    let zoom = 1, dx = 0, dy = 0;
    if (plano.mov === 'acercar') zoom = 1 + .14 * k;
    if (plano.mov === 'alejar') zoom = 1.16 - .14 * k;
    if (plano.mov === 'izquierda') { dx = 70 - 140 * k; zoom = 1.06; }
    if (plano.mov === 'derecha') { dx = -70 + 140 * k; zoom = 1.06; }
    if (plano.mov === 'subir') { dy = 60 - 120 * k; zoom = 1.05; }
    // Entrada con golpe de zoom.
    if (plano.entrada === 'golpe') zoom *= 1 + .35 * (1 - ease(local / .28));
    // El escenario se mueve la mitad que los personajes: da profundidad.
    ctx.save();
    const zf = 1 + (zoom - 1) * .5;
    ctx.translate(W / 2 + dx * .4, H / 2 + dy * .4); ctx.scale(zf, zf); ctx.translate(-W / 2, -H / 2);
    fondo(plano.mood, t, plano.semilla, plano.lugar);
    ctx.restore();

    ctx.save();
    ctx.translate(W / 2 + dx, H / 2 + dy); ctx.scale(zoom, zoom); ctx.translate(-W / 2, -H / 2);
    const desdeEscena = t - plano.escena_inicio;
    const lista = colocar(plano);
    lista.forEach(({ c, x, y, s }, i) => {
      currentMood = c.mood;
      const ch = CAST[Number(c.id)];
      if (c.saldo != null) {
        // La cifra corre del saldo anterior al nuevo al empezar la escena.
        const v = c.antes + (c.saldo - c.antes) * ease(desdeEscena / 1.2);
        ch.ticker = dinero(v);
        ch.tickerColor = v < 0 ? '#ef4444' : c.saldo > c.antes ? '#22c55e' : c.saldo < c.antes ? '#f97316' : null;
      } else { ch.ticker = ORIGINAL[Number(c.id)]; ch.tickerColor = null; }
      // Al empezar la escena entran caminando desde los lados.
      const k = ease(desdeEscena / .7);
      const lado = lista.length === 1 ? (plano.dir > 0 ? 1 : -1) : (i < lista.length / 2 ? -1 : 1);
      let px = x + (1 - k) * lado * W * .75, py = y;
      if (k < 1) py -= Math.abs(Math.sin(desdeEscena * 14)) * 28 * s;
      // Se pasean un poco por el escenario.
      if (plano.tipo === 'grupo') px += Math.sin(t * .9 + i * 2) * 35;
      drawCharacter(ch, px, py, s, true);
    });
    ctx.restore();
  }

  function sello(st, t) {
    const local = t - st.inicio;
    if (local < 0 || t > st.fin) return;
    const k = easeBack(local / .22), alfa = Math.min(1, (st.fin - t) / .2);
    ctx.save(); ctx.globalAlpha = alfa;
    ctx.translate(W / 2, H * .2); ctx.rotate(-.12); ctx.scale(2.4 - 1.4 * k, 2.4 - 1.4 * k);
    ctx.font = '900 120px Inter, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const ancho = ctx.measureText(st.texto).width + 80;
    ctx.lineWidth = 14; ctx.strokeStyle = st.color; ctx.strokeRect(-ancho / 2, -85, ancho, 170);
    ctx.fillStyle = st.color; ctx.fillText(st.texto, 0, 6);
    ctx.restore();
  }

  function subtitulo(g, t) {
    if (t < g.inicio || t > g.fin) return;
    const tam = 104, y0 = H * .85;
    ctx.save(); ctx.font = `900 ${tam}px Inter, sans-serif`; ctx.textBaseline = 'middle';
    // Reparte las palabras en líneas que quepan.
    const lineas = [[]]; let ancho = 0; const max = W - 120, esp = tam * .4;
    for (const w of g.palabras) {
      const a = ctx.measureText(w.w).width;
      if (ancho + a > max && lineas[lineas.length - 1].length) { lineas.push([]); ancho = 0; }
      lineas[lineas.length - 1].push({ ...w, a }); ancho += a + esp;
    }
    const entrada = easeBack((t - g.inicio) / .16);
    lineas.forEach((ln, i) => {
      const total = ln.reduce((s, w) => s + w.a, 0) + esp * (ln.length - 1);
      let x = W / 2 - total / 2;
      const y = y0 + (i - (lineas.length - 1) / 2) * tam * 1.08;
      for (const w of ln) {
        const activa = t >= w.inicio && t < w.fin + .05;
        const pop = activa ? 1 + .08 * (1 - ease((t - w.inicio) / .18)) : 1;
        const color = activa ? '#facc15' : w.clave ? w.clave : '#ffffff';
        ctx.save(); ctx.translate(x + w.a / 2, y); ctx.scale(pop * entrada, pop * entrada);
        ctx.lineWidth = 16; ctx.strokeStyle = '#000'; ctx.lineJoin = 'round'; ctx.textAlign = 'center';
        ctx.strokeText(w.w, 0, 0); ctx.fillStyle = color; ctx.fillText(w.w, 0, 0);
        ctx.restore();
        x += w.a + esp;
      }
    });
    ctx.restore();
  }

  window.__cuadro = (t) => {
    const plano = TL.planos.find((p) => t >= p.inicio && t < p.fin) || TL.planos[TL.planos.length - 1];
    const local = t - plano.inicio;
    time = t * 0.96;  // reloj de las animaciones del dibujo original

    ctx.save();
    if (plano.mood === 'crash') ctx.translate(Math.sin(t * 53) * 12, Math.cos(t * 47) * 9);
    // Barrido: el plano entra deslizándose con estelas.
    if (plano.entrada === 'barrido') ctx.translate((1 - ease(local / .25)) * W * plano.dir, 0);
    personajes(plano, t, local);
    ctx.restore();

    if (plano.entrada === 'barrido' && local < .25) {
      ctx.save(); ctx.globalAlpha = .5 * (1 - local / .25);
      for (let i = 0; i < 14; i++) { ctx.fillStyle = 'rgba(255,255,255,.6)'; ctx.fillRect(0, rnd(i + plano.semilla) * H, W, 4 + rnd(i * 2) * 18); }
      ctx.restore();
    }
    if (plano.entrada === 'flash' && local < .22) {
      ctx.fillStyle = `rgba(255,255,255,${.9 * (1 - local / .22)})`; ctx.fillRect(0, 0, W, H);
    }

    // Viñeta y grano para el acabado cinematográfico.
    const v = ctx.createRadialGradient(W / 2, H / 2, W * .45, W / 2, H / 2, H * .75);
    v.addColorStop(0, 'transparent'); v.addColorStop(1, 'rgba(0,0,0,.75)');
    ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
    ctx.save(); ctx.globalAlpha = .3; ctx.fillStyle = ctx.createPattern(grainCanvas, 'repeat'); ctx.fillRect(0, 0, W, H); ctx.restore();
    if (plano.mood === 'crash' && Math.sin(t * 9) > .6) { ctx.fillStyle = 'rgba(220,38,38,.12)'; ctx.fillRect(0, 0, W, H); }

    for (const st of TL.sellos) sello(st, t);
    for (const g of TL.subtitulos) subtitulo(g, t);
  };
})();
true;
