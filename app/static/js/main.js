import {api,catalog} from "./api.js"
const $=selector=>document.querySelector(selector)
const {section,key}=document.body.dataset
const view=$("#view")
const esc=value=>String(value??"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll('"',"&quot;").replaceAll(">","&gt;")
function report(error){
  $("#error").hidden=false
  $("#error").textContent=error.message
}
window.addEventListener("unhandledrejection",event=>report(event.reason))
function theme(mode){
  document.documentElement.dataset.bsTheme=mode
  $("#theme").textContent=mode==="dark"?"Modo claro":"Modo oscuro"
}
theme(localStorage.theme||"dark")
$("#theme").onclick=()=>theme(localStorage.theme=document.documentElement.dataset.bsTheme==="dark"?"light":"dark")
document.querySelectorAll(".examples button").forEach(button=>button.onclick=()=>{
  $("textarea").value=button.querySelector("span").textContent
  $("textarea").focus()
})

const conditions={unknown:"Desconocida",new:"Nuevo",good:"Bueno",fair:"Regular",poor:"Malo",damaged:"Dañado"}
const statuses={unknown:"Desconocido",operational:"Operativo",defective:"Defectuoso",non_operational:"Fuera de servicio",maintenance:"En mantenimiento",untested:"Sin probar",not_applicable:"No aplica"}
const tracking={individual:"Individual",stock:"Stock",consumable:"Consumible"}
const input=(name,title,value="",attributes="")=>`<label>${title}<input name="${name}" value="${esc(value)}" ${attributes}></label>`
const area=(name,title,value)=>`<label>${title}<textarea name="${name}">${esc(value)}</textarea></label>`
function select(name,title,values,current,blank){
  return `<label>${title}<select name="${name}">${blank?`<option value="">${blank}</option>`:""}${Object.entries(values).map(([id,label])=>`<option value="${id}" ${id===current?"selected":""}>${esc(label)}</option>`).join("")}</select></label>`
}
function paths(rows){
  const lookup=new Map(rows.map(row=>[row.id,row]))
  return Object.fromEntries(rows.map(row=>{
    const names=[]
    for(let node=row;node;node=lookup.get(node.parent_id)) names.unshift(node.name)
    return [row.id,names.join(" / ")]
  }).sort((a,b)=>a[1].localeCompare(b[1],"es")))
}
const fields=form=>Object.fromEntries([...new FormData(form)].map(([k,v])=>[k,v.trim()||null]))
async function destroy(path,url){
  if(confirm("¿Eliminar definitivamente este registro y sus archivos?")){
    await api(path,"DELETE")
    location.assign(url)
  }
}
async function hierarchy(){
  const category=section==="categorias"
  const resource=category?"categories":"locations"
  const title=category?"Categorías":"Ubicaciones"
  const rows=await catalog(resource)
  const names=paths(rows)
  view.innerHTML=`<small>Organización</small><h1>${title}</h1><form class="panel" id="editor"></form><div id="list"></div>`
  const form=$("#editor")
  function edit(row={}){
    const parents={...names}
    delete parents[row.id]
    form.innerHTML=`<h2>${row.id?"Editar":"Crear"}</h2><div class="grid">
      ${input("name","Nombre",row.name,"required")}
      ${category?input("slug","Identificador",row.slug,'required pattern="[a-z0-9]+(-[a-z0-9]+)*"'):""}
      ${select("parent_id","Dentro de",parents,row.parent_id,"Nivel principal")}
      ${input("description","Descripción",row.description)}</div>
      <button class="primary">Guardar</button> ${row.id?'<button type="button">Cancelar</button>':""}`
    if(row.id) form.querySelector('[type="button"]').onclick=()=>edit()
    if(category&&!row.id) form.elements.namedItem("name").oninput=e=>{
      form.elements.slug.value=e.target.value.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"")
    }
    form.onsubmit=async e=>{
      e.preventDefault()
      await api(resource+(row.id?"/"+row.id:""),row.id?"PATCH":"POST",fields(form))
      location.reload()
    }
  }
  edit()
  for(const [id,name] of Object.entries(names)){
    const row=rows.find(r=>r.id===id)
    const line=document.createElement("div")
    line.className="actions panel"
    line.innerHTML=`<div><strong>${esc(name)}</strong><div>${esc(row.description)}</div></div><div><button>Editar</button> <button class="danger">Eliminar</button></div>`
    line.querySelector("button").onclick=()=>{edit(row);form.elements.namedItem("name").focus()}
    line.querySelector(".danger").onclick=()=>destroy(resource+"/"+id,location.pathname)
    $("#list").append(line)
  }
}

