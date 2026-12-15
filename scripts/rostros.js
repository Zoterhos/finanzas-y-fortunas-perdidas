// Rostros mejorados para el elenco. Sustituyen la cabeza cuadrada del dibujo
// original (con su sombra partida en dos mitades, que en primer plano parecía un
// recorte) por una cara con mandíbula, orejas, cuello y sombreado suave, y un
// pelo que se ajusta a la forma de la cabeza. Ojos, cejas, boca, gafas y
// accesorios siguen siendo los del dibujo original.
(() => {
  // Contorno de la cara: frente ancha, pómulos y mentón redondeado.
  function contorno() {
    ctx.beginPath();
    ctx.moveTo(0, -393);
    ctx.bezierCurveTo(27, -393, 39, -380, 39, -354);
    ctx.bezierCurveTo(39, -332, 35, -317, 25, -308);
    ctx.quadraticCurveTo(13, -299, 0, -299);
    ctx.quadraticCurveTo(-13, -299, -25, -308);
    ctx.bezierCurveTo(-35, -317, -39, -332, -39, -354);
    ctx.bezierCurveTo(-39, -380, -27, -393, 0, -393);
    ctx.closePath();
  }

  window.__cabeza = (char) => {
    const piel = char.skin;
    // Cuello con la sombra de la barbilla.
    ctx.fillStyle = piel; drawRoundedRect(-14, -316, 28, 34, 9); ctx.fill();
    let g = ctx.createLinearGradient(0, -316, 0, -292);
    g.addColorStop(0, 'rgba(0,0,0,.32)'); g.addColorStop(1, 'rgba(0,0,0,.05)');
    ctx.fillStyle = g; drawRoundedRect(-14, -316, 28, 34, 9); ctx.fill();
    // Orejas.
    for (const s of [-1, 1]) {
      ctx.fillStyle = piel; ctx.beginPath(); ctx.ellipse(s * 39, -347, 7, 12, 0, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = 'rgba(0,0,0,.16)'; ctx.beginPath(); ctx.ellipse(s * 39.5, -347, 3.5, 7, 0, 0, Math.PI * 2); ctx.fill();
    }
    // Cara con luz desde la izquierda que se apaga suave hacia la derecha.
    contorno(); ctx.fillStyle = piel; ctx.fill();
    g = ctx.createLinearGradient(-39, 0, 39, 0);
    g.addColorStop(0, 'rgba(255,255,255,.10)'); g.addColorStop(.45, 'rgba(255,255,255,0)');
    g.addColorStop(.75, 'rgba(0,0,0,.08)'); g.addColorStop(1, 'rgba(0,0,0,.22)');
    contorno(); ctx.fillStyle = g; ctx.fill();
    // Sombra bajo los pómulos y en el mentón.
    g = ctx.createLinearGradient(0, -335, 0, -299);
    g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,.12)');
    contorno(); ctx.fillStyle = g; ctx.fill();
    // Nariz insinuada y mejillas.
    ctx.strokeStyle = 'rgba(0,0,0,.18)'; ctx.lineWidth = 2.4; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(3, -346); ctx.quadraticCurveTo(7, -336, 1, -333); ctx.stroke();
    for (const s of [-1, 1]) {
      const r = ctx.createRadialGradient(s * 22, -333, 1, s * 22, -333, 10);
      r.addColorStop(0, 'rgba(244,114,98,.11)'); r.addColorStop(1, 'transparent');
      ctx.fillStyle = r; ctx.fillRect(s * 22 - 10, -343, 20, 20);
    }
    // Contorno muy fino en un tono más oscuro de la piel, para separar del fondo.
    contorno(); ctx.strokeStyle = 'rgba(0,0,0,.22)'; ctx.lineWidth = 1.6; ctx.stroke();
    // Barba del estratega, ajustada a la mandíbula.
    if (char.id === 2) {
      ctx.save(); contorno(); ctx.clip();
      ctx.fillStyle = 'rgba(15,23,42,.42)';
      ctx.beginPath(); ctx.moveTo(-40, -338); ctx.quadraticCurveTo(-30, -322, -18, -321);
      ctx.lineTo(18, -321); ctx.quadraticCurveTo(30, -322, 40, -338); ctx.lineTo(40, -295); ctx.lineTo(-40, -295); ctx.closePath(); ctx.fill();
      ctx.restore();
    }
  };

  // Casquete de pelo que sigue la curva del cráneo.
  function casquete(arriba, frente, lado, volumen = 3) {
    ctx.beginPath();
    ctx.moveTo(-40 - volumen, lado);
    ctx.bezierCurveTo(-42 - volumen, arriba + 14, -24, arriba, 0, arriba);
    ctx.bezierCurveTo(24, arriba, 42 + volumen, arriba + 14, 40 + volumen, lado);
    ctx.lineTo(37, lado);
    ctx.bezierCurveTo(34, frente + 4, 14, frente, 0, frente);
    ctx.bezierCurveTo(-14, frente, -34, frente + 4, -37, lado);
    ctx.closePath();
  }

  window.__pelo = (char) => {
    const c = char.hair;
    ctx.fillStyle = c;
    switch (char.hairStyle) {
      case 'slick':  // peinado hacia atrás, con brillo
        casquete(-404, -378, -352); ctx.fill();
        ctx.strokeStyle = 'rgba(255,255,255,.28)'; ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.moveTo(-26, -384); ctx.quadraticCurveTo(-4, -401, 22, -392); ctx.stroke();
        break;
      case 'fade':  // degradado corto a los lados
        casquete(-403, -380, -366, 1); ctx.fill();
        ctx.globalAlpha = .45;
        for (const s of [-1, 1]) { ctx.beginPath(); ctx.ellipse(s * 36, -360, 5, 13, 0, 0, Math.PI * 2); ctx.fill(); }
        ctx.globalAlpha = 1;
        break;
      case 'sharp_quiff':  // tupé definido
        casquete(-400, -376, -356); ctx.fill();
        ctx.beginPath(); ctx.moveTo(-30, -386); ctx.quadraticCurveTo(-22, -414, 6, -412);
        ctx.quadraticCurveTo(30, -410, 36, -392); ctx.quadraticCurveTo(10, -400, -30, -386); ctx.fill();
        break;
      case 'curly':  // rizos alrededor del cráneo
        casquete(-400, -378, -356, 4); ctx.fill();
        for (let a = Math.PI * 1.05; a <= Math.PI * 1.95; a += Math.PI / 9) {
          ctx.beginPath(); ctx.arc(Math.cos(a) * 34, -360 + Math.sin(a) * 38, 11, 0, Math.PI * 2); ctx.fill();
        }
        break;
      case 'parted':  // raya al lado
        casquete(-402, -378, -354); ctx.fill();
        ctx.strokeStyle = char.skin; ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.moveTo(-14, -393); ctx.quadraticCurveTo(-12, -387, -10, -381); ctx.stroke();
        break;
      case 'silver':  // canas con patillas
        casquete(-400, -380, -350); ctx.fill();
        for (const s of [-1, 1]) { drawRoundedRect(s > 0 ? 32 : -38, -360, 6, 18, 3); ctx.fill(); }
        break;
      case 'messy':  // despeinado
        casquete(-398, -376, -354); ctx.fill();
        ctx.beginPath(); ctx.moveTo(-38, -372); ctx.lineTo(-30, -410); ctx.lineTo(-12, -394); ctx.lineTo(2, -414);
        ctx.lineTo(18, -394); ctx.lineTo(38, -408); ctx.lineTo(36, -372); ctx.closePath(); ctx.fill();
        break;
      default:
        casquete(-400, -378, -354); ctx.fill();
    }
    // Sombra del pelo sobre la frente.
    ctx.fillStyle = 'rgba(0,0,0,.12)';
    ctx.beginPath(); ctx.ellipse(0, -374, 30, 4, 0, 0, Math.PI * 2); ctx.fill();
  };
})();
true;
