import {templateEditor,attributes} from "./attributes.js"
import {choose,operations} from "./operations.js"
import {api,catalog} from "./api.js"
const $=selector=>document.querySelector(selector)
const {section,key}=document.body.dataset
const view=$("#view")
const esc=value=>String(value??"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll('"',"&quot;").replaceAll(">","&gt;")
function report(error){
  $("#error").hidden=false
  $("#error").textContent=error.message; $("#error").scrollIntoView()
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
  const presets=category?await api("templates"):{}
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
    const schema=category&&templateEditor(form,row,presets)
    form.onsubmit=async e=>{
      e.preventDefault()
      await api(resource+(row.id?"/"+row.id:""),row.id?"PATCH":"POST",category?{...fields(form),attribute_schema:schema()}:fields(form))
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
  const catalogRows=await catalog("categories")
  const categories=paths(catalogRows)
  const locations=paths(await catalog("locations"))
  if(key) return detail(categories,locations,catalogRows)
  view.innerHTML=`<div class="actions"><h1>Inventario</h1><a class="primary" href="/inventario/nuevo">＋ Nuevo ítem</a></div>
  <form class="panel grid">${input("name","Buscar por nombre")}
  ${select("category_id","Categoría",categories,null,"Todas")}
  ${select("location_id","Ubicación",locations,null,"Todas")}
  ${select("operational_status","Estado",statuses,null,"Todos")}
  ${select("available","Disponibilidad",{true:"Disponible",false:"Sin unidades libres"},null,"Todas")}
  <details><summary>Más filtros</summary>
  ${input("brand","Marca")}${input("model","Modelo")}${input("tag","Etiqueta")}
  ${input("software","Software")}${input("version","Versión")}${input("attribute","Atributo o valor")}
  ${select("condition","Condición",conditions,null,"Todas")}
  ${select("descendants","Subcategorías y sububicaciones",{false:"Solo selección",true:"Incluir descendientes"})}</details>
  <button>Buscar</button></form><div id="results"></div>`
  const form=$("form")
  let offset=0
  async function search(){
    const params=new URLSearchParams([...new FormData(form)].filter(([,v])=>v))
    const rows=await api("items?limit=21&offset="+offset+"&"+params)
    $("#results").innerHTML=(rows.length?`<div class="table-responsive"><table><thead><tr><th>Ítem</th><th>Cantidad</th><th>Categoría</th><th>Ubicación</th><th>Condición</th><th>Estado</th></tr></thead><tbody>
    ${rows.slice(0,20).map(r=>`<tr><td><a class="link" href="/inventario/${r.id}">${esc(r.name)}</a></td>
    <td class="mono">${Number(r.quantity)} ${esc(r.unit==="unit"?"unidades":r.unit)} ${r.available?"":"· Agotado"}</td>
    <td>${esc(categories[r.category_id])}</td><td>${esc(locations[r.location_id]||"—")}</td>
    <td>${conditions[r.condition]}</td><td><span class="${r.operational_status}">${statuses[r.operational_status]}</span></td></tr>`).join("")}</tbody></table></div>`:"<p>Sin ítems para mostrar.</p>")+
    `<div class="actions"><button id="prev" ${offset?"":"disabled"}>Anterior</button>Página ${offset/20+1}<button id="next" ${rows.length>20?"":"disabled"}>Siguiente</button></div>`
    $("#prev").onclick=()=>{offset-=20;search()}
    $("#next").onclick=()=>{offset+=20;search()}
  }
  form.onsubmit=e=>{e.preventDefault();offset=0;search()}
  await search()
}

async function detail(categories,locations,catalogRows){
  const fresh=key==="nuevo"
  if(!fresh&&!/^[a-f0-9-]{36}$/i.test(key))throw Error("Identificador inválido")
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
  ${input("unit","Unidad",item.unit??"unit","required list=units")}
  <datalist id="units">${Object.entries({unit:"Unidades",g:"Gramos",kg:"Kilogramos",mm:"Milímetros",cm:"Centímetros",m:"Metros",ml:"Mililitros",l:"Litros"}).map(([k,v])=>`<option value="${k}">${v}</option>`).join("")}</datalist>
  ${select("condition","Condición física",conditions,item.condition)}
  ${select("operational_status","Estado operativo",statuses,item.operational_status)}
  ${input("brand","Marca",item.brand)}${input("model","Modelo",item.model)}${input("serial_number","Serie",item.serial_number)}
  ${input("tags","Etiquetas (separadas por coma)",item.tags?.join(", "))}
  ${area("description","Descripción",item.description)}${area("notes","Notas",item.notes)}</div>
  <h2>Atributos técnicos</h2><p>Dejá en blanco lo desconocido. Los campos con * son obligatorios.</p>
  <div id="specs"></div><button type="button" id="add">＋ Añadir atributo</button>
  <div class="actions"><button class="primary">Guardar ficha</button></div></form>
  ${fresh?"<p>Guardá la ficha para adjuntar fotos.</p>":`<h2>Fotografías</h2><div id="photos" class="grid"></div>
  <form id="upload" class="panel"><label>JPEG, PNG o WebP<input type="file" name="file" required accept="image/jpeg,image/png,image/webp"></label> <button>Adjuntar foto</button></form>
  <button id="delete" disabled>Eliminación pendiente del Sprint 04</button>`}`
  const form=$("#item")
  form.elements.category_id.required=true
  const specs=attributes(item,catalogRows,await api("templates"))
  if(!fresh){
    for(const name of ["quantity","location_id","unit","tracking_type"]) form.elements[name].disabled=true
    operations(item,locations,{select,input,area,fields,esc,destroy})
  }
  form.onsubmit=async e=>{
    e.preventDefault()
    const data=fields(form)
    data.tags=(data.tags||"").split(",").map(v=>v.trim()).filter(Boolean)
    data.specifications=specs()
    if(fresh){
      const choice=await choose(data,locations)
      if(!choice)return
      if(choice.merge_id){
        if(!confirm("¿Sumar "+data.quantity+" a "+choice.expected+" "+data.unit+" del registro elegido? Total "+Number((Number(choice.expected)+Number(data.quantity)).toFixed(6))))return
        const saved=await api("items/"+choice.merge_id+"/combine?expected="+choice.expected,"POST",data)
        location.assign("/inventario/"+saved.id)
        return
      }
    }
    const saved=await api(path,fresh?"POST":"PATCH",data)
    location.assign("/inventario/"+saved.id)
  }
  if(fresh)return

  const photos=async()=>{
    const rows=await api(path+"/attachments")
    $("#photos").replaceChildren()
    for(const row of rows){
      const card=document.createElement("div")
      const url="/api/attachments/"+row.id
      card.innerHTML=`<a href="${url}/content"><img class="photo" src="${url}/content" alt="${esc(row.original_filename)}"></a><button type="button">Eliminar foto</button>`
      card.querySelector("a").onclick=event=>{
        event.preventDefault()
        const preview=document.createElement("dialog")
        preview.className="preview"
        preview.append(card.querySelector("img").cloneNode())
        const close=document.createElement("button")
        close.textContent="Cerrar"
        close.onclick=()=>preview.close()
        preview.append(close)
        preview.onclose=()=>preview.remove()
        document.body.append(preview)
        preview.showModal()
      }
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
else if(["categorias","ubicaciones"].includes(section)) hierarchy()
else if(section) import("./access.js").then(m=>m.render(section,view,esc))

document.addEventListener("submit",event=>{
  const form=event.target
  if(form.dataset.busy){event.preventDefault();event.stopImmediatePropagation();return}
  const handler=form.onsubmit
  if(!handler)return
  event.preventDefault()
  event.stopImmediatePropagation()
  form.dataset.busy="1"
  const button=event.submitter
  if(button)button.disabled=true
  Promise.resolve().then(()=>handler.call(form,event)).finally(()=>{
    delete form.dataset.busy
    if(button)button.disabled=false
  })
},true)
