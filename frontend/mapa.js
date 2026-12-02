// Dibujo del pueblo en pixel art con los paquetes CC0 de Kenney (Tiny Town y Tiny Dungeon).
// Si una imagen no carga, se dibujan figuras simples: la demo nunca se queda en blanco.

export const T = 48;                 // un tile de 16 px dibujado a escala 3
export const ANCHO = 1008, ALTO = 720;
const DY = 56;                       // desplazamiento vertical del mapa de town.json (lienzo 1000 x 640)
const SEP = 52;                      // separación entre personajes parados en un lugar

// Índices en la hoja de Tiny Dungeon (12 columnas de 16 px).
const SPRITE = { rosa: 100, chuy: 86, lupita: 99, beto: 85, marisol: 88, anselmo: 111, tomas: 112, ramirez: 98 };
const SPRITES_LIBRES = [84, 87, 96, 97, 109];
// Colores de respaldo (paleta categórica validada).
const COLORES = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
export const ROJO_RUMOR = '#ec4647';

// Edificios con tiles de Tiny Town: filas de arriba abajo; null = sin tile.
const TECHO_ROJO = [[52, 53, 54], [64, 67, 66]];
const TECHO_GRIS = [[48, 49, 50], [60, 63, 62]];
const EDIFICIOS = {
  panaderia: [[55, 53, 54], [64, 67, 66], [88, 89, 79]],
  cantina: [...TECHO_ROJO, [84, 86, 75]],
  escuela: [...TECHO_GRIS, [84, 85, 84]],
  iglesia: [...TECHO_GRIS, [88, 78, 88]],
  taller: [[51, 49, 50], [60, 63, 62], [84, 74, 75]],
  ayuntamiento: [[48, 49, 49, 49, 50], [60, 61, 63, 61, 62], [88, 77, 89, 77, 88]],
  mercado: [[64, 65, 66], [107, 130, 131]],
  plaza: [[null, 104, null]],
};
const EDIFICIO_GENERICO = [...TECHO_GRIS, [84, 85, 75]];
// Adornos junto a cada edificio: [tile, columnas a la derecha del borde, filas desde abajo].
const ADORNOS = {
  cantina: [[107, 3, 0], [106, -1, 0]],
  taller: [[115, 3, 0], [116, -1, 0]],
  escuela: [[83, -1, 0]],
  panaderia: [[57, 3, 0]],
  iglesia: [[28, -1, 0], [28, 3, 0]],
};
const ARBOLES = [4, 16, 28, 5, 3, 27, 4, 16];

