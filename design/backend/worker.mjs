// GitHub App-feedback. Körs separat från Pages. Alla GitHub-hemligheter är Worker Secrets.
const studio = 'https://mormis89.github.io';
const repo = 'mormis89/konsertkalender';
const encoder = new TextEncoder();
const decoder = new TextDecoder();
const b64 = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const unb64 = s => Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0));
const secrets = async env => crypto.subtle.importKey('raw',unb64(env.SESSION_KEY),'AES-GCM',false,['encrypt','decrypt']);
async function seal(env,data){
  const iv=crypto.getRandomValues(new Uint8Array(12));
  const body=await crypto.subtle.encrypt({name:'AES-GCM',iv},await secrets(env),encoder.encode(JSON.stringify(data)));
  return b64(iv)+'.'+b64(body);
}
async function open(env,value,kind){
  const [iv,body,extra]=value.split('.');
  if(!iv||!body||extra)throw Error('session');
  const data=JSON.parse(decoder.decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:unb64(iv)},await secrets(env),unb64(body))));
  if(data.kind!==kind||!(data.exp>Date.now()))throw Error('session');
  return data;
}
const headers = {'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'};
function response(body,status=200,extra={}){
  return new Response(body,{status,headers:{...headers,...extra}});
}
const cors = {'Access-Control-Allow-Origin':studio,'Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Authorization, Content-Type','Vary':'Origin'};
const json = (body,status=200)=>response(JSON.stringify(body),status,{...cors,'Content-Type':'application/json'});
async function github(path,token,options={}){
  return fetch('https://api.github.com'+path,{...options,headers:{Authorization:'Bearer '+token,Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'Riffkalendern-Studio','Content-Type':'application/json'}});
}
// Publicera bara validerade feedbackobjekt. En kommentar är ett versionsspår;
// tidigare kommentarer bevaras även när flera enheter använder samma ärende.
export function validFeedback(data){
  if(data?.version!==2||!data.feedback||typeof data.feedback!=='object'||Array.isArray(data.feedback))return false;
  const entries=Object.entries(data.feedback);
  return entries.length>0&&entries.length<=1000&&entries.every(([key,v])=>/^\d{1,4}$/.test(key)&&v&&typeof v==='object'&&typeof v.comment==='string'&&v.comment.length<=4000&&Number.isInteger(v.rating)&&v.rating>=0&&v.rating<=5&&['active','archived','rejected'].includes(v.state)&&typeof v.favorite==='boolean'&&Array.isArray(v.points)&&v.points.length<=100&&v.points.every(p=>p&&typeof p.target==='string'&&p.target.length<=160&&typeof p.text==='string'&&p.text.length<=2000));
}
export default {async fetch(request,env){
  const url=new URL(request.url);
  try{
    if(!env.CLIENT_ID||!env.CLIENT_SECRET||!env.SESSION_KEY||!env.OWNER_LOGIN||!/^\d+$/.test(env.FEEDBACK_ISSUE||''))return response('Konfiguration saknas',503);
    if(url.pathname==='/login'&&request.method==='GET'){
      const nonce=url.searchParams.get('nonce')||'';
      if(!/^[a-f0-9-]{36}$/.test(nonce))return response('Ogiltig inloggning',400);
      const verifier=b64(crypto.getRandomValues(new Uint8Array(32)));
      const challenge=b64(await crypto.subtle.digest('SHA-256',encoder.encode(verifier)));
      const state=await seal(env,{kind:'state',nonce,verifier,exp:Date.now()+600000});
      const auth=new URL('https://github.com/login/oauth/authorize');
      auth.search=new URLSearchParams({client_id:env.CLIENT_ID,redirect_uri:url.origin+'/callback',state,code_challenge:challenge,code_challenge_method:'S256',allow_signup:'false'}).toString();
      return response(null,302,{Location:auth.href});
    }
    if(url.pathname==='/callback'&&request.method==='GET'){
      const state=await open(env,url.searchParams.get('state')||'','state');
      const code=url.searchParams.get('code');if(!code)return response('Inloggning avbruten',400);
      const tokenRes=await fetch('https://github.com/login/oauth/access_token',{method:'POST',headers:{Accept:'application/json','Content-Type':'application/json'},
        body:JSON.stringify({client_id:env.CLIENT_ID,client_secret:env.CLIENT_SECRET,code,code_verifier:state.verifier,redirect_uri:url.origin+'/callback'})});
      const token=await tokenRes.json();
      if(!tokenRes.ok||typeof token.access_token!=='string')return response('GitHub-inloggning misslyckades',401);
      const userRes=await github('/user',token.access_token);
      const user=await userRes.json();
      if(!userRes.ok||user.login?.toLowerCase()!==env.OWNER_LOGIN.toLowerCase())return response('Endast projektägaren har åtkomst',403);
      const lifetime=Math.min(8*3600,Number(token.expires_in)||3600)-60;
      const session=await seal(env,{kind:'session',token:token.access_token,exp:Date.now()+lifetime*1000});
      const target=studio+'/konsertkalender/design/#'+new URLSearchParams({'riffstudio-session':session,nonce:state.nonce});
      return response(null,303,{Location:target});
    }
    if(url.pathname!=='/feedback'||request.headers.get('Origin')!==studio)return response('Åtkomst nekad',403);
    if(request.method==='OPTIONS')return response(null,204,cors);
    if(request.method!=='POST')return json({error:'method'},405);
    let session;
    try{session=await open(env,(request.headers.get('Authorization')||'').replace(/^Bearer /,''),'session');}
    catch{return json({error:'session'},401);}
    // Begränsa storleken före JSON-tolkning och GitHubs kommentarsgräns.
    const input=await request.text();
    if(encoder.encode(input).length>45000)return json({error:'too large'},413);
    const data=JSON.parse(input);
    if(!validFeedback(data))return json({error:'invalid feedback'},400);
    const escaped=JSON.stringify(data,null,2).replace(/`/g,'\\u0060');
    // GitHub kan rendera omnämnanden utanför kodblock; innehållet stannar i kodblocket.
    const body='Studiofeedback · '+new Date().toISOString()+'\n\n```json\n'+escaped+'\n```';
    if(body.length>60000)return json({error:'too large'},413);
    const posted=await github('/repos/'+repo+'/issues/'+env.FEEDBACK_ISSUE+'/comments',session.token,{method:'POST',body:JSON.stringify({body})});
    if(!posted.ok)return json({error:'GitHub'},posted.status===401?401:502);
    const result=await posted.json();
    return json({url:result.html_url});
  }catch{return url.pathname==='/feedback'?json({error:'request failed'},400):response('Inloggningen kunde inte slutföras',400);}
}};
