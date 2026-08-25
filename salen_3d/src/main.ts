import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { LineMaterial } from 'three/examples/jsm/lines/LineMaterial.js';
import { LineSegments2 } from 'three/examples/jsm/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/examples/jsm/lines/LineSegmentsGeometry.js';
import './style.css';

type Place = { id: string; name: string; kind: string; lat: number; lon: number };
type TerrainMetadata = {
  width: number;
  height: number;
  cellSize: number;
  minElevation: number;
  maxElevation: number;
  center: { lat: number; lon: number };
  heightFile: string;
  maskFile?: string;
  validMask?: Uint8Array;
  source: string;
  generatedAt: string;
};
type RoadsGeoJSON = {
  features: Array<{
    properties: { id: number; klass: string };
    geometry: { type: 'LineString'; coordinates: Array<[number, number]> };
  }>;
};

const app = document.querySelector<HTMLDivElement>('#app')!;
app.innerHTML = `
  <canvas aria-label="Interaktiv 3D-modell av Sälenfjällen"></canvas>
  <header class="brand"><p>GISLAB · TERRÄNGLABORATORIUM</p><h1>Sälenfjällen i 3D</h1><span id="source">Laddar terrängmodell…</span></header>
  <aside class="panel">
    <label for="exaggeration">Höjdförstoring <output id="exaggeration-value">× 1,8</output></label>
    <input id="exaggeration" type="range" min="1" max="6" value="1.8" step="0.1" />
    <label class="switch"><input id="labels" type="checkbox" checked /><span>Visa platser</span></label>
    <label class="switch"><input id="roads" type="checkbox" checked /><span>Visa vägar</span></label>
    <label class="switch"><input id="wireframe" type="checkbox" /><span>Visa terrängnät</span></label>
    <hr /><p class="hint">Dra för att vrida · scrolla för att zooma</p>
    <label class="switch"><input id="contours" type="checkbox" /><span>Visa h&ouml;jdkurvor (10 m)</span></label>
  </aside>
  <section class="info"><strong id="place-name">Pilotområde</strong><span id="place-description">Hundfjället · Tandådalen · Västra Trollbäcken</span></section>
  <p class="attribution">Höjddata: <span id="attribution">illustrativ reservterräng – ej analysunderlag</span></p>`;

const canvas = app.querySelector<HTMLCanvasElement>('canvas')!;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;

const scene = new THREE.Scene();
scene.background = new THREE.Color('#06121a');
// The terrain uses metres. Keep the atmospheric effect subtle at 10–20 km
// camera distances (the Vättern prototype used kilometre-scale coordinates).
scene.fog = new THREE.FogExp2('#06121a', 0.000035);
const camera = new THREE.PerspectiveCamera(42, 1, 1, 120_000);
camera.position.set(9_500, 8_000, 10_000);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.maxPolarAngle = Math.PI * 0.475;
controls.minDistance = 1_500;
controls.maxDistance = 45_000;
scene.add(new THREE.HemisphereLight('#b6ddff', '#18352b', 2.4));
const sun = new THREE.DirectionalLight('#fff2d4', 3.3);
sun.position.set(-10_000, 16_000, 8_000);
scene.add(sun);

const terrainGroup = new THREE.Group();
const placesGroup = new THREE.Group();
const roadsGroup = new THREE.Group();
const contoursGroup = new THREE.Group();
contoursGroup.visible = false;
scene.add(terrainGroup, roadsGroup, contoursGroup, placesGroup);
let terrainMesh: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial> | undefined;
let roadMaterials: LineMaterial[] = [];
let contourMaterial: THREE.LineBasicMaterial | undefined;
let exaggeration = 1.8;

function fallbackTerrain(width = 220, height = 180): TerrainMetadata & { values: Float32Array } {
  const values = new Float32Array(width * height);
  for (let row = 0; row < height; row += 1) for (let col = 0; col < width; col += 1) {
    const x = col / (width - 1), z = row / (height - 1);
    const ridge = 520 * Math.exp(-((x - .52) ** 2 * 12 + (z - .46) ** 2 * 6));
    const shoulder = 260 * Math.exp(-((x - .22) ** 2 * 35 + (z - .7) ** 2 * 20));
    values[row * width + col] = 520 + ridge + shoulder + 35 * Math.sin(x * 17) * Math.cos(z * 13);
  }
  return { width, height, cellSize: 50, minElevation: 450, maxElevation: 1_400, center: { lat: 61.176, lon: 12.99 }, heightFile: '', source: 'illustrativ reservterräng – ej analysunderlag', generatedAt: '', values };
}

