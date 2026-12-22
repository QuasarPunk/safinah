import {api} from "./api.js"

const $ = s => document.querySelector(s)
const send = (path, data) => api(path,"POST",data)
const fields = form => Object.fromEntries(new FormData(form))
const titles = {insert:"Alta",update:"Edición",delete:"Baja",increase:"Reposición",decrease:"Consumo",adjust:"Ajuste",move:"Traslado",merge:"Fusión",split:"División",combine:"Combinación",seed:"Demo",bootstrap:"Inicio",import:"Importación"}
const roleOptions = '<option value="member">Usuario</option><option value="admin">Administrador</option>'
export async function render(section,view,esc){
  if(section==="ingreso"){
    $("#signin").onsubmit=async e=>{
      await send("login",fields(e.target))
      location.replace("/espacios")
    }
    return
  }
  const me=await api("spaces")
  if(me.change)section="perfil"
  if(section==="espacios"){
    $("#spaces").innerHTML=me.spaces.map(w=>`<button class="primary" data-id="${w.id}">${esc(w.name)} · ${w.role==="admin"?"Administrador":"Usuario"}</button>`).join("")||"Sin espacios autorizados"
    for(const button of view.querySelectorAll("[data-id]"))button.onclick=async()=>{
      await send("spaces/"+button.dataset.id)
      location.assign("/inventario")
    }
  }
  if(section==="perfil"){
    view.innerHTML=`<div class="entry panel"><small>${me.change?"Cambiá tu contraseña inicial":"Perfil"}</small><h1>${esc(me.username)}</h1>
    <button id="logout">Cerrar sesión</button>
    <form method="post"><label>Contraseña actual<input name="current" type="password" required autocomplete="current-password"></label>
    <label>Nueva contraseña · mínimo 12 caracteres<input name="password" type="password" minlength="12" required autocomplete="new-password"></label>
    <button class="primary">Cambiar y cerrar sesiones</button></form></div>`
    $("form").onsubmit=async e=>{await send("password",fields(e.target));location.replace("/ingreso")}
  }
  if($("#logout"))$("#logout").onclick=async()=>{await send("logout");location.replace("/ingreso")}
  if(section==="administracion"){
    const members=await api("members")
    view.innerHTML=`<h1>Administración</h1><p>Autorizá solo a personas adultas. Usá identificadores técnicos.</p>
    <form method="post" class="grid panel"><label>Acción<select name="action"><option value="create">Crear cuenta</option><option value="reset">Restablecer contraseña</option><option value="link">Autorizar cuenta existente</option></select></label>
    <label>Usuario<input required name="username" pattern="[A-Za-z0-9_]{3,32}"></label>
    <label>Rol<select name="role">${roleOptions}</select></label>
    <label>Contraseña inicial<input required name="password" type="password" minlength="12" autocomplete="new-password"></label>
    <button class="primary">Autorizar</button></form>
    <h2>Miembros activos</h2>${members.map(m=>`<div class="grid panel" data-user="${esc(m.username)}"><strong>${esc(m.username)}</strong>
    <select aria-label="Rol de ${esc(m.username)}">${roleOptions.replace('value="'+m.role+'"','selected value="'+m.role+'"')}</select>
    <button data-action="role">Guardar rol</button><button class="danger" data-action="revoke">Revocar</button></div>`).join("")}`
    $("[name=action]").onchange=e=>{$("[name=password]").disabled=e.target.value==="link"}
    $("form").onsubmit=async e=>{await send("members",fields(e.target));location.reload()}
    for(const button of view.querySelectorAll("[data-action]"))button.onclick=async()=>{
      const row=button.parentElement
      if(!confirm("¿Confirmar el cambio para "+row.dataset.user+"?"))return
      await send("members",{action:button.dataset.action,username:row.dataset.user,role:row.querySelector("select").value})
      location.reload()
    }
  }
  if(section==="registro"){
    view.innerHTML=`<small>Movimientos · Hora argentina</small><h1>Registro</h1>
    <form class="grid"><label>Usuario<input name="actor"></label><label>Fecha<input type="date" name="day"></label>
    <label>Operación<select name="operation"><option value="">Todas</option>${Object.entries(titles).map(([k,v])=>`<option value="${k}">${v}</option>`).join("")}</select></label>
    <button class="primary">Filtrar</button></form><div id="events"></div><button id="prev">Anterior</button> <button id="next">Siguiente</button>`
    let page=0
    async function load(n){
      const params=new URLSearchParams(fields($("form")))
      if(!params.get("day"))params.delete("day")
      const rows=await api("movements?page="+n+"&"+params)
      page=n
      $("#events").innerHTML=rows.map(m=>`<article class="panel event"><time>${new Date(m.occurred).toLocaleString("es-AR",{timeZone:"America/Argentina/Buenos_Aires"})}</time> · ${esc(m.username)}
      <strong>${esc(titles[m.operation])} · ${esc(m.label)}</strong>
      ${m.changes.quantity?esc(m.changes.quantity.map(v=>v??"–").join(" → ")):""} ${m.changes.agotado?" · Agotado":""}
      </article>`).join("")||"<p>Sin movimientos.</p>"
      $("#prev").disabled=!page
      $("#next").disabled=rows.length<25
    }
    $("form").onsubmit=()=>load(0)
    $("#prev").onclick=()=>load(page-1)
    $("#next").onclick=()=>load(page+1)
    await load(0)
  }
}
