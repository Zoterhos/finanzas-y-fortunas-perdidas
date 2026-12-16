// Transiciones neo-noir. Cada una recibe el cuadro saliente (A) y el entrante (B)
// ya dibujados en lienzos aparte, y el avance p de 0 a 1, y compone el resultado
// en ctx. Las elige el director de generar_video.py según la narración.
(() => {
  const ease = (x) => 1 - Math.pow(1 - Math.min(Math.max(x, 0), 1), 3);
  const easeIO = (x) => { x = Math.min(Math.max(x, 0), 1); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  const ORO = '201,162,75';  // #C9A24B

  const T = {};

  // 1. Persiana veneciana: lamas horizontales que se abren dejando ver la escena nueva.
  T.persiana = (ctx, A, B, p, tr, W, H) => {
    ctx.drawImage(A, 0, 0);
    const n = 14, alto = H / n;
    for (let k = 0; k < n; k++) {
      const f = easeIO(p * 1.45 - k * .032);
      if (f <= 0) continue;
      const h = alto * f, y = k * alto + (alto - h) / 2;
      ctx.save(); ctx.beginPath(); ctx.rect(0, y, W, h); ctx.clip(); ctx.drawImage(B, 0, 0); ctx.restore();
      // Sombra de la lama, como luz que entra por una persiana.
      ctx.fillStyle = `rgba(0,0,0,${.55 * (1 - p)})`;
      ctx.fillRect(0, y - 3, W, 6); ctx.fillRect(0, y + h - 3, W, 6);
    }
  };

  // 2. Whip pan con desenfoque direccional: causa -> consecuencia.
  T.whip = (ctx, A, B, p, tr, W, H) => {
    const d = tr.dir || 1, e = easeIO(p), vel = Math.sin(Math.PI * p);
    const pasos = 7, blur = vel * 140;
    ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
    for (const [img, off] of [[A, -d * W * e], [B, d * W * (1 - e)]]) {
      for (let i = 0; i < pasos; i++) {
        ctx.globalAlpha = i === 0 ? 1 : .22;
        ctx.drawImage(img, off - d * blur * (i / pasos), 0);
      }
    }
    ctx.globalAlpha = 1;
    // Estelas de luz en el corte.
    ctx.fillStyle = `rgba(255,255,255,${.25 * vel})`;
    for (let i = 0; i < 9; i++) ctx.fillRect(0, (i * 211 + 97) % H, W, 3 + (i % 3) * 4);
  };

  // 3. Iris de foco: la luz se cierra sobre un detalle y se abre en la escena nueva.
  T.iris = (ctx, A, B, p, tr, W, H) => {
    const fx = (tr.foco || [.5, .4])[0] * W, fy = (tr.foco || [.5, .4])[1] * H;
    const maxR = Math.hypot(W, H);
    const cerrando = p < .5, img = cerrando ? A : B;
    const r = cerrando ? maxR * (1 - ease(p * 2)) + 40 : maxR * ease((p - .5) * 2) + 40;
    ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
    ctx.save(); ctx.beginPath(); ctx.arc(fx, fy, r, 0, Math.PI * 2); ctx.clip(); ctx.drawImage(img, 0, 0); ctx.restore();
    const g = ctx.createRadialGradient(fx, fy, r * .85, fx, fy, r * 1.05);
    g.addColorStop(0, 'transparent'); g.addColorStop(.8, `rgba(${ORO},.35)`); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(fx, fy, r * 1.05, 0, Math.PI * 2); ctx.fill();
  };

  // 4. Empuje parallax: la escena vieja se aleja hacia cámara; en la nueva el fondo
  //    y los personajes llegan a velocidades distintas (lo hace el motor con "empuje").
  T.parallax = (ctx, A, B, p, tr, W, H) => {
    const e = ease(p);
    ctx.drawImage(B, 0, 0);
    ctx.save(); ctx.globalAlpha = 1 - easeIO(p);
    const z = 1 + .5 * e;
    ctx.translate(W / 2, H * .45); ctx.scale(z, z); ctx.translate(-W / 2, -H * .45);
    ctx.drawImage(A, 0, 0); ctx.restore();
  };

  // 5. Barrido de sombra dura: una silueta arquitectónica cruza y limpia el plano.
  T.sombra = (ctx, A, B, p, tr, W, H) => {
    const d = tr.dir || 1, e = easeIO(p), incl = W * .35;
    const borde = -incl - W * .2 + e * (W + 2 * incl + W * .4);
    const x = d > 0 ? borde : W - borde;
    ctx.drawImage(A, 0, 0);
    ctx.save(); ctx.beginPath();
    if (d > 0) { ctx.moveTo(0, 0); ctx.lineTo(x + incl, 0); ctx.lineTo(x - incl, H); ctx.lineTo(0, H); }
    else { ctx.moveTo(W, 0); ctx.lineTo(x - incl, 0); ctx.lineTo(x + incl, H); ctx.lineTo(W, H); }
    ctx.closePath(); ctx.clip(); ctx.drawImage(B, 0, 0); ctx.restore();
    // La sombra: banda negra con columnas y bordes suaves.
    ctx.save(); ctx.translate(x, H / 2); ctx.rotate(Math.atan2(2 * incl, H) * (d > 0 ? 1 : -1));
    const ancho = W * .42, g = ctx.createLinearGradient(-ancho / 2, 0, ancho / 2, 0);
    g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(.2, 'rgba(0,0,0,.96)'); g.addColorStop(.8, 'rgba(0,0,0,.96)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g; ctx.fillRect(-ancho / 2, -H, ancho, H * 2);
    ctx.fillStyle = 'rgba(20,20,24,.9)';
    for (let i = -2; i <= 2; i++) ctx.fillRect(i * 70 - 14, -H, 28, H * 2);
    ctx.fillStyle = `rgba(${ORO},.18)`; ctx.fillRect(ancho * .32, -H, 4, H * 2);
    ctx.restore();
  };

  // 6. Corte seco con destello dorado y grano: giros dramáticos.
  T.flash = (ctx, A, B, p, tr, W, H) => {
    const corte = .28;
    if (p < corte) {
      const z = 1 + .06 * (p / corte);
      ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2); ctx.drawImage(A, 0, 0); ctx.restore();
    } else {
      const z = 1.05 - .05 * ease((p - corte) / (1 - corte));
      ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2); ctx.drawImage(B, 0, 0);
      // Aberración cromática breve.
      const ab = 14 * (1 - (p - corte) / (1 - corte));
      ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = .18;
      ctx.drawImage(B, ab, 0); ctx.drawImage(B, -ab, 0);
      ctx.restore();
    }
    const pico = p < corte ? p / corte : 1 - (p - corte) / (1 - corte);
    ctx.fillStyle = `rgba(${ORO},${.85 * Math.pow(pico, 1.6)})`; ctx.fillRect(0, 0, W, H);
    ctx.save(); ctx.globalAlpha = .55 * pico; ctx.fillStyle = ctx.createPattern(grainCanvas, 'repeat');
    ctx.translate((p * 997) % 256, (p * 613) % 256); ctx.fillRect(-256, -256, W + 512, H + 512); ctx.restore();
  };

  window.TRANSICIONES = T;
})();
true;