async function loadTerrain(): Promise<TerrainMetadata & { values: Float32Array }> {
  try {
    const metadata = await fetch('data/terrain/salen-pilot.json').then(response => {
      if (!response.ok) throw new Error('Terrängfiler saknas');
      return response.json() as Promise<TerrainMetadata>;
    });
    const buffer = await fetch(`data/terrain/${metadata.heightFile}`).then(response => {
      if (!response.ok) throw new Error('Kunde inte läsa höjdgridet');
      return response.arrayBuffer();
    });
    const values = new Float32Array(buffer);
    if (values.length !== metadata.width * metadata.height) throw new Error('Fel storlek på höjdgridet');
    if (metadata.maskFile) {
      const maskBuffer = await fetch(`data/terrain/${metadata.maskFile}`).then(response => {
        if (!response.ok) throw new Error('Kunde inte lÃ¤sa terrÃ¤ngmasken');
        return response.arrayBuffer();
      });
      if (maskBuffer.byteLength !== values.length) throw new Error('Fel storlek pÃ¥ terrÃ¤ngmasken');
      metadata.validMask = new Uint8Array(maskBuffer);
    }
    return { ...metadata, values };
  } catch {
    return fallbackTerrain();
  }
}

function heightColor(value: number, min: number, max: number): THREE.Color {
  const t = THREE.MathUtils.clamp((value - min) / Math.max(max - min, 1), 0, 1);
  return new THREE.Color().setHSL(.29 - t * .17, .38 + t * .18, .24 + t * .26);
}

function buildTerrain(data: TerrainMetadata & { values: Float32Array }) {
  const { width, height, cellSize, values, minElevation, maxElevation, validMask } = data;
  const positions = new Float32Array(width * height * 3);
  const colors = new Float32Array(width * height * 3);
  for (let row = 0; row < height; row += 1) for (let col = 0; col < width; col += 1) {
    const index = row * width + col;
    const point = index * 3;
    const elevation = values[index];
    positions[point] = (col - (width - 1) / 2) * cellSize;
    positions[point + 1] = elevation * exaggeration;
    positions[point + 2] = (row - (height - 1) / 2) * cellSize;
    heightColor(elevation, minElevation, maxElevation).toArray(colors, point);
  }
  const indices: number[] = [];
  for (let row = 0; row < height - 1; row += 1) for (let col = 0; col < width - 1; col += 1) {
    const a = row * width + col, b = a + 1, c = a + width, d = c + 1;
    if (validMask && (!validMask[a] || !validMask[b] || !validMask[c] || !validMask[d])) continue;
    indices.push(a, c, b, b, c, d);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  terrainMesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({
    vertexColors: true,
    roughness: .86,
    metalness: 0,
    flatShading: false,
    side: THREE.DoubleSide,
    emissive: new THREE.Color('#18352b'),
    emissiveIntensity: .32,
  }));
  // The terrain is generated at runtime, so never let an inaccurate bounding
  // sphere hide it before the first camera fit on different WebGL drivers.
  terrainMesh.frustumCulled = false;
  terrainGroup.add(terrainMesh);
  const box = geometry.boundingBox!;
  const center = box.getCenter(new THREE.Vector3());
  const extent = box.getSize(new THREE.Vector3()).length();
  controls.target.copy(center);
  camera.position.copy(center).add(new THREE.Vector3(extent * .92, extent * .66, extent * .92));
  camera.lookAt(center);
  controls.update();
}

