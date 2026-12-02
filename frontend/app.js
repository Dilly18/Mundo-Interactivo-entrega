// Página de Mundo Interactivo: reproduce eventos (replay o en vivo) sobre el mapa.
// Todo texto que viene de los agentes se pone con textContent, nunca como HTML.
import { Mapa } from './mapa.js';

const $ = (sel) => document.querySelector(sel);
const params = new URLSearchParams(location.search);
const VELOCIDAD_PASO = 200; // px por segundo al caminar (a velocidad 1x)
const ESPERA = { conversacion: 2600, movimiento: 500, decision: 0, rumor: 1800, error: 600, fin: 0 };

const mapa = new Mapa($('#lienzo'));
let pueblo = null;
let modo = 'replay';
let velocidad = Number(params.get('velocidad')) || 1;
let pausado = false;

// ---------- Estado del pueblo que se está mostrando ----------
const estado = {
  agentes: new Map(), // id -> {id, nombre, orden, lugar, x, y, tx, ty, caminando}
  conocen: new Map(), // id -> hora en que se enteró del rumor
  globos: [],         // {agente, lugar, texto, rumor, etiqueta, hasta}
  hora: '08:00',
  tick: 0,
  rumor: null,
  plantado: null,
};

function reiniciar() {
  estado.agentes.clear(); estado.conocen.clear(); estado.globos = [];
  estado.hora = '08:00'; estado.tick = 0; estado.rumor = null; estado.plantado = null;
  $('#conversacion').replaceChildren();
  pintarRumor(); pintarHora();
}

function nombre(id) {
  return estado.agentes.get(id)?.nombre ?? (id === 'juez' ? 'Juez del rumor' : id);
}

function lugarNombre(id) {
  return mapa.lugares[id]?.nombre ?? id;
}

/** Recalcula dónde se para cada quien en un lugar; `animar` decide si caminan o aparecen. */
function acomodar(idLugar, animar) {
  const aqui = [...estado.agentes.values()].filter((a) => a.lugar === idLugar).sort((a, b) => a.llegada - b.llegada);
  aqui.forEach((a, i) => {
    const p = mapa.puesto(idLugar, i, aqui.length);
    a.tx = p.x; a.ty = p.y;
    if (!animar) { a.x = p.x; a.y = p.y; }
  });
}

let contadorLlegadas = 0;

/** Aplica un evento al estado; con `animar` también muestra globos y caminatas. */
function aplicar(e, animar) {
  if (e.hora) { estado.hora = e.hora; estado.tick = e.tick; pintarHora(); }
  switch (e.tipo) {
    case 'reinicio':
      reiniciar();
      break;
    case 'inicio':
      reiniciar();
      mapa.ponerLugares(e.lugares);
      e.agentes.forEach((a, orden) => estado.agentes.set(a.id, { ...a, orden, llegada: contadorLlegadas++, x: 0, y: 0, tx: 0, ty: 0 }));
      for (const id of Object.keys(mapa.lugares)) acomodar(id, false);
      pintarRumor();
      break;
    case 'rumor':
      estado.rumor = e.texto; estado.plantado = e.agente; estado.conocen.set(e.agente, e.hora);
      pintarRumor();
      agregarNota(e.hora, `Se plantó el rumor en ${nombre(e.agente)}: «${e.texto}»`, 'plantado');
      if (animar) ponerGlobo(e.agente, `«${e.texto}»`, true, 'RUMOR PLANTADO');
      break;
    case 'decision':
      if ($('#ver-pensamientos').checked) agregarPensamiento(e);
      break;
    case 'conversacion': {
      if (e.sobre_rumor) {
        for (const id of [e.emisor, e.receptor]) if (!estado.conocen.has(id)) estado.conocen.set(id, e.hora);
        pintarRumor();
      }
      agregarMensaje(e);
      if (animar) {
        const etiqueta = e.sobre_rumor ? `RUMOR${e.deformacion != null ? ` · deformación ${e.deformacion}/10` : ''}` : '';
        ponerGlobo(e.emisor, e.texto, !!e.sobre_rumor, etiqueta);
      }
      break;
    }
    case 'movimiento': {
      const a = estado.agentes.get(e.agente);
      if (!a) break;
      a.lugar = e.destino; a.llegada = contadorLlegadas++;
      estado.globos = estado.globos.filter((g) => g.agente !== a.id);
      acomodar(e.origen, animar); acomodar(e.destino, animar);
      break;
    }
    case 'error':
      agregarNota(e.hora, `Sin respuesta de ${nombre(e.agente)}: ${e.detalle}`, 'error');
      break;
    case 'fin':
      agregarNota(e.hora, e.estado === 'completada' ? 'Fin del día.' : `La corrida terminó antes: ${e.estado}.`, 'fin');
      break;
    case 'aviso':
      avisar(e.texto, e.nivel);
      if (e.run_id) cargarListaCorridas();
      break;
  }
}

