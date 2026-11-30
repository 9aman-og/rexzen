const routes=new Set(['/aero/','/aero/assistant/','/aero/today/','/aero/spaces/','/aero/calendar/','/aero/memory/','/aero/library/','/aero/models/','/aero/controls/','/aero/work/','/aero/context/','/aero/graph/','/aero/ask/','/aero/journal/','/aero/personal/','/aero/settings/','/aero/download/']);
export function safeReturnPath(value,origin='https://rexzen.si'){
  if(typeof value!=='string'||value.length>1200||!value.startsWith('/')||value.startsWith('//')||value.includes('\\'))return'/aero/';
  try{const u=new URL(value,origin),path=u.pathname.endsWith('/')?u.pathname:u.pathname+'/';if(u.origin!==origin)return'/aero/';if(['/aerobook/','/aerobook.html/','/aero/notebooks/'].includes(path))return'/aero/controls/';if(!routes.has(path))return'/aero/';for(const key of ['code','state','access_token','refresh_token','auth_error','error','error_description'])u.searchParams.delete(key);return path+u.search;}catch{return'/aero/';}
}
export function authMessage(code){return({sign_in_cancelled:'Google sign-in was cancelled. You can try again whenever you’re ready.',login_expired:'That sign-in has expired. Continue with Google to start a fresh sign-in.',login_browser_changed:'Start sign-in again in this browser or installed Aero app. The previous sign-in could not be matched safely.',backend_unreachable:'Aero sign-in is temporarily unavailable. You can use Aero Local without signing in.',auth_unavailable:'Google sign-in could not start. Check your connection and try again.'})[code]||'';}
export async function withDeadline(promise,ms,message){let timer;try{return await Promise.race([promise,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Object.assign(new Error(message),{code:'auth_timeout'})),ms);})]);}finally{clearTimeout(timer);}}
export function rememberReturn(path,session,local,now=Date.now()){
  try{session?.setItem('aero-return-to',path);}catch{}
  try{local?.setItem('aero-login-return',JSON.stringify({path,at:now}));}catch{}
}
export function takeReturn(session,local,origin,now=Date.now()){
  let path;try{path=session?.getItem('aero-return-to');session?.removeItem('aero-return-to');}catch{}
  try{const backup=JSON.parse(local?.getItem('aero-login-return')||'null');local?.removeItem('aero-login-return');if(!path&&backup&&Number.isFinite(backup.at)&&now-backup.at>=0&&now-backup.at<15*60*1000)path=backup.path;}catch{}
  return safeReturnPath(path,origin);
}
export async function completeOAuth(url,{exchange,replace,returnTo,timeout=20000}){
  const u=new URL(url);if(!u.pathname.startsWith('/auth/callback'))return null;
  const code=u.searchParams.get('code'),providerError=u.searchParams.get('error');
  // Remove one-time credentials before loading the workspace or waiting on the network.
  replace('/auth/callback/');let errorCode='';
  if(providerError)errorCode=providerError==='access_denied'?'sign_in_cancelled':'login_expired';
  else if(code){try{const result=await withDeadline(exchange(code),timeout,'Google took too long to finish sign-in. Please try again.');if(result?.error)errorCode=/verifier|flow_state|pkce/i.test(result.error.code+' '+result.error.message)?'login_browser_changed':'login_expired';}catch{errorCode='login_expired';}}
  const path=safeReturnPath(returnTo,u.origin);replace(errorCode?path+(path.includes('?')?'&':'?')+'auth_error='+errorCode:path);
  return{path,errorCode,message:authMessage(errorCode)};
}

// Check only whether the same hosted auth origin can be reached. A no-CORS
// response is intentionally opaque: the browser still rejects DNS/TLS failures.
export async function authReachable(base, request=fetch, timeout=4400){
  try {
    await withDeadline(
      request(new URL('/auth/v1/health',base),{
        method:'GET',mode:'no-cors',cache:'no-store',credentials:'omit',
        signal:AbortSignal.timeout(timeout),
      }),timeout,'Aero sign-in service could not be reached.',
    );
    return true;
  }catch{
    return false;
  }
}
