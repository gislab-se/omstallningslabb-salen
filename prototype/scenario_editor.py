from __future__ import annotations

from collections.abc import Callable
from typing import Any

import streamlit as st


EDITOR_HTML = """
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<div class="scenario-shell">
  <div class="toolbar">
    <div class="tool-group">
      <label for="building-type">Hustyp</label>
      <select id="building-type"></select>
      <button id="add-building" type="button">+ Placera hus</button>
    </div>
    <div class="tool-group selection-tools">
      <button id="rotate-left" type="button" title="Rotera vänster">↶ 15°</button>
      <button id="rotate-right" type="button" title="Rotera höger">↷ 15°</button>
      <button id="scale-down" type="button" title="Minska">− 10 %</button>
      <button id="scale-up" type="button" title="Förstora">+ 10 %</button>
      <button id="duplicate" type="button">Duplicera</button>
      <button id="delete" type="button" class="danger">Ta bort</button>
    </div>
  </div>
  <div class="layout-toolbar">
    <strong>Skapa startförslag</strong>
    <label for="layout-type">Struktur
      <select id="layout-type">
        <option value="grid">Rutnät</option>
        <option value="ring">Ringar</option>
        <option value="cluster">Naturanpassat kluster*</option>
      </select>
    </label>
    <label for="layout-count">Antal hus
      <input id="layout-count" type="number" min="1" max="30" step="1" value="12" />
    </label>
    <button id="generate-layout" type="button">Generera förslag</button>
    <button id="undo-layout" type="button" disabled>Ångra förslag</button>
    <span class="layout-help">*Heuristisk placering inom planområdet – ännu inte styrd av verifierade naturvärden.</span>
  </div>
  <div class="map-wrap">
    <div id="scenario-map" role="application" aria-label="Redigera byggnader direkt i GIS-kartan"></div>
    <div class="map-note">Gemensam GIS- och scenariovy · dra husen direkt i kartan</div>
  </div>
  <div class="status-row">
    <span id="selection-status">Inget hus markerat</span>
    <span id="scenario-status"></span>
    <button id="analyze" type="button" class="primary">Analysera scenario</button>
  </div>
</div>
"""


EDITOR_CSS = """
.scenario-shell { color: var(--st-text-color, #26343a); font-family: var(--st-font, sans-serif); }
.toolbar, .status-row { display:flex; align-items:end; justify-content:space-between; gap:10px; flex-wrap:wrap; }
.toolbar { margin-bottom:10px; }
.tool-group { display:flex; align-items:end; gap:6px; flex-wrap:wrap; }
.tool-group label, .layout-toolbar label { font-size:12px; font-weight:650; display:flex; flex-direction:column; gap:4px; }
button, select, input { border:1px solid var(--st-border-color, #cfd8dc); border-radius:7px; background:var(--st-background-color, #fff); color:inherit; min-height:34px; padding:6px 10px; }
button { cursor:pointer; font-weight:600; }
button:hover { border-color:var(--st-primary-color, #d94f55); }
button:disabled { cursor:not-allowed; opacity:.45; }
button.primary { color:white; background:var(--st-primary-color, #d94f55); border-color:var(--st-primary-color, #d94f55); }
button.danger { color:#a33439; }
.layout-toolbar { display:flex; align-items:end; gap:8px; flex-wrap:wrap; margin:0 0 10px; padding:10px 12px; border:1px solid var(--st-border-color, #d6dde2); border-radius:9px; background:var(--st-secondary-background-color, #f3f5f7); }
.layout-toolbar strong { align-self:center; margin-right:4px; }
.layout-toolbar input { width:78px; }
.layout-help { flex:1 1 260px; align-self:center; color:var(--st-text-color, #596970); font-size:11px; opacity:.76; }
.map-wrap { position:relative; border:1px solid var(--st-border-color, #d6dde2); border-radius:9px; overflow:hidden; background:var(--st-secondary-background-color, #f3f5f7); }
#scenario-map { width:100%; height:590px; touch-action:none; user-select:none; }
.map-note { position:absolute; z-index:1000; left:12px; bottom:10px; padding:5px 8px; border-radius:6px; background:rgba(255,255,255,.92); box-shadow:0 1px 4px rgba(0,0,0,.18); font-size:12px; pointer-events:none; }
.building-number { display:flex; align-items:center; justify-content:center; width:16px !important; height:16px !important; margin:-8px 0 0 -8px !important; border:0; background:transparent; color:#26343a; font-size:11px; font-weight:800; text-shadow:-1px -1px 0 white,1px -1px 0 white,-1px 1px 0 white,1px 1px 0 white; }
.leaflet-container { font-family:var(--st-font, sans-serif); }
.leaflet-control-attribution { font-size:10px; }
.status-row { margin-top:10px; font-size:13px; }
#scenario-status { margin-left:auto; color:#596970; }
@media (max-width: 720px) { #scenario-map { height:500px; } .selection-tools { width:100%; } }
"""


