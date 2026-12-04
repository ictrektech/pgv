import { apiUrl, dbxWebBasePath, PGV_APP_PATH, webPath } from '@/lib/common/webPath';
import { remoteVosOAuth } from './remote-vos-oauth';
export let pluginAssetRoot = "";
export const isVos = import.meta.env.VITE_PGV_VOS === '1' || import.meta.env.BASE_URL === PGV_APP_PATH + '/';
type State = {locale?: string; theme?: string; user?: {sub: string; session_expires_at?: number} | null};
type OAuth = {authorize: (p: Record<string,string>)=>Promise<{code:string;state:string}>;token:(p:Record<string,string>)=>Promise<{access_token:string}>};
type Bridge = {api?:{v1000?:{oauth2?:OAuth}};getState?:()=>Promise<State>;broadcast?:{on:(event:string,handler:(state:State)=>void)=>()=>void}};
export async function vosBridge(): Promise<Bridge> {
  for(let i=0;i<100;i++){
    const bridge=(window as Window & {vos_platform?:Bridge}).vos_platform;
    if(bridge)return bridge;
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  throw new Error('请从 VOS 侧栏打开 PGV / Open PGV from VOS');
}
export async function authenticateVosViewer() {
  if(!isVos)return;
  const bridge=await vosBridge(),oauth=bridge.api?.v1000?.oauth2;
  if(!oauth)throw new Error('VOS OAuth bridge unavailable');
  const prefix = dbxWebBasePath().slice(0, -PGV_APP_PATH.length);
  const remote = prefix ? remoteVosOAuth(prefix, 'com.ictrek.pgv', async () => (await bridge.getState?.())?.user) : null;
  let accessToken = await remote?.readToken();
  if (!accessToken) {
    try {
      accessToken = await bridgeToken(oauth);
    } catch (error) {
      if (!remote || !/HTTP 404\b/.test(String(error))) throw error;
      accessToken = await promptRemoteSignin(remote.authorize, (await bridge.getState?.())?.locale);
    }
  }
  const response=await fetch(apiUrl('/api/vos/login'),{method:'POST',credentials:'same-origin',headers:{'content-type':'application/json'},body:JSON.stringify({access_token:accessToken,public_base_path:dbxWebBasePath()})});
  if(!response.ok) {
    remote?.clearToken();
    throw new Error('PGV 需要 VOS 管理员权限 / VOS administrator required');
  }
  const session = await response.json();
  pluginAssetRoot = new URL(webPath(`/plugin-assets/${session.assets}/`), location.origin).href;
}

async function bridgeToken(oauth: OAuth) {
  const encode=(b:Uint8Array)=>btoa(String.fromCharCode(...b)).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
  const random=()=>encode(crypto.getRandomValues(new Uint8Array(32)));
  const verifier=random(),state=random();
  const challenge=encode(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(verifier))));
  const result=await oauth.authorize({client_id:'com.ictrek.pgv',response_type:'code',scope:'openid profile email',state,nonce:random(),code_challenge:challenge,code_challenge_method:'S256'});
  if(result.state!==state)throw new Error('VOS OAuth state mismatch');
  const tokens=await oauth.token({grant_type:'authorization_code',code:result.code,code_verifier:verifier,client_id:'com.ictrek.pgv'});
  return tokens.access_token;
}

function promptRemoteSignin(authorize: () => Promise<string>, locale?: string) {
  const [label, failed] = locale === 'zh-TW' || locale === 'zh-Hant'
    ? ['使用 VOS 登入 PGV', '登入未完成，請重試。']
    : locale?.startsWith('zh') ? ['使用 VOS 登录 PGV', '登录未完成，请重试。']
      : ['Sign in to PGV with VOS', 'Sign-in could not finish. Try again.'];
  const panel = document.createElement('section');
  panel.className = 'flex min-h-screen items-center justify-center gap-4';
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = label;
  button.className = 'rounded border px-4 py-2';
  const status = document.createElement('span');
  status.setAttribute('role', 'status');
  panel.append(button, status);
  document.querySelector('#root')?.replaceChildren(panel);
  return new Promise<string>(resolve => {
    button.onclick = async () => {
      button.disabled = true;
      status.textContent = '';
      try { resolve(await authorize()); panel.remove(); }
      catch { status.textContent = failed; button.disabled = false; }
    };
  });
}
export async function syncVosState(apply:(state:State)=>void|Promise<void>) {
  if(!isVos)return;
  const bridge = await vosBridge();
  const received = new Set<keyof State>();
  const offs = (['locale', 'theme'] as const).map(field =>
    bridge.broadcast?.on(field + '-change', state => {
      if (!state[field]) return;
      received.add(field);
      void apply({ [field]: state[field] });
    }),
  );
  window.addEventListener('pagehide', () => offs.forEach(off => off?.()), { once: true });
  const state = await bridge.getState?.();
  if (state) await apply({
    locale: received.has('locale') ? undefined : state.locale,
    theme: received.has('theme') ? undefined : state.theme,
  });
}
export async function syncVosAppearance(){
  if(!isVos)return;
  const [{localeFromLanguageTag,setLocale},{useTheme}]=await Promise.all([import('@/i18n'),import('@/composables/useTheme')]);
  await syncVosState(async state=>{
    const locale = localeFromLanguageTag(state.locale);
    if (locale) await setLocale(locale);
    if(state.theme)useTheme().setThemeMode(state.theme==='dark'?'dark':'light');
  });
}