function addContours(data: TerrainMetadata & { values: Float32Array }, interval = 10) {
  const { width, height, cellSize, values, minElevation, maxElevation, validMask } = data;
  const segments: number[] = [];
  const xOffset = (width - 1) / 2;
  const zOffset = (height - 1) / 2;

  // Marching squares over the terrain grid. A small offset prevents the lines
  // from disappearing into the terrain surface at shallow viewing angles.
  for (let level = Math.ceil(minElevation / interval) * interval; level <= maxElevation; level += interval) {
    for (let row = 0; row < height - 1; row += 1) for (let col = 0; col < width - 1; col += 1) {
      const cell = row * width + col;
      if (validMask && (!validMask[cell] || !validMask[cell + 1] || !validMask[cell + width] || !validMask[cell + width + 1])) continue;
      const corners = [
        values[row * width + col], values[row * width + col + 1],
        values[(row + 1) * width + col + 1], values[(row + 1) * width + col],
      ];
      const crossings: Array<[number, number]> = [];
      const edges: Array<[number, number, number, number]> = [[0, 1, 0, 0], [1, 2, 1, 0], [2, 3, 1, 1], [3, 0, 0, 1]];
      edges.forEach(([start, end, x, z]) => {
        const a = corners[start], b = corners[end];
        if ((a < level && b >= level) || (a >= level && b < level)) {
          const t = (level - a) / (b - a);
          const endX = end === 1 || end === 2 ? 1 : 0;
          const endZ = end >= 2 ? 1 : 0;
          crossings.push([col + x + (endX - x) * t, row + z + (endZ - z) * t]);
        }
      });
      if (crossings.length === 2 || crossings.length === 4) {
        const pairs: Array<[number, number]> = crossings.length === 2 ? [[0, 1]] : [[0, 1], [2, 3]];
        pairs.forEach(([a, b]) => {
          const start = crossings[a], end = crossings[b];
          segments.push(
            (start[0] - xOffset) * cellSize, level * exaggeration + 9, (start[1] - zOffset) * cellSize,
            (end[0] - xOffset) * cellSize, level * exaggeration + 9, (end[1] - zOffset) * cellSize,
          );
        });
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(segments, 3));
  contourMaterial = new THREE.LineBasicMaterial({ color: '#f5d58c', transparent: true, opacity: .72, depthWrite: false });
  contoursGroup.add(new THREE.LineSegments(geometry, contourMaterial));
}

function clearContours() {
  contoursGroup.children.forEach(child => (child as THREE.LineSegments).geometry.dispose());
  contoursGroup.clear();
  contourMaterial?.dispose();
  contourMaterial = undefined;
}

function localCoordinates(lon: number, lat: number, metadata: TerrainMetadata) {
  const latMetres = 111_320;
  const lonMetres = Math.cos(metadata.center.lat * Math.PI / 180) * latMetres;
  return { x: (lon - metadata.center.lon) * lonMetres, z: -(lat - metadata.center.lat) * latMetres };
}

function sampleElevation(data: TerrainMetadata & { values: Float32Array }, x: number, z: number) {
  const col = THREE.MathUtils.clamp(Math.round(x / data.cellSize + (data.width - 1) / 2), 0, data.width - 1);
  const row = THREE.MathUtils.clamp(Math.round(z / data.cellSize + (data.height - 1) / 2), 0, data.height - 1);
  return data.values[row * data.width + col];
}

function localPosition(place: Place, metadata: TerrainMetadata & { values: Float32Array }): THREE.Vector3 {
  const { x, z } = localCoordinates(place.lon, place.lat, metadata);
  return new THREE.Vector3(x, sampleElevation(metadata, x, z) * exaggeration + 230, z);
}

function addPlaceMarkers(places: Place[], metadata: TerrainMetadata) {
  const markerMaterial = new THREE.MeshBasicMaterial({ color: '#ffce6c' });
  const stemMaterial = new THREE.LineBasicMaterial({ color: '#ffdf95', transparent: true, opacity: .8 });
  places.forEach(place => {
    const position = localPosition(place, metadata as TerrainMetadata & { values: Float32Array });
    const marker = new THREE.Mesh(new THREE.SphereGeometry(75, 18, 12), markerMaterial);
    marker.position.copy(position);
    marker.userData.place = place;
    placesGroup.add(marker);
    const stem = new THREE.Line(new THREE.BufferGeometry().setFromPoints([position, new THREE.Vector3(position.x, position.y - 620, position.z)]), stemMaterial);
    placesGroup.add(stem);
  });
}

function addRoads(roads: RoadsGeoJSON, metadata: TerrainMetadata & { values: Float32Array }) {
  const styles: Record<string, { color: number; width: number; opacity: number }> = {
    '2': { color: 0xe4edf0, width: 5.3, opacity: .94 },
    '4': { color: 0xd5dfe3, width: 3.9, opacity: .84 },
    '5': { color: 0xc4d0d5, width: 3.0, opacity: .70 },
    '7': { color: 0xb5c1c6, width: 2.25, opacity: .58 },
    '8': { color: 0xa8b5ba, width: 1.7, opacity: .46 },
    '9': { color: 0x9aa7ac, width: 1.25, opacity: .38 },
  };
  const segments = new Map<string, THREE.Vector3[]>();
  roads.features.forEach(feature => {
    const roadClass = feature.properties.klass;
    const points = feature.geometry.coordinates.map(([lon, lat]) => {
      const { x, z } = localCoordinates(lon, lat, metadata);
      return new THREE.Vector3(x, sampleElevation(metadata, x, z) * exaggeration + 28, z);
    });
    const bucket = segments.get(roadClass) ?? [];
    for (let index = 1; index < points.length; index += 1) bucket.push(points[index - 1], points[index]);
    segments.set(roadClass, bucket);
  });
  segments.forEach((points, roadClass) => {
    const style = styles[roadClass] ?? styles['9'];
    const geometry = new LineSegmentsGeometry();
    geometry.setPositions(points.flatMap(point => point.toArray()));
    const material = new LineMaterial({ color: style.color, linewidth: style.width, transparent: true, opacity: style.opacity, worldUnits: false });
    material.resolution.set(window.innerWidth, window.innerHeight);
    roadMaterials.push(material);
    roadsGroup.add(new LineSegments2(geometry, material));
  });
}

function updateExaggeration(value: number, data: TerrainMetadata & { values: Float32Array }) {
  exaggeration = value;
  terrainGroup.clear();
  terrainMesh?.geometry.dispose();
  terrainMesh?.material.dispose();
  buildTerrain(data);
  clearContours();
  if (contoursGroup.visible) addContours(data);
  placesGroup.clear();
  roadsGroup.clear();
  roadMaterials.forEach(material => material.dispose());
  roadMaterials = [];
  void fetch('data/places.json').then(response => response.json() as Promise<Place[]>).then(places => addPlaceMarkers(places, data));
  void fetch('data/roads.geojson').then(response => response.ok ? response.json() as Promise<RoadsGeoJSON> : null).then(roads => { if (roads) addRoads(roads, data); });
}

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
canvas.addEventListener('pointerup', event => {
  if (Math.abs(event.movementX) > 4 || Math.abs(event.movementY) > 4) return;
  const bounds = canvas.getBoundingClientRect();
  pointer.set(((event.clientX - bounds.left) / bounds.width) * 2 - 1, -((event.clientY - bounds.top) / bounds.height) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  const hit = raycaster.intersectObjects(placesGroup.children, false).find(item => item.object.userData.place);
  if (!hit) return;
  const place = hit.object.userData.place as Place;
  (document.querySelector('#place-name') as HTMLElement).textContent = place.name;
  (document.querySelector('#place-description') as HTMLElement).textContent = place.kind;
});

function resize() {
  const { clientWidth, clientHeight } = app;
  camera.aspect = clientWidth / clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(clientWidth, clientHeight, false);
  roadMaterials.forEach(material => material.resolution.set(clientWidth, clientHeight));
}
window.addEventListener('resize', resize);

async function init() {
  const terrain = await loadTerrain();
  buildTerrain(terrain);
  const places = await fetch('data/places.json').then(response => response.json() as Promise<Place[]>);
  addPlaceMarkers(places, terrain);
  const roads = await fetch('data/roads.geojson').then(response => response.ok ? response.json() as Promise<RoadsGeoJSON> : null).catch(() => null);
  if (roads) addRoads(roads, terrain);
  (document.querySelector('#source') as HTMLElement).textContent = terrain.source.includes('reserv') ? 'Prototypvy · reservterräng' : 'Pilotområde · Lantmäteriets markhöjdmodell';
  (document.querySelector('#attribution') as HTMLElement).textContent = terrain.source;
  const slider = document.querySelector<HTMLInputElement>('#exaggeration')!;
  slider.addEventListener('input', () => { (document.querySelector('#exaggeration-value') as HTMLOutputElement).value = `× ${slider.value.replace('.', ',')}`; updateExaggeration(Number(slider.value), terrain); });
  document.querySelector<HTMLInputElement>('#labels')!.addEventListener('change', event => { placesGroup.visible = (event.currentTarget as HTMLInputElement).checked; });
  document.querySelector<HTMLInputElement>('#roads')!.addEventListener('change', event => { roadsGroup.visible = (event.currentTarget as HTMLInputElement).checked; });
  document.querySelector<HTMLInputElement>('#contours')!.addEventListener('change', event => {
    contoursGroup.visible = (event.currentTarget as HTMLInputElement).checked;
    if (contoursGroup.visible && contoursGroup.children.length === 0) addContours(terrain);
  });
  document.querySelector<HTMLInputElement>('#wireframe')!.addEventListener('change', event => { if (terrainMesh) terrainMesh.material.wireframe = (event.currentTarget as HTMLInputElement).checked; });
  resize();
}

init().catch(error => { (document.querySelector('#source') as HTMLElement).textContent = `Kunde inte starta modellen: ${String(error)}`; });
function animate() { requestAnimationFrame(animate); controls.update(); renderer.render(scene, camera); }
animate();
