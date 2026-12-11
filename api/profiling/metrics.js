import { profileRequest } from "../../server/trace.js";
export default {
  async fetch(request) {
    if(request.method!=="GET")return new Response(null,{status:405,headers:{Allow:"GET"}});
    const q=new URL(request.url).searchParams;
    const end=Number(q.get("to")??Date.now()),start=Number(q.get("from")??end-86400000);
    if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start<0||end<=start||end-start>86400000)
      return Response.json({error:"Select a window up to 24 hours."},{status:400});
    const params=new URLSearchParams({start,end,macro:1});
    for(const key of ["work","axis","group","currency"])if(q.has(key))params.set(key,q.get(key));
    try{
      const r=await profileRequest("GET",params.toString());
      if(!r.ok)throw Error();
      const data=await r.json();
      if(!data.current?.summary)throw Error();
      return Response.json(data,{headers:{"Cache-Control":"no-store"}});
    }catch{return Response.json({error:"Aggregate measurements unavailable."},{status:503});}
  }
};