function azar(semilla) {
  // mulberry32: el mismo pueblo en cada carga
  return () => {
    semilla |= 0; semilla = (semilla + 0x6d2b79f5) | 0;
    let t = Math.imul(semilla ^ (semilla >>> 15), 1 | semilla);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function cargarImagen(src) {
  return new Promise((resolver) => {
    const img = new Image();
    img.onload = () => resolver(img);
    img.onerror = () => resolver(null);
    img.src = src;
  });
}

export class Mapa {
  constructor(lienzo) {
    this.ctx = lienzo.getContext('2d');
    this.ctx.imageSmoothingEnabled = false;
    this.lugares = {};
    this.fondo = null;
  }

  async cargar() {
    [this.pueblo, this.gente] = await Promise.all([
      cargarImagen('/static/assets/tiny-town/tilemap.png'),
      cargarImagen('/static/assets/tiny-dungeon/tilemap.png'),
    ]);
  }

  /** Recibe los lugares del evento `inicio` y prepara el fondo fijo. */
  ponerLugares(lugares) {
    this.lugares = Object.fromEntries(lugares.map((l) => [l.id, { ...l, sy: l.y + DY }]));
    this.fondo = this._dibujarFondo();
  }

  edificio(id) {
    return EDIFICIOS[id] || EDIFICIO_GENERICO;
  }

  /** Posición (pies) del puesto `i` de `n` personas paradas frente a un lugar. */
  puesto(idLugar, i, n) {
    const l = this.lugares[idLugar];
    if (!l) return { x: ANCHO / 2, y: ALTO / 2 };
    const fila = Math.floor(i / 4), enFila = Math.min(4, n - fila * 4);
    return { x: l.x + ((i % 4) - (enFila - 1) / 2) * SEP, y: l.sy + 34 + fila * SEP };
  }

  _rectEdificio(id) {
    const l = this.lugares[id], filas = this.edificio(id);
    const ancho = filas[0].length * T, alto = filas.length * T;
    const abajo = id === 'plaza' ? l.sy - 8 : l.sy + 8;
    return { x: Math.round(l.x - ancho / 2), y: abajo - alto, ancho, alto };
  }

  _tile(hoja, indice, x, y) {
    this.ctx.drawImage(hoja, (indice % 12) * 16, Math.floor(indice / 12) * 16, 16, 16, x, y, T, T);
  }

  _dibujarFondo() {
    const capa = document.createElement('canvas');
    capa.width = ANCHO; capa.height = ALTO;
    const ctx = capa.getContext('2d');
    ctx.imageSmoothingEnabled = false;
    const real = this.ctx;
    this.ctx = ctx; // los ayudantes dibujan sobre la capa del fondo
    const r = azar(7), columnas = ANCHO / T, filas = ALTO / T;
    const ocupado = new Set();
    const marcar = (x0, y0, x1, y1) => {
      for (let c = Math.floor(x0 / T); c <= Math.floor(x1 / T); c++)
        for (let f = Math.floor(y0 / T); f <= Math.floor(y1 / T); f++) ocupado.add(`${c},${f}`);
    };

    // Pasto
    for (let c = 0; c < columnas; c++)
      for (let f = 0; f < filas; f++) {
        const v = r();
        if (this.pueblo) this._tile(this.pueblo, v < 0.08 ? 2 : v < 0.25 ? 1 : 0, c * T, f * T);
        else { ctx.fillStyle = (c + f) % 2 ? '#7fc35a' : '#86c960'; ctx.fillRect(c * T, f * T, T, T); }
      }

    // Caminos de piedra desde la plaza (primero en horizontal, luego en vertical)
    const centro = this.lugares.plaza || Object.values(this.lugares)[0];
    const camino = (x, y) => {
      const c = Math.floor(x / T), f = Math.floor(y / T);
      if (ocupado.has(`${c},${f}`) && ocupado.has(`camino:${c},${f}`)) return;
      ocupado.add(`${c},${f}`); ocupado.add(`camino:${c},${f}`);
      if (this.pueblo) this._tile(this.pueblo, 43, c * T, f * T);
      else { ctx.fillStyle = '#c9b48a'; ctx.fillRect(c * T, f * T, T, T); }
    };
    const yc = centro.sy + 34;
    for (const l of Object.values(this.lugares)) {
      const y = l.sy + 34, paso = l.x > centro.x ? T / 2 : -T / 2;
      for (let x = centro.x; Math.abs(x - l.x) > T / 4; x += paso) camino(x, yc);
      for (let yy = yc; Math.abs(yy - y) > T / 4; yy += y > yc ? T / 2 : -T / 2) camino(l.x, yy);
      camino(l.x, y);
    }

    // Edificios, adornos y zona donde se para la gente
    const piezas = [];
    for (const id of Object.keys(this.lugares)) {
      const e = this._rectEdificio(id), l = this.lugares[id];
      marcar(e.x - T, e.y - T / 2, e.x + e.ancho + T, e.y + e.alto);
      marcar(l.x - 2 * SEP - 10, l.sy, l.x + 2 * SEP + 10, l.sy + 34 + SEP);
      piezas.push({ y: e.y + e.alto, dibujar: () => this._dibujarEdificio(id, e) });
    }
    // Árboles en los huecos, sin tapar caminos ni edificios
    for (let k = 0; k < 160 && piezas.length < 60; k++) {
      const c = Math.floor(r() * columnas), f = Math.floor(r() * filas);
      if (ocupado.has(`${c},${f}`)) continue;
      ocupado.add(`${c},${f}`);
      const tile = ARBOLES[Math.floor(r() * ARBOLES.length)];
      piezas.push({ y: (f + 1) * T, dibujar: () => this._arbol(tile, c * T, f * T) });
    }
    piezas.sort((a, b) => a.y - b.y).forEach((p) => p.dibujar());

    // Nombres de los lugares
    for (const id of Object.keys(this.lugares)) {
      const e = this._rectEdificio(id);
      this._letrero(this.lugares[id].nombre, e.x + e.ancho / 2, id === 'plaza' ? e.y - 14 : e.y + 6);
    }
    this.ctx = real;
    return capa;
  }

  _arbol(tile, x, y) {
    if (this.pueblo) this._tile(this.pueblo, tile, x, y);
    else { this.ctx.fillStyle = '#3f8f3a'; this.ctx.beginPath(); this.ctx.arc(x + T / 2, y + T / 2, 16, 0, 7); this.ctx.fill(); }
  }

  _dibujarEdificio(id, e) {
    const filas = this.edificio(id), ctx = this.ctx;
    if (id === 'plaza') {
      for (let c = -2; c <= 2; c++)
        for (let f = 0; f < 2; f++) {
          if (this.pueblo) this._tile(this.pueblo, 43, e.x + T + c * T, e.y + f * T);
        }
    }
    if (this.pueblo) {
      filas.forEach((fila, f) => fila.forEach((tile, c) => {
        if (tile !== null) this._tile(this.pueblo, tile, e.x + c * T, e.y + f * T);
      }));
      for (const [tile, dc, df] of ADORNOS[id] || []) this._tile(this.pueblo, tile, e.x + dc * T, e.y + e.alto - (df + 1) * T);
      return;
    }
    if (id === 'plaza') { ctx.fillStyle = '#9aa7b8'; ctx.fillRect(e.x, e.y, e.ancho, e.alto); return; }
    ctx.fillStyle = '#b9845a'; ctx.fillRect(e.x, e.y + T, e.ancho, e.alto - T);
    ctx.fillStyle = id === 'panaderia' || id === 'cantina' ? '#c4513b' : '#5d6d8a';
    ctx.beginPath(); ctx.moveTo(e.x - 6, e.y + T + 8); ctx.lineTo(e.x + e.ancho / 2, e.y); ctx.lineTo(e.x + e.ancho + 6, e.y + T + 8); ctx.fill();
    ctx.fillStyle = '#4a2d1d'; ctx.fillRect(e.x + e.ancho / 2 - 10, e.y + e.alto - 30, 20, 30);
  }

  _letrero(texto, x, y) {
    const ctx = this.ctx;
    ctx.font = 'bold 14px ui-monospace, Consolas, monospace';
    const ancho = ctx.measureText(texto).width + 14;
    ctx.fillStyle = 'rgba(25, 25, 25, 0.78)';
    ctx.beginPath(); ctx.roundRect(x - ancho / 2, y, ancho, 20, 4); ctx.fill();
    ctx.fillStyle = '#ffffff'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(texto, x, y + 10.5);
  }

  /** Dibuja un cuadro completo. `escena`: agentes, globos, quién sabe el rumor y la hora. */
  dibujar(escena) {
    const ctx = this.ctx;
    ctx.clearRect(0, 0, ANCHO, ALTO);
    if (this.fondo) ctx.drawImage(this.fondo, 0, 0);
    const agentes = [...escena.agentes].sort((a, b) => a.y - b.y);
    agentes.forEach((a, i) => this._persona(a, escena.conocen.has(a.id), escena.t, i));
    this._noche(escena.hora);
    const puestos = [];
    for (const g of escena.globos) this._globo(g, escena.agentes.find((a) => a.id === g.agente), puestos);
  }

  _persona(a, sabe, t, i) {
    const ctx = this.ctx;
    const salto = a.caminando ? Math.abs(Math.sin(t / 90 + i)) * 4 : 0;
    const x = Math.round(a.x - T / 2), y = Math.round(a.y - T - salto);
    ctx.fillStyle = 'rgba(0,0,0,0.22)';
    ctx.beginPath(); ctx.ellipse(a.x, a.y - 2, 14, 4, 0, 0, 7); ctx.fill();
    if (this.gente) {
      const indice = SPRITE[a.id] ?? SPRITES_LIBRES[a.orden % SPRITES_LIBRES.length];
      ctx.drawImage(this.gente, (indice % 12) * 16, Math.floor(indice / 12) * 16, 16, 16, x, y, T, T);
    } else {
      ctx.fillStyle = COLORES[a.orden % COLORES.length];
      ctx.beginPath(); ctx.arc(a.x, a.y - 22, 18, 0, 7); ctx.fill();
      ctx.fillStyle = '#ffffff'; ctx.font = 'bold 18px system-ui'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(a.nombre.replace(/^(Doña|Don|Alcalde) /, '')[0], a.x, a.y - 21);
    }
    // Nombre corto bajo los pies
    ctx.font = 'bold 11px system-ui, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'top';
    ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(25,25,25,0.85)'; ctx.fillStyle = '#ffffff';
    const corto = a.nombre.replace(/^(Doña|Don|Alcalde) /, '');
    ctx.strokeText(corto, a.x, a.y + 1); ctx.fillText(corto, a.x, a.y + 1);
    if (sabe) {
      // Marca de que ya oyó el rumor: círculo rojo con "!" sobre la cabeza
      ctx.fillStyle = ROJO_RUMOR; ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(a.x + 16, y + 4, 8, 0, 7); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#ffffff'; ctx.font = 'bold 12px system-ui'; ctx.textBaseline = 'middle';
      ctx.fillText('!', a.x + 16, y + 4.5);
    }
  }

  _noche(hora) {
    const h = parseInt(hora, 10);
    const alfa = h >= 21 ? 0.34 : h >= 20 ? 0.28 : h >= 19 ? 0.2 : h >= 18 ? 0.12 : 0;
    if (!alfa) return;
    this.ctx.fillStyle = `rgba(20, 30, 80, ${alfa})`;
    this.ctx.fillRect(0, 0, ANCHO, ALTO);
  }

  _globo(g, agente, puestos) {
    if (!agente) return;
    const ctx = this.ctx, maxAncho = 300, linea = 20;
    ctx.font = '16px system-ui, sans-serif';
    const lineas = partir(ctx, g.texto, maxAncho - 20, 4);
    const ancho = Math.min(maxAncho, Math.max(...lineas.map((l) => ctx.measureText(l).width)) + 20);
    const alto = lineas.length * linea + 14 + (g.etiqueta ? 16 : 0);
    let x = agente.x - ancho / 2, y = agente.y - T - 16 - alto;
    x = Math.max(6, Math.min(ANCHO - ancho - 6, x));
    y = Math.max(6, y);
    // Si choca con un globo ya dibujado, se corre a un lado (o hacia abajo si no cabe).
    const cruza = (cx, cy, p) => cx < p.x + p.ancho + 6 && cx + ancho + 6 > p.x && cy < p.y + p.alto + 6 && cy + alto + 6 > p.y;
    const choca = (cx, cy) => puestos.some((p) => cruza(cx, cy, p));
    const otro = puestos.find((p) => cruza(x, y, p));
    if (otro) {
      const opciones = [[otro.x + otro.ancho + 8, y], [otro.x - ancho - 8, y], [x, otro.y + otro.alto + 14]];
      const libre = opciones.find(([cx, cy]) => cx >= 6 && cx + ancho <= ANCHO - 6 && cy + alto <= ALTO - 6 && !choca(cx, cy));
      if (libre) [x, y] = libre;
    }
    puestos.push({ x, y, ancho, alto });
    ctx.fillStyle = g.rumor ? '#fff0f0' : '#ffffff';
    ctx.strokeStyle = g.rumor ? ROJO_RUMOR : '#191919';
    ctx.lineWidth = g.rumor ? 3 : 2;
    ctx.beginPath(); ctx.roundRect(x, y, ancho, alto, 8); ctx.fill(); ctx.stroke();
    const px = Math.max(x + 12, Math.min(x + ancho - 12, agente.x));
    ctx.beginPath(); ctx.moveTo(px - 7, y + alto - 1); ctx.lineTo(px, y + alto + 9); ctx.lineTo(px + 7, y + alto - 1); ctx.fill();
    ctx.fillStyle = '#191919'; ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    lineas.forEach((l, i) => ctx.fillText(l, x + 10, y + 7 + i * linea));
    if (g.etiqueta) {
      ctx.fillStyle = ROJO_RUMOR; ctx.font = 'bold 12px system-ui, sans-serif';
      ctx.fillText(g.etiqueta, x + 10, y + 7 + lineas.length * linea + 1);
    }
  }
}

/** Parte un texto en líneas que caben en `ancho`; recorta con "…" si pasa de `max` líneas. */
function partir(ctx, texto, ancho, max) {
  const palabras = texto.split(/\s+/), lineas = [];
  let actual = '';
  for (const p of palabras) {
    const prueba = actual ? `${actual} ${p}` : p;
    if (ctx.measureText(prueba).width > ancho && actual) { lineas.push(actual); actual = p; } else actual = prueba;
  }
  if (actual) lineas.push(actual);
  if (lineas.length > max) {
    lineas.length = max;
    let ultima = lineas[max - 1];
    while (ultima && ctx.measureText(`${ultima}…`).width > ancho) ultima = ultima.slice(0, -1);
    lineas[max - 1] = `${ultima}…`;
  }
  return lineas;
}