async function inventory(){
  const categories=paths(await catalog("categories"))
  const locations=paths(await catalog("locations"))
  if(key) return detail(categories,locations)
  view.innerHTML=`<div class="actions"><h1>Inventario</h1><a class="primary" href="/inventario/nuevo">＋ Nuevo ítem</a></div>
  <form class="panel grid">${input("name","Buscar por nombre")}
  ${select("category_id","Categoría",categories,null,"Todas")}
  ${select("location_id","Ubicación",locations,null,"Todas")}
  ${select("operational_status","Estado",statuses,null,"Todos")}
  ${select("available","Disponibilidad",{true:"Disponible",false:"Agotado"},null,"Todas")}
  <button>Buscar</button></form><div id="results"></div>`
  const form=$("form")
  let offset=0
  async function search(){
    const params=new URLSearchParams([...new FormData(form)].filter(([,v])=>v))
    const rows=await api("items?limit=21&offset="+offset+"&"+params)
    $("#results").innerHTML=(rows.length?`<div class="table-responsive"><table><thead><tr><th>Ítem</th><th>Cantidad</th><th>Categoría</th><th>Ubicación</th><th>Condición</th><th>Estado</th></tr></thead><tbody>
    ${rows.slice(0,20).map(r=>`<tr><td><a class="link" href="/inventario/${r.id}">${esc(r.name)}</a></td>
    <td class="mono">${Number(r.quantity)} ${esc(r.unit)} ${r.available?"":"· Agotado"}</td>
    <td>${esc(categories[r.category_id])}</td><td>${esc(locations[r.location_id]||"—")}</td>
    <td>${conditions[r.condition]}</td><td><span class="${r.operational_status}">${statuses[r.operational_status]}</span></td></tr>`).join("")}</tbody></table></div>`:"<p>Sin ítems para mostrar.</p>")+
    `<div class="actions"><button id="prev" ${offset?"":"disabled"}>Anterior</button>Página ${offset/20+1}<button id="next" ${rows.length>20?"":"disabled"}>Siguiente</button></div>`
    $("#prev").onclick=()=>{offset-=20;search()}
    $("#next").onclick=()=>{offset+=20;search()}
  }
  form.onsubmit=e=>{e.preventDefault();offset=0;search()}
  await search()
}

async function detail(categories,locations){
  const fresh=key==="nuevo"
  const path=fresh?"items":"items/"+key
  const item=fresh?{}:await api(path)
  view.innerHTML=`<a href="/inventario" class="link">← Inventario</a>
  <h1>${fresh?"Nuevo ítem":"Ficha técnica"}</h1>
  <form id="item" class="panel">
  <div class="grid">${input("name","Nombre",item.name,"required")}
  ${select("category_id","Categoría",categories,item.category_id,"Elegí una categoría")}
  ${select("location_id","Ubicación",locations,item.location_id,"Sin definir")}
  ${select("tracking_type","Seguimiento",tracking,item.tracking_type)}
  ${input("quantity","Cantidad",Number(item.quantity??1),'type="number" min="0" step="0.000001" required')}
  ${input("unit","Unidad",item.unit??"unidad","required")}
  ${select("condition","Condición física",conditions,item.condition)}
  ${select("operational_status","Estado operativo",statuses,item.operational_status)}
  ${input("brand","Marca",item.brand)}${input("model","Modelo",item.model)}${input("serial_number","Serie",item.serial_number)}
  ${input("tags","Etiquetas (separadas por coma)",item.tags?.join(", "))}
  ${area("description","Descripción",item.description)}${area("notes","Notas",item.notes)}</div>
  <h2>Atributos técnicos</h2><p>Usá texto o valores JSON. Para conservar un número como texto, escribilo entre comillas.</p>
  <div id="specs"></div><button type="button" id="add">＋ Añadir atributo</button>
  <div class="actions"><button class="primary">Guardar ficha</button></div></form>
  ${fresh?"<p>Guardá la ficha para adjuntar fotos.</p>":`<h2>Fotografías</h2><div id="photos" class="grid"></div>
  <form id="upload" class="panel"><label>JPEG, PNG o WebP<input type="file" name="file" required accept="image/jpeg,image/png,image/webp"></label> <button>Adjuntar foto</button></form>
  <button id="delete" class="danger">Eliminar ítem</button>`}`
  const form=$("#item")
  form.elements.category_id.required=true
  function attribute(name="",value){
    const row=document.createElement("div")
    row.className="attribute"
    row.innerHTML=`<input required aria-label="Atributo" placeholder="Atributo" value="${esc(name)}"><textarea rows="1" aria-label="Valor" placeholder="Valor">${esc(JSON.stringify(value))}</textarea><button type="button" aria-label="Eliminar atributo">×</button>`
    row.querySelector("button").onclick=()=>{if(confirm("¿Quitar este atributo al guardar?"))row.remove()}
    $("#specs").append(row)
  }
  Object.entries(item.specifications||{}).forEach(([k,v])=>attribute(k,v))
  $("#add").onclick=()=>attribute()
  form.onsubmit=async e=>{
    e.preventDefault()
    const data=fields(form)
    data.tags=(data.tags||"").split(",").map(v=>v.trim()).filter(Boolean)
    data.specifications=Object.create(null)
    for(const row of document.querySelectorAll(".attribute")){
      const name=row.querySelector("input").value.trim()
      const value=row.querySelector("textarea").value
      if(!name||name in data.specifications) throw Error("Nombre de atributo vacío o repetido")
      try{data.specifications[name]=JSON.parse(value)}catch{data.specifications[name]=value||null}
    }
    const saved=await api(path,fresh?"POST":"PATCH",data)
    location.assign("/inventario/"+saved.id)
  }
  if(fresh)return
  $("#delete").onclick=()=>destroy(path,"/inventario")
  const photos=async()=>{
    const rows=await api(path+"/attachments")
    $("#photos").replaceChildren()
    for(const row of rows){
      const card=document.createElement("div")
      const url="/api/attachments/"+row.id
      card.innerHTML=`<a href="${url}/content"><img class="photo" src="${url}/content" alt="${esc(row.original_filename)}"></a><button type="button">Eliminar foto</button>`
      card.querySelector("button").onclick=async()=>{
        if(confirm("¿Eliminar definitivamente esta fotografía?")){
          await api("attachments/"+row.id,"DELETE")
          await photos()
        }
      }
      $("#photos").append(card)
    }
  }
  $("#upload").onsubmit=async e=>{
    e.preventDefault()
    await api(path+"/attachments","POST",new FormData(e.target))
    e.target.reset()
    await photos()
  }
  await photos()
}
if(section==="inventario") inventory()
else if(section) hierarchy()
