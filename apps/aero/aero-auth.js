// Public Supabase connection. Private provider keys live only in the backend.
import {safeReturnPath,authMessage,withDeadline,rememberReturn,takeReturn,completeOAuth,authReachable} from './auth-flow.js';
const URL_BASE='https://rfjqqixgevlgjeybeedw.supabase.co';
const PUBLIC_KEY='sb_publishable_VsN4Zi5m-oCca-2ZVJ9Ung_r6vv9wHa';
const FUNCTION=URL_BASE+'/functions/v1/rexzen-aero';
let client,clientReady,signInFlight,currentUser=null,loginProblem='';
export const user=()=>currentUser;
export const authError=()=>loginProblem;
const issue=(message,status=503,code='service_unavailable')=>Object.assign(new Error(message),{status,code});
function loadSDK(){if(window.supabase?.createClient)return Promise.resolve();return withDeadline(new Promise((resolve,reject)=>{const script=document.createElement('script');script.src='/assets/apps/aero/vendor/supabase.js';script.onload=()=>window.supabase?.createClient?resolve():reject(issue('The sign-in connection could not load. Please reload Aero.'));script.onerror=()=>reject(issue('The sign-in connection could not load. Check your connection and reload.'));document.head.append(script);}),10000,'Sign-in is taking too long to load. Check your connection and reload Aero.');}
function ensureClient(){if(client)return Promise.resolve(client);return clientReady||=(async()=>{await loadSDK();client=window.supabase.createClient(URL_BASE,PUBLIC_KEY,{auth:{storageKey:'rexzen-aero-auth',flowType:'pkce',persistSession:true,autoRefreshToken:true,detectSessionInUrl:false,lockAcquireTimeout:5000}});return client;})().catch(error=>{clientReady=null;throw error;});}
const storage=kind=>{try{return window[kind];}catch{return null;}};
export const ready=(async()=>{
  await ensureClient();
  const params=new URLSearchParams(location.search);
  if(location.pathname.startsWith('/auth/callback')){
    const result=await completeOAuth(location.href,{exchange:code=>client.auth.exchangeCodeForSession(code),replace:path=>history.replaceState({},'',path),returnTo:takeReturn(storage('sessionStorage'),storage('localStorage'),location.origin)});loginProblem=result?.message||'';
  }
  else loginProblem=authMessage(params.get('auth_error'));
  const {data,error}=await withDeadline(client.auth.getSession(),15000,'Your sign-in is taking too long. Reload Aero or continue with Google again.');if(error)throw issue('Sign-in could not be restored. Continue with Google again.',401,'sign_in_required');currentUser=data.session?.user||null;
  client.auth.onAuthStateChange((event,session)=>{const previous=currentUser?.id;currentUser=session?.user||null;if(previous!==currentUser?.id)setTimeout(()=>document.dispatchEvent(new CustomEvent('aero-auth-changed',{detail:{accountId:currentUser?.id||null}})),0);});
  return currentUser;
})();
export function signIn(returnTo=location.pathname+location.search){
  if(signInFlight)return signInFlight;
  signInFlight=(async()=>{
    if(!await authReachable(URL_BASE))throw issue(authMessage('backend_unreachable'),503,'backend_unreachable');
    await ensureClient();
    await ready.catch(()=>null);
    rememberReturn(safeReturnPath(returnTo,location.origin),storage('sessionStorage'),storage('localStorage'));
    const {error}=await withDeadline(client.auth.signInWithOAuth({
      provider:'google',options:{redirectTo:location.origin+'/auth/callback',scopes:'openid email profile',queryParams:{prompt:'select_account'}},
    }),12000,'Google sign-in could not start. Please try again.');
    if(error)throw issue('Google sign-in could not start. Please try again.',503,'auth_unavailable');
  })().finally(()=>{signInFlight=null;});
  return signInFlight;
}
export async function api(path,data,method,expectedAccount){
  await ready;const result=await withDeadline(client.auth.getSession(),15000,'Your sign-in could not be checked. Continue with Google again.');let session=result.data?.session;
  if(path==='/api/session'&&!session)return{authenticated:false,user:null,models:{luna:'Everyday reasoning',sol:'Deeper / vision reasoning'}};
  if(path==='/api/logout'){const {error}=await client.auth.signOut();if(error)throw issue('Sign-out could not complete. Please try again.');return{ok:true};}
  if(!session)throw issue('Sign in with Google to open your workspace.',401,'sign_in_required');
  if(expectedAccount&&session.user.id!==expectedAccount)throw issue('Your account changed. Reload Aero before continuing.',409,'account_changed');
  const expected=expectedAccount||session.user.id;
  const dispatch=async token=>{try{return await fetch(FUNCTION+path,{method:method||(data===undefined?'GET':'POST'),headers:{Authorization:'Bearer '+token,apikey:PUBLIC_KEY,'Content-Type':'application/json','X-Aero-Account':expected},body:data===undefined?undefined:JSON.stringify(data),cache:'no-store',signal:AbortSignal.timeout(65000)});}catch(error){const writing=data!==undefined||method&&!['GET','HEAD'].includes(method);if(['TimeoutError','AbortError'].includes(error?.name))throw issue(writing?'The connection took too long. Reload Aero to check whether your change was saved before trying again.':'Aero took too long to respond. Check your connection and reload.',504,'request_timed_out');throw issue(writing?'The connection was interrupted. Reload Aero to check whether your change was saved before trying again.':'Aero could not be reached. Check your connection and reload.',503,'network_unavailable');}};
  let response=await dispatch(session.access_token);
  if(response.status===401){const refresh=await withDeadline(client.auth.refreshSession(),20000,'Your session could not refresh. Continue with Google again.');session=refresh.data?.session;if(refresh.error||!session)throw issue('Your session expired. Sign in again.',401,'sign_in_required');if(session.user.id!==expected)throw issue('Your account changed. Reload Aero.',409,'account_changed');response=await dispatch(session.access_token);}
  let payload;try{payload=await response.json();}catch{throw issue('Aero returned an unreadable response. Please refresh before retrying.');}
  if(!response.ok)throw issue(payload.error?.message||'This action could not complete.',response.status,payload.error?.code);
  const latest=await withDeadline(client.auth.getSession(),15000,'Your sign-in could not be checked. Please reload Aero.');if(latest.data?.session?.user.id!==expected)throw issue('Your account changed while this action was running. Reload Aero.',409,'account_changed');
  return payload;
}
document.addEventListener('click',event=>{const link=event.target.closest('a[href^="/auth/google"]');if(!link)return;event.preventDefault();const target=new URL(link.href).searchParams.get('returnTo')||location.pathname+location.search;signIn(target).catch(error=>{const el=document.querySelector('#notice');if(el){el.textContent=error.message;el.hidden=false;el.classList.add('error');}});});
if(location.pathname.startsWith('/auth/google'))signIn(new URLSearchParams(location.search).get('returnTo')||'/aero/').catch(error=>{
  const code=error?.code==='backend_unreachable'?'backend_unreachable':'auth_unavailable';
  location.replace('/aero/?auth_error='+code);
});