function ponerGlobo(agente, texto, rumor, etiqueta) {
  const lugar = estado.agentes.get(agente)?.lugar;
  // Un globo por lugar: el nuevo reemplaza al anterior para que no se encimen.
  estado.globos = estado.globos.filter((g) => g.lugar !== lugar && g.agente !== agente);
  estado.globos.push({ agente, lugar, texto, rumor, etiqueta, hasta: performance.now() + 4200 / velocidad });
}

// ---------- Panel lateral ----------
function pintarHora() {
  $('#hora').textContent = estado.hora;
  const reproductor = $('#tick');
  if (modo === 'replay' && document.activeElement !== reproductor) reproductor.value = estado.tick;
}

function pintarRumor() {
  $('#rumor-texto').textContent = estado.rumor ? `«${estado.rumor}»` : 'Sin rumor plantado en este día.';
  $('#rumor-plantado').textContent = estado.plantado ? `Plantado en ${nombre(estado.plantado)}` : '';
  const lista = $('#quienes');
  lista.replaceChildren();
  for (const a of estado.agentes.values()) {
    const li = document.createElement('li');
    const sabe = estado.conocen.get(a.id);
    li.className = sabe ? 'sabe' : '';
    li.textContent = sabe ? `${a.nombre} · ${sabe}` : a.nombre;
    if (a.id === estado.plantado) li.classList.add('plantado');
    lista.append(li);
  }
  $('#cuantos').textContent = estado.agentes.size ? `${estado.conocen.size} de ${estado.agentes.size} lo saben` : '';
}

function nuevoRenglon(clase) {
  const caja = $('#conversacion');
  const div = document.createElement('div');
  div.className = `renglon ${clase}`;
  caja.prepend(div);
  while (caja.children.length > 400) caja.lastChild.remove();
  return div;
}

function linea(padre, clase, texto) {
  const d = document.createElement('div');
  d.className = clase; d.textContent = texto; padre.append(d);
}

function agregarMensaje(e) {
  const div = nuevoRenglon(e.sobre_rumor ? 'rumor' : e.contiene_rumor ? 'chisme' : '');
  linea(div, 'meta', `${e.hora} · ${lugarNombre(e.lugar)} · ${nombre(e.emisor)} → ${nombre(e.receptor)}`);
  linea(div, 'texto', e.texto);
  if (e.sobre_rumor) {
    const partes = ['RUMOR'];
    if (e.deformacion != null) partes.push(`deformación ${e.deformacion}/10`);
    if (e.cambios) partes.push(e.cambios);
    linea(div, 'etiqueta', partes.join(' · '));
  } else if (e.contiene_rumor) {
    linea(div, 'etiqueta gris', 'otro chisme');
  }
}

function agregarPensamiento(e) {
  const div = nuevoRenglon('pensamiento');
  linea(div, 'meta', `${e.hora} · ${nombre(e.agente)} piensa`);
  linea(div, 'texto', e.pensamiento);
}

function agregarNota(hora, texto, clase) {
  const div = nuevoRenglon(`nota ${clase}`);
  linea(div, 'texto', `${hora} · ${texto}`);
}

let temporizadorAviso = null;
function avisar(texto, nivel = 'info') {
  const caja = $('#aviso');
  caja.textContent = texto; caja.className = `aviso ${nivel}`; caja.hidden = false;
  clearTimeout(temporizadorAviso);
  temporizadorAviso = setTimeout(() => { caja.hidden = true; }, nivel === 'error' ? 12000 : 5000);
}

