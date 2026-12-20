const types={text:"Texto",integer:"Entero",decimal:"Decimal",boolean:"Sí / no",select:"Selección",list:"Lista"}
function control(tag,placeholder,value=""){
  const el=document.createElement(tag)
  el.placeholder=placeholder
  el.setAttribute("aria-label",placeholder)
  el.value=value??""
  return el
}
function choice(options,current,title){
  const el=control("select",title)
  for(const [value,label] of Object.entries(options)) el.add(new Option(label,value,false,current===value))
  return el
}
function button(label,callback){
  const el=document.createElement("button")
  el.type="button"
  el.textContent=label
  el.onclick=callback
  return el
}
function remove(row){
  return button("Quitar",()=>{if(confirm("¿Quitar el atributo al guardar?"))row.remove()})
}
function collect(container){
  const data=Object.create(null)
  for(const row of container.children){
    const [key,value]=row.read()
    if(!key||key in data)throw Error("Clave de atributo vacía o repetida")
    if(value!==undefined)data[key]=value
  }
  return data
}
export function templateEditor(form,category,presets){
  const panel=document.createElement("details")
  panel.innerHTML="<summary>Plantilla de atributos</summary><p>Elegí una base o configurá tus campos. Separá las opciones con |.</p>"
  const picker=choice({"":"Elegí una base",...Object.fromEntries(Object.keys(presets).map(k=>[k,k.replaceAll("-"," ")]))},"","Plantilla")
  const rows=document.createElement("div")
  function add(key="",spec={}){
    const row=document.createElement("div")
    row.className="grid panel"
    const name=control("input","Clave",key), label=control("input","Etiqueta",spec.label)
    const type=choice(types,spec.type,"Tipo"),unit=control("input","Unidad técnica",spec.unit)
    const description=control("input","Descripción",spec.description)
    const values=control("input","Opciones",spec.values?.join("|"))
    const required=choice({false:"Opcional",true:"Obligatorio"},String(!!spec.required),"Obligatorio")
    row.append(name,label,type,unit,description,values,required,remove(row))
    row.read=()=>[name.value.trim(),{label:label.value,type:type.value,unit:unit.value||null,description:description.value||null,values:values.value.split("|").map(x=>x.trim()).filter(Boolean),required:required.value==="true"}]
    rows.append(row)
  }
  function load(schema){
    rows.replaceChildren()
    for(const [k,v] of Object.entries(schema||{}))add(k,v)
  }
  load(category.attribute_schema??presets[category.slug])
  picker.onchange=()=>{if(picker.value&&(!rows.childElementCount||confirm("¿Reemplazar la plantilla del formulario?")))load(presets[picker.value])}
  panel.append(picker,rows,button("＋ Definir atributo",()=>add()))
  form.querySelector(".primary").before(panel)
  return ()=>panel.open||category.attribute_schema!=null||rows.childElementCount?collect(rows):null
}

export function attributes(item,categories,presets){
  const area=document.querySelector("#specs")
  const category=document.querySelector("#item [name=category_id]")
  function add(key="",value,spec){
    const row=document.createElement("div")
    row.className="attribute"
    const label=control("input","Atributo",key)
    const title=document.createElement("label")
    const kind=spec?.type||"text"
    if(spec)title.textContent=spec.label+(spec.unit?" ("+spec.unit+")":"")+(spec.required?" *":"")+(spec.description?" · "+spec.description:"")
    else title.append(label)
    const raw=Array.isArray(value)?value.join(", "):typeof value==="object"?JSON.stringify(value):String(value??"")
    let field=control("input",kind==="list"?"Valores separados por coma":"Valor",raw)
    if(["boolean","select"].includes(kind)){
      const allowed=kind==="boolean"?{true:"Sí",false:"No"}:Object.fromEntries(spec.values.map(x=>[x,x]))
      if(raw&&!Object.hasOwn(allowed,raw))allowed[raw]=raw
      field=choice({"":"Sin definir",...allowed},raw,spec.label)
    }else if(["decimal","integer"].includes(kind)&&(!raw||Number.isFinite(Number(raw)))){
      field.type="number"
      field.step=kind==="integer"?"1":"any"
    }
    field.required=!!spec?.required
    row.append(title,field,remove(row))
    row.read=()=>{
      const v=field.value
      let result
      if(v===raw&&value!==undefined)result=value
      else if(v!=="")result=kind==="list"?v.split(",").map(x=>x.trim()):kind==="boolean"?v==="true":["integer","decimal"].includes(kind)?Number(v):v
      return [label.value.trim(),result]
    }
    area.append(row)
  }
  function load(current){
    const c=categories.find(c=>c.id===category.value)
    const schema=c?.attribute_schema??presets[c?.slug]??{}
    area.replaceChildren()
    for(const [key,spec] of Object.entries(schema))add(key,Object.hasOwn(current,key)?current[key]:undefined,spec)
    for(const [key,value] of Object.entries(current))if(!Object.hasOwn(schema,key))add(key,value)
  }
  load(item.specifications||{})
  category.onchange=()=>load(collect(area))
  document.querySelector("#add").onclick=()=>add()
  return ()=>collect(area)
}
