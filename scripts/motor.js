// Motor de video para redes. Se inyecta en el HTML del elenco y usa solo su
// función drawCharacter (los personajes), nunca las fichas, textos ni colores
// de la hoja de diseño. Python le pasa una línea de tiempo y pide cuadros con
// __cuadro(t).
(() => {
  let W = 1080, H = 1920, TL = null;

  // El saldo que lleva cada personaje sobre la cabeza lo marca la historia:
  // copiamos drawCharacter cambiando solo el color de esa etiqueta.
  let fuente = drawCharacter.toString()
    .replace("ctx.strokeStyle=char.accent;ctx.lineWidth=2;drawRoundedRect(-72", "ctx.strokeStyle=(char.tickerColor||char.accent);ctx.lineWidth=2;drawRoundedRect(-72")
    .replace("ctx.fillStyle=char.accent;ctx.font='bold 12px", "ctx.fillStyle=(char.tickerColor||char.accent);ctx.font='bold 12px");
  // Rostros: la cabeza y el pelo los dibuja rostros.js (ver ahí el porqué).
  const PARCHES = [
    ["ctx.fillStyle=char.skin;drawRoundedRect(-14,-314,28,30,8);ctx.fill();drawRoundedRect(-36,-388,72,82,24);ctx.fill();", "__cabeza(char);"],
    [/if\(char\.id===2\)\{ctx\.fillStyle='rgba\(15,23,42,\.42\)'[\s\S]*?ctx\.closePath\(\);ctx\.fill\(\);\}/, ""],
    ["ctx.fillStyle='rgba(0,0,0,.18)';ctx.beginPath();ctx.moveTo(4,-388);ctx.lineTo(36,-388);ctx.lineTo(36,-306);ctx.lineTo(4,-306);ctx.closePath();ctx.fill();", ""],
    [/ctx\.fillStyle=char\.hair;if\(char\.hairStyle==='slick'\)[\s\S]*?(?=const eyeY)/, "__pelo(char);\n"],
  ];
  if (window.__cabeza) for (const [a, b] of PARCHES) {
    const antes = fuente;
    fuente = fuente.replace(a, b);
    if (fuente === antes) throw new Error('No se pudo mejorar el rostro: el dibujo del elenco cambió (' + String(a).slice(0, 40) + ')');
  }
  window.drawCharacter = eval('(' + fuente + ')');
  const ORIGINAL = CAST.map((c) => c.ticker);
  const dinero = (v) => (v < 0 ? '-' : '') + '$' + Math.round(Math.abs(v)).toLocaleString('en-US');

  window.__configurar = (tl) => {
    // Traduce las etiquetas originales del elenco (p. ej. "+14.8% ANUAL").
    const et = (tl.textos || {}).etiquetas || {};
    CAST.forEach((c, i) => { let x = ORIGINAL[i]; for (const [a, b] of Object.entries(et)) x = x.replace(a, b); ORIGINAL[i] = x; });
    TL = tl; W = tl.ancho; H = tl.alto; window.TEXTOS_VIDEO = tl.textos;
    canvas.width = W; canvas.height = H;
  };

  const rr = (x, y, w, h, r) => drawRoundedRect(x, y, w, h, r);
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
    // Haz de luz con polvo flotando: micro-movimiento constante en todas las escenas.
    ctx.save();
    const haz = ctx.createLinearGradient(W * .2, 0, W * .65, H);
    haz.addColorStop(0, 'rgba(255,236,200,.10)'); haz.addColorStop(1, 'rgba(255,236,200,0)');
    ctx.fillStyle = haz; ctx.beginPath(); ctx.moveTo(W * .15, 0); ctx.lineTo(W * .45, 0); ctx.lineTo(W * .9, H); ctx.lineTo(W * .35, H); ctx.fill();
    for (let i = 0; i < 46; i++) {
      const x = W * .2 + rnd(i * 9.1) * W * .6 + Math.sin(t * .4 + i) * 30;
      const y = (rnd(i * 4.7) * H + t * (8 + rnd(i) * 14)) % H;
      ctx.fillStyle = `rgba(255,240,210,${.25 + .35 * Math.abs(Math.sin(t * 1.3 + i))})`;
      ctx.beginPath(); ctx.arc(x, y, 1.5 + rnd(i * 2.2) * 2.5, 0, 7); ctx.fill();
    }
    ctx.restore();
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

  // Arranque (28-dic, retención): la primera escena va con el personaje más grande y la imagen más clara.
  const arranque = (plano) => plano.escena_inicio < .05;

  // Dónde va cada personaje según el tipo de plano.
  function colocar(plano) {
    const cs = plano.personajes;
    if (arranque(plano) && cs.length === 1 && plano.tipo !== 'primer') return [{ c: cs[0], x: W / 2, y: H * .97, s: 3.1 }];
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

  function personajes(plano, t, local, empuje = 0) {
    const dur = plano.fin - plano.inicio, k = ease(local / dur);
    let zoom = 1, dx = 0, dy = 0;
    if (plano.mov === 'acercar') zoom = 1 + .14 * k;
    if (plano.mov === 'alejar') zoom = 1.16 - .14 * k;
    if (plano.mov === 'izquierda') { dx = 70 - 140 * k; zoom = 1.06; }
    if (plano.mov === 'derecha') { dx = -70 + 140 * k; zoom = 1.06; }
    if (plano.mov === 'subir') { dy = 60 - 120 * k; zoom = 1.05; }
    // Respiración de cámara: nunca queda quieta del todo.
    dx += Math.sin(t * .7 + plano.semilla) * 8; dy += Math.cos(t * .55 + plano.semilla) * 6;
    // El escenario se mueve la mitad que los personajes: da profundidad.
    ctx.save();
    const zf = (1 + (zoom - 1) * .5) * (1 + .12 * empuje);
    ctx.translate(W / 2 + dx * .4, H / 2 + dy * .4); ctx.scale(zf, zf); ctx.translate(-W / 2, -H / 2);
    fondo(plano.mood, t, plano.semilla, plano.lugar);
    if (arranque(plano)) {
      // Aclara solo el escenario; el personaje conserva su contraste.
      ctx.globalCompositeOperation = 'color-dodge'; ctx.fillStyle = 'rgb(105,100,92)'; ctx.fillRect(-W, -H, W * 3, H * 3);
      ctx.globalCompositeOperation = 'source-over';
    }
    ctx.restore();

    ctx.save();
    const zc = zoom * (1 + .32 * empuje);  // en el empuje parallax los personajes llegan más rápido
    ctx.translate(W / 2 + dx, H / 2 + dy + 120 * empuje); ctx.scale(zc, zc); ctx.translate(-W / 2, -H / 2);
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
      // En la primera escena ya están ahí: el cuadro 0 nunca sale vacío.
      const k = arranque(plano) ? 1 : ease(desdeEscena / .7);
      const lado = lista.length === 1 ? (plano.dir > 0 ? 1 : -1) : (i < lista.length / 2 ? -1 : 1);
      let px = x + (1 - k) * lado * W * .75, py = y;
      if (k < 1) py -= Math.abs(Math.sin(desdeEscena * 14)) * 28 * s;
      // Se pasean un poco por el escenario.
      if (plano.tipo === 'grupo') px += Math.sin(t * .9 + i * 2) * 35;
      accion(c.accion, ch, px, py, s, t, local, plano, i);
    });
    ctx.restore();
  }

  // ---- Acciones: lo que hace cada personaje dentro del plano.
  function accion(nombre, ch, px, py, s, t, local, plano, i) {
    const dur = plano.fin - plano.inicio;
    let sy = 1, rot = 0;
    if (nombre === 'camina') { px += (local / dur - .5) * 260 * (plano.dir || 1); py -= Math.abs(Math.sin(t * 9 + i)) * 16 * s; }
    if (nombre === 'salta') py -= Math.abs(Math.sin(t * 5.5 + i)) * 70 * s;
    if (nombre === 'tiembla') px += Math.sin(t * 70 + i) * 6 * s;
    if (nombre === 'abatido') { sy = .86; rot = -.06; }
    ctx.save(); ctx.translate(px, py); ctx.rotate(rot); ctx.scale(1, sy);
    drawCharacter(ch, 0, 0, s, true);
    ctx.restore();
    const cabeza = py - 348 * s * sy + 12 * s;
    if (nombre === 'tira') {
      // Billetes que salen volando de la mano.
      for (let k = 0; k < 9; k++) {
        const f = (t * 1.3 + k / 9) % 1, dir = k % 2 ? 1 : -1;
        const x = px + 64 * s + dir * f * 330 * s, y = py - 230 * s - Math.sin(f * Math.PI) * 260 * s + f * 160 * s;
        ctx.save(); ctx.translate(x, y); ctx.rotate(f * 8 * dir); ctx.globalAlpha = 1 - f * .6;
        ctx.fillStyle = '#22c55e'; ctx.fillRect(-26 * s, -12 * s, 52 * s, 24 * s);
        ctx.fillStyle = '#14532d'; ctx.font = `900 ${18 * s}px Inter`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('$', 0, 1);
        ctx.restore();
      }
    }
    if (nombre === 'llora') {
      ctx.fillStyle = '#60a5fa';
      for (const lado of [-1, 1]) for (let k = 0; k < 4; k++) {
        const f = (t * 1.6 + k / 4 + (lado > 0 ? .12 : 0)) % 1;
        ctx.globalAlpha = 1 - f;
        ctx.beginPath(); ctx.ellipse(px + lado * 17 * s, cabeza + 10 * s + f * 150 * s, 5 * s, 8 * s, 0, 0, 7); ctx.fill();
      }
      ctx.globalAlpha = 1;
    }
    if (nombre === 'suda') {
      ctx.fillStyle = '#bae6fd';
      for (let k = 0; k < 5; k++) {
        const f = (t * 1.8 + k / 5) % 1, lado = k % 2 ? 1 : -1;
        ctx.globalAlpha = 1 - f;
        ctx.beginPath(); ctx.ellipse(px + lado * (45 + f * 50) * s, cabeza - 40 * s + f * 60 * s, 6 * s, 10 * s, lado * .4, 0, 7); ctx.fill();
      }
      ctx.globalAlpha = 1;
    }
    if (nombre === 'abatido') {
      // Nube de lluvia sobre la cabeza.
      const cx = px, cy = cabeza - 190 * s;
      ctx.fillStyle = '#475569';
      [[-50, 0, 45], [0, -25, 55], [50, 0, 45], [0, 15, 50]].forEach(([dx, dy, r]) => { ctx.beginPath(); ctx.arc(cx + dx * s, cy + dy * s, r * s, 0, 7); ctx.fill(); });
      ctx.strokeStyle = '#93c5fd'; ctx.lineWidth = 3 * s;
      for (let k = 0; k < 8; k++) { const f = (t * 2.5 + k / 8) % 1, x = cx + (-70 + k * 20) * s; ctx.beginPath(); ctx.moveTo(x, cy + 40 * s + f * 120 * s); ctx.lineTo(x - 4 * s, cy + 60 * s + f * 120 * s); ctx.stroke(); }
    }
  }

  // ---- Objetos que cuentan la historia, sobre el plano.
  function objeto(ob, t) {
    const local = t - ob.inicio;
    if (local < 0 || t > ob.fin) return;
    const k = easeBack(local / .3), salida = Math.min(1, (ob.fin - t) / .25);
    ctx.save();
    ctx.globalAlpha = salida;
    ctx.translate(W / 2, H * .36 + Math.sin(t * 3) * 10);
    ctx.scale(k, k); ctx.rotate(Math.sin(t * 2) * .03);
    ctx.fillStyle = 'rgba(0,0,0,.45)'; ctx.fillRect(-W, -H, W * 2, H * 2);
    const verde = '#22c55e', rojo = '#ef4444';
    if (ob.tipo === 'movil') {
      rr(-230, -420, 460, 840, 60); ctx.fillStyle = '#0f172a'; ctx.fill(); ctx.lineWidth = 12; ctx.strokeStyle = '#334155'; ctx.stroke();
      rr(-205, -390, 410, 780, 40); ctx.fillStyle = '#f8fafc'; ctx.fill();
      ctx.fillStyle = '#1e3a8a'; ctx.fillRect(-205, -350, 410, 110);
      ctx.fillStyle = '#fff'; ctx.font = '900 44px Inter'; ctx.textAlign = 'center'; ctx.fillText(TL.textos.banco, 0, -280);
      // Notificación que cae.
      const n = ease((local - .25) / .3);
      ctx.save(); ctx.translate(0, -460 + n * 300);
      rr(-190, -60, 380, 130, 24); ctx.fillStyle = 'rgba(255,255,255,.97)'; ctx.fill(); ctx.strokeStyle = '#cbd5e1'; ctx.lineWidth = 3; ctx.stroke();
      ctx.fillStyle = '#0f172a'; ctx.font = '800 28px Inter'; ctx.fillText(ob.titulo || 'NOTIFICACIÓN', 0, -10);
      ctx.fillStyle = ob.valor < 0 ? rojo : verde; ctx.font = '900 38px Inter'; ctx.fillText(ob.valor != null ? (ob.valor < 0 ? '-' : '+') + dinero(Math.abs(ob.valor)) : '', 0, 40);
      ctx.restore();
      ctx.fillStyle = '#64748b'; ctx.font = '700 30px Inter'; ctx.fillText(TL.textos.saldo, 0, 40);
      const saldo = ob.saldo ?? ob.valor ?? 0;
      ctx.fillStyle = saldo < 0 ? rojo : '#0f172a'; ctx.font = '900 64px Inter';
      ctx.fillText(dinero(saldo * ease((local - .4) / .8)), 0, 120);
    } else if (ob.tipo === 'tarjeta') {
      const g = ctx.createLinearGradient(-300, -190, 300, 190); g.addColorStop(0, '#1f2937'); g.addColorStop(1, '#000');
      rr(-300, -190, 600, 380, 30); ctx.fillStyle = g; ctx.fill(); ctx.strokeStyle = '#d4a017'; ctx.lineWidth = 6; ctx.stroke();
      rr(-240, -90, 90, 70, 12); ctx.fillStyle = '#d4a017'; ctx.fill();
      ctx.fillStyle = '#e5e7eb'; ctx.font = '700 44px "JetBrains Mono", monospace'; ctx.textAlign = 'left'; ctx.fillText('**** **** **** 4821', -240, 60);
      ctx.fillStyle = '#d4a017'; ctx.font = '900 34px Cinzel'; ctx.fillText('PLATINUM', -240, 140);
      if (local > .5) {
        const e = easeBack((local - .5) / .2);
        ctx.save(); ctx.rotate(-.2); ctx.scale(2.2 - 1.2 * e, 2.2 - 1.2 * e); ctx.textAlign = 'center';
        ctx.strokeStyle = rojo; ctx.lineWidth = 12; ctx.strokeRect(-280, -70, 560, 140);
        ctx.fillStyle = rojo; ctx.font = '900 96px Inter'; ctx.fillText(ob.titulo || TL.textos.rechazada, 0, 35);
        ctx.restore();
      }
    } else if (ob.tipo === 'billetes') {
      const v = ob.desde + (ob.valor - ob.desde) * ease((local - .2) / (Math.max(ob.fin - ob.inicio, 1) - .6));
      const max = Math.max(Math.abs(ob.desde), Math.abs(ob.valor), 1);
      const fajos = Math.max(0, Math.round(14 * v / max));
      for (let i = 0; i < fajos; i++) {
        ctx.fillStyle = i % 2 ? '#16a34a' : '#22c55e'; ctx.fillRect(-200, 300 - i * 42, 400, 38);
        ctx.fillStyle = '#facc15'; ctx.fillRect(-25, 300 - i * 42, 50, 38);
      }
      ctx.fillStyle = v < 0 ? rojo : '#fff'; ctx.font = '900 92px Inter'; ctx.textAlign = 'center';
      ctx.lineWidth = 14; ctx.strokeStyle = '#000'; ctx.strokeText(dinero(v), 0, -380); ctx.fillText(dinero(v), 0, -380);
    }
    ctx.restore();
  }

  // Gráfico editorial: cifras y conceptos clave en el momento en que se dicen.
  function editorial(ed, t) {
    const local = t - ed.inicio;
    if (local < 0 || t > ed.fin) return;
    const salida = Math.min(1, (ed.fin - t) / .25);
    const y = H * (W < H ? .16 : .2);
    ctx.save(); ctx.globalAlpha = salida; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    // Cifra que corre hasta su valor; el resto se escribe letra a letra.
    let texto = ed.texto;
    const m = /^(-?)\$([\d,]+)$/.exec(texto);
    if (m) {
      const v = Number(m[2].replace(/,/g, '')) * ease(local / .7);
      texto = m[1] + '$' + Math.round(v).toLocaleString('en-US');
    } else {
      texto = texto.slice(0, Math.ceil(texto.length * ease(local / .4)));
    }
    let tam = 118; ctx.font = `900 ${tam}px Cinzel, serif`;
    while (ctx.measureText(ed.texto).width > W - 140 && tam > 50) { tam -= 6; ctx.font = `900 ${tam}px Cinzel, serif`; }
    const ancho = ctx.measureText(ed.texto).width;
    // Filetes dorados que se dibujan.
    const k = ease(local / .5);
    ctx.strokeStyle = 'rgba(201,162,75,.95)'; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(W / 2 - (ancho / 2 + 40) * k, y - tam * .75); ctx.lineTo(W / 2 + (ancho / 2 + 40) * k, y - tam * .75); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(W / 2 - (ancho / 2 + 40) * k, y + tam * .72); ctx.lineTo(W / 2 + (ancho / 2 + 40) * k, y + tam * .72); ctx.stroke();
    ctx.shadowColor = 'rgba(0,0,0,.9)'; ctx.shadowBlur = 30;
    ctx.fillStyle = ed.color || '#F5F0E6'; ctx.fillText(texto, W / 2, y + 4);
    if (ed.sub) {
      ctx.shadowBlur = 0; ctx.font = `700 34px "JetBrains Mono", monospace`; ctx.fillStyle = '#C9A24B';
      ctx.fillText(ed.sub, W / 2, y + tam * .72 + 46);
    }
    ctx.restore();
  }

  function sello(st, t) {
    const local = t - st.inicio;
    if (local < 0 || t > st.fin) return;
    const k = easeBack(local / .22), alfa = Math.min(1, (st.fin - t) / .2);
    ctx.save(); ctx.globalAlpha = alfa;
    ctx.translate(W / 2, H * (st.inicio < 1.5 ? .155 : .2)); ctx.rotate(-.12); ctx.scale(2.4 - 1.4 * k, 2.4 - 1.4 * k);
    ctx.font = '900 120px Inter, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const ancho = ctx.measureText(st.texto).width + 80;
    ctx.fillStyle = 'rgba(7,9,13,.78)'; ctx.fillRect(-ancho / 2, -85, ancho, 170);  // se lee sobre cualquier fondo
    ctx.lineWidth = 14; ctx.strokeStyle = st.color; ctx.strokeRect(-ancho / 2, -85, ancho, 170);
    ctx.fillStyle = st.color; ctx.fillText(st.texto, 0, 6);
    ctx.restore();
  }

  // Subtítulo en pantalla: el bloque del SRT (1 o 2 líneas) con la palabra que
  // suena resaltada. Entra con un pequeño impulso y no parpadea entre bloques.
  function subtitulo(g, t) {
    if (t < g.inicio || t > g.fin) return;
    const y0 = H * (W < H ? .83 : .86), maxAncho = W - 110;
    ctx.save(); ctx.textBaseline = 'middle';
    // Tamaño que hace caber la línea más larga (hasta 42 caracteres).
    let tam = W < H ? 62 : 54;
    const medir = () => g.lineas.map((ln) => ln.reduce((s, w) => s + ctx.measureText(w.w).width, 0) + tam * .28 * (ln.length - 1));
    ctx.font = `800 ${tam}px Inter, sans-serif`;
    let anchos = medir();
    while (Math.max(...anchos) > maxAncho && tam > 36) { tam -= 2; ctx.font = `800 ${tam}px Inter, sans-serif`; anchos = medir(); }
    const esp = tam * .28, alto = tam * 1.24;
    // Entra el bloque entero con un leve impulso (sin deformar los espacios).
    const k = Math.min(1, (t - g.inicio) / .16), escala = .92 + .08 * ease(k);
    ctx.translate(W / 2, y0); ctx.scale(escala, escala); ctx.translate(-W / 2, -y0);
    ctx.globalAlpha = Math.min(1, k * 1.5);
    const placaW = Math.max(...anchos) + 64, placaH = alto * g.lineas.length + 30;
    ctx.save(); ctx.globalAlpha *= .62;
    rr(W / 2 - placaW / 2, y0 - placaH / 2, placaW, placaH, 18); ctx.fillStyle = '#07090d'; ctx.fill();
    ctx.restore();
    g.lineas.forEach((ln, i) => {
      let x = W / 2 - anchos[i] / 2;
      const y = y0 + (i - (g.lineas.length - 1) / 2) * alto;
      for (const w of ln) {
        const a = ctx.measureText(w.w).width;
        const activa = t >= w.inicio && t < w.fin + .08;
        const dicha = t >= w.fin + .08;
        ctx.fillStyle = activa ? '#C9A24B' : w.clave && dicha ? w.clave : dicha ? '#ffffff' : 'rgba(255,255,255,.72)';
        ctx.lineWidth = Math.max(6, tam * .13); ctx.strokeStyle = '#000'; ctx.lineJoin = 'round'; ctx.textAlign = 'left';
        ctx.strokeText(w.w, x, y); ctx.fillText(w.w, x, y);
        x += a + esp;
      }
    });
    ctx.restore();
  }

  // Pregunta fija arriba durante todo el video: "WHO WINS: LOYALTY OR LOGIC?".
  // Lo que va antes de ":" sale en color de marca y el resto en claro.
  // Entra a los 1,5 s: el primer segundo es solo para la imagen (28-dic, retención).
  function preguntaFija(texto, t) {
    const entra = ease((t - 1.5) / .35);
    if (entra <= 0) return;
    const tx = texto.toUpperCase(), corte = tx.indexOf(':') + 1;
    const a = tx.slice(0, corte), b = tx.slice(corte).trim();
    const y = H * .07;
    ctx.save(); ctx.translate(0, -H * .12 * (1 - entra)); ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
    let tam = 60, wa, wb, esp;
    do {
      tam -= 2; ctx.font = `900 ${tam}px Cinzel, serif`;
      wa = a ? ctx.measureText(a).width : 0; wb = ctx.measureText(b).width; esp = a ? tam * .32 : 0;
    } while (wa + esp + wb > W - 150 && tam > 30);
    const ancho = wa + esp + wb, x = W / 2 - ancho / 2;
    rr(x - 36, y - tam * .95, ancho + 72, tam * 1.9, 20);
    ctx.fillStyle = '#07090d'; ctx.globalAlpha = .82; ctx.fill(); ctx.globalAlpha = 1;
    ctx.lineWidth = 4; ctx.strokeStyle = '#C9A24B'; ctx.stroke();
    ctx.fillStyle = '#C9A24B'; ctx.fillText(a, x, y + 3);
    ctx.fillStyle = '#F5F0E6'; ctx.fillText(b, x + wa + esp, y + 3);
    ctx.restore();
  }

  let bufA = null, bufB = null;
  function lienzo() { const c = document.createElement('canvas'); c.width = W; c.height = H; return c; }

  // Un plano completo (escenario, personajes, acabado), sin textos encima.
  function dibujarPlano(plano, t, empuje = 0) {
    const local = t - plano.inicio;
    ctx.save();
    if (plano.mood === 'crash') ctx.translate(Math.sin(t * 53) * 10, Math.cos(t * 47) * 7);
    personajes(plano, t, local, empuje);
    ctx.restore();
    const v = ctx.createRadialGradient(W / 2, H / 2, W * .45, W / 2, H / 2, H * .75);
    v.addColorStop(0, 'transparent'); v.addColorStop(1, arranque(plano) ? 'rgba(0,0,0,.3)' : 'rgba(0,0,0,.75)');
    ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
    ctx.save(); ctx.globalAlpha = .3; ctx.fillStyle = ctx.createPattern(grainCanvas, 'repeat');
    ctx.translate((t * 613) % 256, (t * 331) % 256); ctx.fillRect(-256, -256, W + 512, H + 512); ctx.restore();
    if (plano.mood === 'crash' && Math.sin(t * 9) > .6) { ctx.fillStyle = 'rgba(220,38,38,.12)'; ctx.fillRect(0, 0, W, H); }
  }

  window.__cuadro = (t) => {
    let i = TL.planos.findIndex((p) => t >= p.inicio && t < p.fin);
    if (i < 0) i = TL.planos.length - 1;
    const plano = TL.planos[i], local = t - plano.inicio;
    time = t * 0.96;  // reloj de las animaciones del dibujo original
    const tr = i > 0 ? plano.transicion : null;

    if (tr && local < tr.dur && window.TRANSICIONES[tr.tipo]) {
      // Transición: dibujamos el plano que sale y el que entra, y los mezclamos.
      if (!bufA) { bufA = lienzo(); bufB = lienzo(); }
      const p = local / tr.dur;
      dibujarPlano(TL.planos[i - 1], t);
      bufA.getContext('2d').drawImage(canvas, 0, 0);
      dibujarPlano(plano, t, tr.tipo === 'parallax' ? 1 - ease(p) : 0);
      bufB.getContext('2d').drawImage(canvas, 0, 0);
      ctx.clearRect(0, 0, W, H);
      window.TRANSICIONES[tr.tipo](ctx, bufA, bufB, p, tr, W, H);
    } else {
      dibujarPlano(plano, t);
    }

    for (const ob of TL.objetos || []) objeto(ob, t);
    for (const ed of TL.editoriales || []) editorial(ed, t);
    for (const st of TL.sellos) sello(st, t);
    if (TL.pregunta) preguntaFija(TL.pregunta, t);
    for (const g of TL.subtitulos) subtitulo(g, t);
  };
})();
true;