// ---------- Reproductor: una cola de eventos que se muestran con su pausa ----------
let cola = [];
let siguienteEn = 0;

function paso(ahora) {
  if (!pausado) {
    while (cola.length && ahora >= siguienteEn) {
      const e = cola.shift();
      aplicar(e, true);
      const espera = e.tipo === 'decision' && $('#ver-pensamientos').checked ? 700 : ESPERA[e.tipo] ?? 0;
      siguienteEn = ahora + espera / velocidad;
    }
  } else {
    siguienteEn = Math.max(siguienteEn, ahora);
  }
  mover(ahora);
  estado.globos = estado.globos.filter((g) => g.hasta > ahora);
  mapa.dibujar({ agentes: [...estado.agentes.values()], conocen: estado.conocen, globos: estado.globos, hora: estado.hora, t: ahora });
  requestAnimationFrame(paso);
}

let ultimo = performance.now();
function mover(ahora) {
  const dt = Math.min(0.1, (ahora - ultimo) / 1000);
  ultimo = ahora;
  for (const a of estado.agentes.values()) {
    const dx = a.tx - a.x, dy = a.ty - a.y, d = Math.hypot(dx, dy);
    const avance = VELOCIDAD_PASO * velocidad * dt;
    a.caminando = d > 0.5;
    if (d <= avance) { a.x = a.tx; a.y = a.ty; } else { a.x += (dx / d) * avance; a.y += (dy / d) * avance; }
  }
}

// ---------- Replay ----------
let eventosReplay = [];

async function cargarListaCorridas(elegir) {
  const corridas = await (await fetch('/api/corridas')).json();
  const sel = $('#corrida');
  const previa = elegir || sel.value;
  sel.replaceChildren();
  for (const c of corridas) {
    const o = document.createElement('option');
    o.value = c.run_id;
    const rumor = c.rumor ? ` · «${c.rumor.slice(0, 40)}${c.rumor.length > 40 ? '…' : ''}»` : ' · sin rumor';
    o.textContent = `${c.run_id} · ${c.agentes} agentes${rumor}${c.estado === 'completada' ? '' : ` (${c.estado})`}`;
    sel.append(o);
  }
  if (previa && corridas.some((c) => c.run_id === previa)) sel.value = previa;
  return corridas;
}

async function abrirCorrida(runId, tick = 0) {
  const r = await fetch(`/api/corridas/${encodeURIComponent(runId)}/eventos`);
  if (!r.ok) { avisar('No se pudo abrir esa corrida.', 'error'); return; }
  eventosReplay = await r.json();
  const ultimoTick = eventosReplay.reduce((m, e) => Math.max(m, e.tick ?? 0), 0);
  $('#tick').max = ultimoTick;
  irATick(tick);
}

/** Salta a una hora: aplica al instante todo lo anterior y deja en cola el resto. */
function irATick(tick) {
  // En la hora 0 el rumor plantado queda en la cola para verlo aparecer.
  const i = eventosReplay.findIndex((e) => e.tipo !== 'inicio' && (e.tick >= tick && (tick === 0 || e.tipo !== 'rumor')));
  const corte = i === -1 ? eventosReplay.length : i;
  for (const e of eventosReplay.slice(0, corte)) aplicar(e, false);
  cola = eventosReplay.slice(corte);
  if (cola[0]?.hora) { estado.hora = cola[0].hora; estado.tick = cola[0].tick; pintarHora(); }
  siguienteEn = performance.now() + 300;
  if (!cola.length) agregarNota(estado.hora, 'Fin de la corrida.', 'fin');
}

// ---------- En vivo ----------
let socket = null;
const eventosVivo = [];

