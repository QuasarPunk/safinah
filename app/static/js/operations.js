import {api} from "./api.js"
const labels={name:"Nombre",category_id:"Categoría",location_id:"Ubicación",brand:"Marca",model:"Modelo",serial_number:"Serie",tracking_type:"Seguimiento",unit:"Unidad",condition:"Condición",operational_status:"Estado",description:"Descripción",specifications:"Atributos",tags:"Etiquetas",notes:"Notas"}
const relations={contains:"Contiene",installed_in:"Instalado en",component_of:"Componente de",connected_to:"Conectado a",accessory_of:"Accesorio de"}
const unitName=x=>x.unit==="unit"?"unidades":x.unit
const quantity=x=>Number(x.quantity)+" "+unitName(x)
export async function choose(data,locations,moving=false){
  const matches=await api("matches?destination="+moving,"POST",data)
  if(!matches.length)return {}
  const dialog=document.createElement("dialog")
  dialog.innerHTML="<h2>Posibles coincidencias</h2><p>Revisá las diferencias antes de continuar.</p>"
  function action(el,label,value){
    const button=document.createElement("button")
    button.textContent=label
    button.onclick=()=>{dialog.choice=value;dialog.close()}
    el.append(button)
  }
  for(const {item,differences,compatible} of matches){
    const row=document.createElement("details")
    const title=document.createElement("summary")
    title.textContent=[item.name,item.serial_number,locations[item.location_id]||"Sin ubicación",quantity(item),item.id.slice(0,8)].filter(Boolean).join(" · ")
    row.append(title)
    for(const field of differences){
      const line=document.createElement("p")
      line.textContent=labels[field]+" · "+JSON.stringify(item[field])+" → "+JSON.stringify(data[field])
      row.append(line)
    }
    if(compatible)action(row,"Sumar a este registro",{merge_id:item.id,expected:item.quantity})
    else if(!differences.length)row.append("Ficha similar. Conservá la identidad del activo.")
    dialog.append(row)
  }
  action(dialog,moving?"Trasladar por separado":"Crear independiente",{independent:true})
  action(dialog,"Cancelar",null)
  document.body.append(dialog)
  dialog.showModal()
  return new Promise(resolve=>dialog.onclose=()=>{dialog.remove();resolve(dialog.choice)})
}
export function operations(item,locations,{select,input,area,fields,esc,destroy}){
  const path="items/"+item.id
  const individual=item.tracking_type==="individual"
  const box=document.createElement("section")
  document.querySelector("#item").after(box)
  box.innerHTML=`<div class="panel"><h2>Existencias</h2><p>Total · ${esc(quantity(item))}　Libres · ${Number(item.free_quantity)}</p>
  <form id="stock" class="grid">${select("action","Operación",individual?{move:"Trasladar"}:{increase:"Añadir",decrease:"Retirar",set:"Ajustar total",move:"Trasladar todo",split:"Trasladar parte"})}
  ${input("quantity","Cantidad en "+esc(unitName(item)),"",'type="number" min="0" step="0.000001" required')}
  ${select("location_id","Destino",locations,null,"Sin ubicación")}<button>Revisar operación</button></form></div>
  ${individual?'<details class="panel" id="software"><summary>Software instalado</summary><p>No ingreses claves ni licencias.</p></details>':""}
  <details class="panel" id="relations"><summary>Componentes y relaciones</summary><p>La cantidad asigna unidades del componente. En blanco, la relación es descriptiva. Las conexiones siempre son descriptivas.</p></details>`
  const stock=box.querySelector("form"),f=stock.elements
  function sync(){
    for(const [el,off] of [[f.quantity,f.action.value==="move"],[f.location_id,!["move","split"].includes(f.action.value)]]){
      el.disabled=off;el.parentElement.hidden=off
    }
  }
  f.action.onchange=sync;sync()
  stock.onsubmit=async event=>{
    event.preventDefault()
    const {action,quantity:amount,location_id}=fields(stock)
    const moving=["move","split"].includes(action)
    const body={expected:item.quantity}
    if(amount!=null)body.quantity=amount
    let destination=""
    if(moving){
      if(location_id===item.location_id)throw Error("Seleccioná otro destino")
      if(action==="split"&&Number(amount)>=Number(item.quantity))throw Error("La parte debe ser menor que el total")
      const {id,available,free_quantity,...proposal}=item
      proposal.location_id=location_id
      const choice=await choose(proposal,locations,true)
      if(!choice)return
      body.location_id=location_id
      body.merge_id=choice.merge_id
      body.independent=choice.independent
      if(choice.expected!=null)body.destination_expected=choice.expected
      destination=" · Destino "+(locations[location_id]||"Sin ubicación")
      if(choice.merge_id)destination+=" · Total en destino "+Number((Number(choice.expected)+Number(amount??item.quantity)).toFixed(6))
    }
    const n=Number(amount??item.quantity)
    const result=action==="set"?n:action==="move"&&!body.merge_id?n:Number(item.quantity)+(action==="increase"?n:-n)
    if(action==="split"&&!(n>0))throw Error("Ingresá una cantidad positiva")
    if(result<0)throw Error("Cantidad insuficiente")
    if(!confirm("Actual "+quantity(item)+" · "+f.action.selectedOptions[0].text+" "+n+" · Resultado en ficha "+Number(result.toFixed(6))+destination+" ¿Confirmar?"))return
    const saved=await api(path+(moving?"/move":"/stock/"+action),"POST",body)
    alert("Guardado · "+quantity(saved.source||saved)+(moving?" · Destino "+quantity(saved.destination):""))
    location.reload()
  }
  async function section(resource){
    const software=resource==="software"
    const host=box.querySelector("#"+resource)
    const rows=await api(path+"/"+resource)
    const form=document.createElement("form")
    host.append(form)
    function edit(row={}){
      const reverse=row.id&&row.target_item_id===item.id
      const other=reverse?row.source_item_id:row.target_item_id
      form.innerHTML=`<div class="grid">${software?input("name","Programa",row.name,"required")+input("vendor","Fabricante",row.vendor)+input("version","Versión",row.version):
        input("search","Buscar recurso")+select("other","Recurso",other?{[other]:reverse?row.source:row.target}:{},other,"Elegí un recurso")+select("direction","Dirección",{out:"Desde esta ficha",in:"Hacia esta ficha"},reverse?"in":"out")+select("relation_type","Relación",relations,row.relation_type)+input("quantity","Cantidad asignada",row.quantity,'type="number" min="0.000001" step="0.000001"')}
        ${area("notes","Notas",row.notes)}</div><button>${row.id?"Actualizar":"Registrar"}</button>`
      if(!software){
        const lookup=form.elements.search,options=form.elements.other
        options.required=true
        lookup.oninput=async()=>{
          const term=lookup.value
          const results=await api("items?limit=50&name="+encodeURIComponent(term))
          if(term!==lookup.value)return
          options.length=1
          for(const r of results)if(r.id!==item.id)options.add(new Option([r.name,r.serial_number,locations[r.location_id],r.id.slice(0,8)].filter(Boolean).join(" · "),r.id))
        }
        if(!other)lookup.oninput()
      }
      form.onsubmit=async event=>{
        event.preventDefault()
        const {search,other,direction,...data}=fields(form)
        if(!software)[data.source_item_id,data.target_item_id]=direction==="in"?[other,item.id]:[item.id,other]
        await api(row.id?resource+"/"+row.id:software?path+"/software":"relations",row.id?"PATCH":"POST",data)
        location.reload()
      }
    }
    edit()
    for(const row of rows){
      const line=document.createElement("div")
      line.className="actions"
      const title=software?[row.name,row.vendor,row.version]:[row.source,relations[row.relation_type],row.target,row.quantity??"Descriptiva"]
      line.innerHTML=`<div>${esc([...title,row.notes].filter(Boolean).join(" · "))}</div><button>Editar</button><button class="danger">Eliminar</button>`
      line.querySelector("button").onclick=()=>{edit(row);form.scrollIntoView()}
      line.querySelector(".danger").onclick=()=>destroy(resource+"/"+row.id,location.pathname)
      host.append(line)
    }
  }
  if(individual)section("software")
  section("relations")
}
