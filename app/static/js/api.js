export async function api(path, method="GET", data) {
  const files = data instanceof FormData
  const response = await fetch("/api/"+path, {
    method, headers: {"X-Safinah":"1","Idempotency-Key":crypto.randomUUID(),"X-Space":document.body.dataset.space||"",...(files ? {} : {"Content-Type":"application/json"})},
    body: files ? data : JSON.stringify(data)
  })
  if(response.status===401 && path!=="login")location.assign("/ingreso")
  if(response.status===403 && document.body.dataset.space)location.assign("/espacios")
  if(response.status===204) return
  const result=await response.json()
  if(!response.ok) throw Error(Array.isArray(result.detail)
    ? result.detail.map(e=>e.loc.at(-1)+" · "+e.msg).join(" / ") : result.detail)
  return result
}

export async function catalog(path){
  const rows=[]
  while(true){
    const page=await api(path+"?limit=200&offset="+rows.length)
    rows.push(...page)
    if(page.length<200) return rows
  }
}