EDITOR_JS = r"""
const instances = new WeakMap()

function clone(value) { return JSON.parse(JSON.stringify(value ?? [])) }
function uid() { return `hus-${Date.now()}-${Math.floor(Math.random()*10000)}` }

function loadLeaflet() {
  if (globalThis.L) return Promise.resolve(globalThis.L)
  if (!globalThis.__salenLeafletPromise) {
    globalThis.__salenLeafletPromise = new Promise((resolve, reject) => {
      const script = document.createElement('script')
      script.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js'
      script.onload = () => resolve(globalThis.L)
      script.onerror = () => reject(new Error('Leaflet kunde inte laddas'))
      document.head.appendChild(script)
    })
  }
  return globalThis.__salenLeafletPromise
}

function pointInPolygon(point, polygon) {
  let inside = false
  for (let i=0, j=polygon.length-1; i<polygon.length; j=i++) {
    const xi=polygon[i][0], yi=polygon[i][1], xj=polygon[j][0], yj=polygon[j][1]
    const intersects=((yi>point[1]) !== (yj>point[1])) &&
      (point[0] < (xj-xi)*(point[1]-yi)/((yj-yi)||1e-12)+xi)
    if (intersects) inside=!inside
  }
  return inside
}

function corners(building) {
  const a=(building.rotation||0)*Math.PI/180, c=Math.cos(a), s=Math.sin(a)
  const hw=building.width_m/2, hd=building.depth_m/2
  return [[-hw,-hd],[hw,-hd],[hw,hd],[-hw,hd]].map(([x,y])=>[
    building.x+x*c-y*s, building.y+x*s+y*c
  ])
}

function distance(a,b) { return Math.hypot(a.x-b.x,a.y-b.y) }

function generateLayout(kind,count,type,boundary,isInside) {
  const xs=boundary.map(p=>p[0]),ys=boundary.map(p=>p[1])
  const minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys)
  const centerX=(minX+maxX)/2,centerY=(minY+maxY)/2
  const spacing=Math.max(type.width_m,type.depth_m)+10
  const buildings=[]
  const fits=(candidate)=>{
    if(!isInside(candidate)) return false
    const candidateRadius=Math.hypot(candidate.width_m,candidate.depth_m)/2
    return buildings.every(item=>distance(candidate,item)>=candidateRadius+Math.hypot(item.width_m,item.depth_m)/2+4)
  }
  const add=(x,y,rotation)=>{
    const candidate={id:uid(),type:type.id,type_label:type.label,x,y,width_m:type.width_m,
      depth_m:type.depth_m,dwellings:type.dwellings,rotation:(rotation+360)%360}
    if(fits(candidate)) buildings.push(candidate)
  }

  if(kind==='grid') {
    const candidates=[]
    for(let row=-20;row<=20;row++) for(let col=-20;col<=20;col++) {
      candidates.push({x:centerX+col*(type.width_m+10),y:centerY+row*(type.depth_m+10),rank:row*row+col*col})
    }
    candidates.sort((a,b)=>a.rank-b.rank)
    for(const point of candidates) {add(point.x,point.y,0);if(buildings.length>=count)break}
  } else if(kind==='ring') {
    for(let ring=1;ring<=14 && buildings.length<count;ring++) {
      const radius=ring*spacing*1.15
      const slots=Math.max(6,Math.ceil(2*Math.PI*radius/spacing))
      for(let slot=0;slot<slots && buildings.length<count;slot++) {
        const angle=2*Math.PI*slot/slots+(ring%2)*Math.PI/slots
        add(centerX+radius*Math.cos(angle),centerY+radius*Math.sin(angle),angle*180/Math.PI+90)
      }
    }
  } else {
    const goldenAngle=Math.PI*(3-Math.sqrt(5))
    for(let index=0;index<240 && buildings.length<count;index++) {
      const angle=index*goldenAngle
      const radius=spacing*.82*Math.sqrt(index)
      const waveX=Math.sin(index*1.7)*spacing*.18
      const waveY=Math.cos(index*1.3)*spacing*.18
      add(centerX+radius*Math.cos(angle)+waveX,centerY+radius*Math.sin(angle)+waveY,
        angle*180/Math.PI+(index%3-1)*15)
    }
  }
  return buildings.slice(0,count)
}

export default async function(component) {
  const { data, parentElement, setStateValue, setTriggerValue } = component
  const L = await loadLeaflet()
  const mapElement=parentElement.querySelector('#scenario-map')
  const typeSelect=parentElement.querySelector('#building-type')
  if (!mapElement || !typeSelect) return

  const boundary=(data?.boundary?.coordinates?.[0] || []).map(p=>[Number(p[0]),Number(p[1])])
  const types=data?.building_types || []
  const origin=data?.origin || {lat:0,lon:0}
  const latScale=Math.PI*6371008.8/180
  const lonScale=latScale*Math.cos(Number(origin.lat)*Math.PI/180)
  const toLatLng=([x,y])=>L.latLng(Number(origin.lat)+y/latScale,Number(origin.lon)+x/lonScale)
  const toLocal=(latlng)=>[(Number(latlng.lng)-Number(origin.lon))*lonScale,(Number(latlng.lat)-Number(origin.lat))*latScale]
  const boundaryLatLngs=boundary.map(toLatLng)

  let state=instances.get(parentElement)
  const isNew=!state
  const boundaryChanged=state && state.boundaryVersion!==data?.boundary_version
  if (!state) {
    const map=L.map(mapElement,{zoomControl:true,preferCanvas:false})
    map.setView([Number(origin.lat),Number(origin.lon)],15,{animate:false})
    state={map,buildings:clone(data?.buildings),previousBuildings:null,selected:null,drag:null,message:'',boundaryVersion:data?.boundary_version,
      baseLayer:null,gisLayer:null,rasterLayer:null,boundaryLayer:null,buildingLayer:L.layerGroup().addTo(map),suppressView:false}
    instances.set(parentElement,state)
    map.on('click',()=>{state.selected=null; renderBuildings()})
    map.on('moveend zoomend',()=>{
      if(state.suppressView) return
      const center=map.getCenter()
      setStateValue('map_view',{center:[center.lat,center.lng],zoom:map.getZoom()})
    })
  } else if (boundaryChanged) {
    state.buildings=clone(data?.buildings)
    state.previousBuildings=null
    state.selected=null
    state.message=''
    state.boundaryVersion=data?.boundary_version
  }

  const map=state.map
  const selectedBasemap=data?.gis?.basemap==='satellite' ? 'satellite' : 'map'
  const tileUrl=selectedBasemap==='satellite'
    ? 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
    : 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'
  const attribution=selectedBasemap==='satellite'
    ? 'Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics'
    : '© OpenStreetMap contributors'
  if (!state.baseLayer || state.basemap!==selectedBasemap) {
    if(state.baseLayer) map.removeLayer(state.baseLayer)
    state.baseLayer=L.tileLayer(tileUrl,{attribution,maxZoom:20}).addTo(map)
    state.baseLayer.bringToBack()
    state.basemap=selectedBasemap
  }

  if(state.gisLayer) map.removeLayer(state.gisLayer)
  state.gisLayer=L.geoJSON(data?.gis?.features || {type:'FeatureCollection',features:[]},{
    style:(feature)=>({color:feature.properties?.color || '#5c7c71',weight:2,
      fillColor:feature.properties?.fill_color || feature.properties?.color || '#5c7c71',
      fillOpacity:Number(feature.properties?.fill_opacity ?? .12),dashArray:feature.properties?.dash || null}),
    pointToLayer:(feature,latlng)=>L.circleMarker(latlng,{radius:Number(feature.properties?.radius || 5),
      color:'#fff',weight:1.5,fillColor:feature.properties?.color || '#5c7c71',fillOpacity:.95}),
    onEachFeature:(feature,layer)=>{if(feature.properties?.label) layer.bindTooltip(feature.properties.label)}
  }).addTo(map)

  if(state.rasterLayer) {map.removeLayer(state.rasterLayer); state.rasterLayer=null}
  const rasters=data?.gis?.rasters ?? (data?.gis?.raster ? [data.gis.raster] : [])
  state.rasterLayer=L.layerGroup().addTo(map)
  for(const raster of rasters) {
    const [west,south,east,north]=raster.bounds
    L.imageOverlay(raster.url,[[south,west],[north,east]],{
      opacity:Number(raster.opacity ?? .72),interactive:false,zIndex:350,
      attribution:raster.label || ''}).addTo(state.rasterLayer)
  }

  if(state.boundaryLayer) map.removeLayer(state.boundaryLayer)
  state.boundaryLayer=L.polygon(boundaryLatLngs,{color:'#1f6b5c',weight:4,dashArray:'8 5',
    fillColor:'#1f6b5c',fillOpacity:.12,interactive:false}).addTo(map)

  typeSelect.replaceChildren(...types.map(item=>{
    const option=document.createElement('option'); option.value=item.id; option.textContent=item.label; return option
  }))

  function isInside(building) { return corners(building).every(point=>pointInPolygon(point,boundary)) }
  function current() { return state.buildings.find(item=>item.id===state.selected) }
  function updateStatus() {
    const selected=current()
    parentElement.querySelector('#selection-status').textContent=selected
      ? `${selected.type_label} · ${Math.round(selected.width_m)} × ${Math.round(selected.depth_m)} m · ${Math.round(selected.rotation||0)}°`
      : 'Inget hus markerat'
    const outside=state.buildings.filter(item=>!isInside(item)).length
    const countStatus=`${state.buildings.length} hus${outside ? ` · ${outside} utanför området` : ''}`
    parentElement.querySelector('#scenario-status').textContent=state.message ? `${state.message} · ${countStatus}` : countStatus
    parentElement.querySelector('#undo-layout').disabled=!state.previousBuildings
  }
  function renderBuildings() {
    state.buildingLayer.clearLayers()
    state.buildings.forEach((building,index)=>{
      const outside=!isInside(building), selected=building.id===state.selected
      const polygon=L.polygon(corners(building).map(toLatLng),{
        color:selected?'#26343a':'#fff',weight:selected?3:2,
        fillColor:outside?'#b23a3f':(selected?'#d94f55':'#d99039'),fillOpacity:outside ? .75 : .9
      }).addTo(state.buildingLayer)
      L.marker(toLatLng([building.x,building.y]),{interactive:false,
        icon:L.divIcon({className:'building-number',html:String(index+1),iconSize:[16,16]})}).addTo(state.buildingLayer)
      polygon.on('click',(event)=>{L.DomEvent.stopPropagation(event);state.selected=building.id;renderBuildings()})
      polygon.on('mousedown',(event)=>{
        L.DomEvent.stopPropagation(event); L.DomEvent.preventDefault(event)
        state.previousBuildings=null;state.message=''
        state.selected=building.id
        const start=toLocal(event.latlng)
        state.drag={id:building.id,dx:start[0]-building.x,dy:start[1]-building.y}
        map.dragging.disable(); renderBuildings()
      })
    })
    updateStatus()
  }
  map.off('mousemove',state.moveHandler)
  map.off('mouseup',state.upHandler)
  state.moveHandler=(event)=>{
    if(!state.drag) return
    const item=state.buildings.find(value=>value.id===state.drag.id); if(!item) return
    const point=toLocal(event.latlng); item.x=point[0]-state.drag.dx; item.y=point[1]-state.drag.dy
    renderBuildings()
  }
  state.upHandler=()=>{if(!state.drag)return;state.drag=null;map.dragging.enable();renderBuildings()}
  map.on('mousemove',state.moveHandler)
  map.on('mouseup',state.upHandler)

  function mutate(action) { const item=current(); if (!item) return; state.previousBuildings=null;state.message='';action(item);renderBuildings() }
  parentElement.querySelector('#add-building').onclick=()=>{
    const selectedType=types.find(item=>item.id===typeSelect.value) || types[0]; if(!selectedType) return
    let [centerX,centerY]=toLocal(map.getCenter())
    if(!pointInPolygon([centerX,centerY],boundary)) {
      const xs=boundary.map(p=>p[0]),ys=boundary.map(p=>p[1]);centerX=(Math.min(...xs)+Math.max(...xs))/2;centerY=(Math.min(...ys)+Math.max(...ys))/2
    }
    const offset=state.buildings.length*5
    const building={id:uid(),type:selectedType.id,type_label:selectedType.label,x:centerX+offset,y:centerY-offset,
      width_m:selectedType.width_m,depth_m:selectedType.depth_m,dwellings:selectedType.dwellings,rotation:0}
    state.previousBuildings=null;state.buildings.push(building);state.selected=building.id;state.message='';renderBuildings()
  }
  parentElement.querySelector('#rotate-left').onclick=()=>mutate(item=>item.rotation=(item.rotation-15+360)%360)
  parentElement.querySelector('#rotate-right').onclick=()=>mutate(item=>item.rotation=(item.rotation+15)%360)
  parentElement.querySelector('#scale-down').onclick=()=>mutate(item=>{item.width_m=Math.max(4,item.width_m*.9);item.depth_m=Math.max(4,item.depth_m*.9)})
  parentElement.querySelector('#scale-up').onclick=()=>mutate(item=>{item.width_m*=1.1;item.depth_m*=1.1})
  parentElement.querySelector('#duplicate').onclick=()=>{
    const item=current();if(!item)return;const copy={...clone(item),id:uid(),x:item.x+8,y:item.y+8}
    state.previousBuildings=null;state.message='';state.buildings.push(copy);state.selected=copy.id;renderBuildings()
  }
  parentElement.querySelector('#delete').onclick=()=>{
    if(!state.selected)return;state.previousBuildings=null;state.buildings=state.buildings.filter(item=>item.id!==state.selected);state.selected=null;state.message='';renderBuildings()
  }
  parentElement.querySelector('#generate-layout').onclick=()=>{
    const layoutType=parentElement.querySelector('#layout-type').value
    const requested=Math.min(30,Math.max(1,Number(parentElement.querySelector('#layout-count').value)||1))
    const selectedType=types.find(item=>item.id===typeSelect.value)||types[0];if(!selectedType)return
    const generated=generateLayout(layoutType,requested,selectedType,boundary,isInside)
    state.previousBuildings=clone(state.buildings)
    state.buildings=generated;state.selected=generated[0]?.id||null
    const labels={grid:'Rutnät',ring:'Ringar',cluster:'Naturanpassat kluster'}
    state.message=generated.length<requested
      ? `${labels[layoutType]}: ${generated.length} av ${requested} fick plats`
      : `${labels[layoutType]} genererat`
    renderBuildings()
  }
  parentElement.querySelector('#undo-layout').onclick=()=>{
    if(!state.previousBuildings)return
    state.buildings=clone(state.previousBuildings);state.previousBuildings=null;state.selected=null;state.message='Förslaget ångrades';renderBuildings()
  }
  parentElement.querySelector('#analyze').onclick=()=>setTriggerValue('analyzed',clone(state.buildings))

  renderBuildings()
  requestAnimationFrame(()=>{
    map.invalidateSize(false)
    if(isNew || boundaryChanged) {
      state.suppressView=true
      if(isNew && data?.map_view?.center && Number.isFinite(Number(data?.map_view?.zoom))) {
        map.setView(data.map_view.center,Number(data.map_view.zoom),{animate:false})
      } else {
        map.fitBounds(L.latLngBounds(boundaryLatLngs),{padding:[45,45],animate:false,maxZoom:18})
      }
      setTimeout(()=>{state.suppressView=false},0)
    }
  })
}
"""


_SCENARIO_EDITOR = st.components.v2.component(
    "salen_unified_gis_scenario_editor_v5",
    html=EDITOR_HTML,
    css=EDITOR_CSS,
    js=EDITOR_JS,
)


def scenario_editor(
    *,
    boundary: dict[str, Any],
    origin: dict[str, float],
    boundary_version: int,
    buildings: list[dict[str, Any]],
    building_types: list[dict[str, Any]],
    gis: dict[str, Any],
    key: str,
    on_analyzed_change: Callable[[], None],
):
    component_state = st.session_state.get(key, {})
    map_view = getattr(component_state, "map_view", None)
    if map_view is None and isinstance(component_state, dict):
        map_view = component_state.get("map_view")
    return _SCENARIO_EDITOR(
        key=key,
        data={
            "boundary": boundary,
            "origin": origin,
            "boundary_version": boundary_version,
            "buildings": buildings,
            "building_types": building_types,
            "gis": gis,
            "map_view": map_view,
        },
        on_analyzed_change=on_analyzed_change,
        height=710,
    )