function conectar() {
  socket = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws/vivo`);
  const conectadoEn = performance.now();
  socket.onmessage = (m) => {
    const e = JSON.parse(m.data);
    if (e.tipo === 'reinicio') eventosVivo.length = 0;
    if (e.tipo !== 'aviso') eventosVivo.push(e);
    // Lo que ya había pasado antes de conectarse se pone al instante y sin repetir avisos viejos.
    const historial = performance.now() - conectadoEn < 500;
    if (e.tipo === 'aviso') { if (!historial) aplicar(e, false); return; }
    if (modo !== 'vivo') return;
    if (historial) aplicar(e, false);
    else cola.push(e);
  };
  socket.onclose = () => setTimeout(conectar, 2000); // se reconecta solo si se cae el servidor
}

function cambiarModo(nuevo) {
  modo = nuevo;
  document.body.dataset.modo = nuevo;
  $('#tab-replay').setAttribute('aria-selected', nuevo === 'replay');
  $('#tab-vivo').setAttribute('aria-selected', nuevo === 'vivo');
  cola = [];
  reiniciar();
  if (nuevo === 'replay') { if ($('#corrida').value) abrirCorrida($('#corrida').value); }
  else {
    estado.agentes.clear();
    for (const e of eventosVivo) aplicar(e, false);
    if (!eventosVivo.length) mostrarPuebloVacio();
  }
}

function mostrarPuebloVacio() {
  // Antes de la primera corrida en vivo: el pueblo con todos en su lugar de las 8:00.
  aplicar({ tipo: 'inicio', tick: 0, hora: '08:00', lugares: pueblo.lugares, agentes: pueblo.inicio }, false);
}

function iniciarVivo(ev) {
  ev.preventDefault();
  const sinRumor = $('#sin-rumor').checked;
  const pedido = {
    proveedor: $('#proveedor').value,
    rumor: sinRumor ? null : $('#rumor').value.trim() || null,
    plantar: sinRumor ? null : $('#plantar').value || null,
    sin_rumor: sinRumor,
  };
  if (pedido.proveedor === 'gemini' && !confirm('Con Gemini el día tarda unos 18 minutos y gasta cuota. ¿Empezar?')) return;
  if (!socket || socket.readyState !== WebSocket.OPEN) { avisar('Sin conexión con el servidor; reintentando…', 'error'); return; }
  socket.send(JSON.stringify({ iniciar: pedido }));
  avisar('Empezando el día…');
}

// ---------- Arranque ----------
async function arrancar() {
  await mapa.cargar();
  if (!mapa.pueblo || !mapa.gente) avisar('No cargaron los gráficos: se usan figuras simples.', 'error');
  pueblo = await (await fetch('/api/pueblo')).json();
  pueblo.inicio = pueblo.personajes.map((p) => ({ id: p.id, nombre: p.nombre, lugar: p.lugar_inicial }));
  $('#rumor').placeholder = pueblo.rumor_prueba;
  for (const p of pueblo.personajes) {
    const o = document.createElement('option');
    o.value = p.id; o.textContent = `${p.nombre} (${p.oficio})`;
    $('#plantar').append(o);
  }

  $('#tab-replay').onclick = () => cambiarModo('replay');
  $('#tab-vivo').onclick = () => cambiarModo('vivo');
  $('#corrida').onchange = () => { cola = []; abrirCorrida($('#corrida').value); };
  $('#tick').oninput = () => { cola = []; irATick(Number($('#tick').value)); };
  $('#pausa').onclick = () => {
    pausado = !pausado;
    $('#pausa').textContent = pausado ? '▶ Seguir' : '⏸ Pausa';
  };
  $('#velocidad').value = String(velocidad);
  $('#velocidad').onchange = () => { velocidad = Number($('#velocidad').value); };
  $('#form-vivo').onsubmit = iniciarVivo;
  $('#sin-rumor').onchange = () => { $('#rumor').disabled = $('#plantar').disabled = $('#sin-rumor').checked; };

  conectar();
  const corridas = await cargarListaCorridas(params.get('corrida'));
  const vivo = await (await fetch('/api/vivo')).json();
  if (params.get('pausa')) $('#pausa').click();
  requestAnimationFrame(paso);
  if (params.get('modo') === 'vivo' || vivo.activa || !corridas.length) cambiarModo('vivo');
  else { modo = 'replay'; document.body.dataset.modo = 'replay'; await abrirCorrida($('#corrida').value, Number(params.get('tick')) || 0); }
}

arrancar().catch((error) => avisar(`Error al abrir la página: ${error.message}`, 'error'));
