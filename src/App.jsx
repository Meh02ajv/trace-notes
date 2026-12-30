import { useCallback,useEffect,useState } from 'react'
import { AppShell } from './components/AppShell'
import { Dashboard } from './components/Dashboard'
import { SessionView } from './components/SessionView'
import { LiveRecording } from './components/LiveRecording'
import { LibraryView } from './components/LibraryView'
import { SettingsView } from './components/SettingsView'
import { PublicPage } from './components/PublicPages'
import { ProcessingView } from './components/ProcessingView'
import { StudyView } from './components/StudyView'
import { UploadDialog } from './components/UploadDialog'
import { PreflightDialog } from './components/PreflightDialog'
import { api,toUiSession } from './api'
import { pendingChunks,deleteChunk } from './recordingStore'
import { useRoute } from './router'

const publicTypes={'/':'landing','/pricing':'pricing','/privacy':'privacy','/terms':'terms','/cookies':'cookies','/consent':'consent','/signup':'signup','/login':'login','/trial':'trial'}
export function App(){
 const [route,navigate]=useRoute(),[theme,setTheme]=useState(()=>localStorage.getItem('theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light')),[locale,setLocale]=useState(()=>localStorage.getItem('locale')||'en'),[user,setUser]=useState(null),[workspaces,setWorkspaces]=useState([]),[workspaceId,setWorkspaceId]=useState(null),[sessions,setSessions]=useState([]),[state,setState]=useState('loading'),[error,setError]=useState(''),[session,setSession]=useState(null),[dialog,setDialog]=useState(null)
 useEffect(()=>{document.documentElement.dataset.theme=theme;localStorage.setItem('theme',theme)},[theme])
 useEffect(()=>{document.documentElement.lang=locale;localStorage.setItem('locale',locale)},[locale])
 const loadAccount=useCallback(async()=>{try{const [person,spaces,preferences]=await Promise.all([api.me(),api.workspaces(),api.settings()]);setUser(person);setWorkspaces(spaces);setWorkspaceId(current=>current&&spaces.some(w=>w.id===current)?current:spaces[0]?.id||null);setLocale(preferences.interface_language||person.locale||'en');setError('')}catch(e){setError(e.message);setState('error')}},[])
 useEffect(()=>{api.me().then(person=>{setUser(person);return Promise.all([api.workspaces(),api.settings()])}).then(([spaces,preferences])=>{setWorkspaces(spaces);setWorkspaceId(current=>current&&spaces.some(w=>w.id===current)?current:spaces[0]?.id||null);setLocale(preferences.interface_language||'en');setError('')}).catch(e=>{setError(e.message);setState('error')})},[])
 useEffect(()=>{if(!workspaceId)return;api.sessions('','',workspaceId).then(items=>{setSessions(items.map(toUiSession));setState('connected');setError('')}).catch(e=>{setSessions([]);setState('error');setError(e.message)})},[workspaceId])
 useEffect(()=>{if(!workspaceId||!sessions.some(s=>s.status==='Processing'))return;const id=setInterval(()=>{api.sessions('','',workspaceId).then(items=>{setSessions(items.map(toUiSession));setState('connected');setError('')}).catch(()=>{});api.workspaces().then(setWorkspaces).catch(()=>{})},4000);return()=>clearInterval(id)},[workspaceId,sessions])
  useEffect(()=>{const [,kind,id]=route.split('/');if(!['session','processing','record','study'].includes(kind)||!id||String(session?.id)===id)return;(kind==='record'?api.resumeSession(id):api.session(id)).then(d=>setSession({...toUiSession(d),...d})).catch(()=>navigate('/app'))},[route,session?.id,navigate])
 const activeWorkspace=workspaces.find(w=>w.id===workspaceId)
 const refresh=()=>workspaceId&&api.sessions('','',workspaceId).then(items=>{setSessions(items.map(toUiSession));setState('connected');setError('')}).catch(e=>setError(e.message))
 const openSession=async s=>{try{const detail=await api.session(s.id);setSession({...toUiSession(detail),...detail});navigate(detail.status==='Ready'?`/session/${s.id}`:`/processing/${s.id}`)}catch(e){setError(e.message)}}
 const resumeSession=async s=>{try{const detail=await api.resumeSession(s.id);const value={...toUiSession(detail),...detail};setSession(value);navigate(`/record/${s.id}`)}catch(e){setError(e.message)}}
 const discardInterrupted=async s=>{try{for(const c of await pendingChunks(s.id)){if(s.status==='Interrupted')await api.resumeSession(s.id);await api.uploadChunk(s.id,c.blob,c.sequence);await deleteChunk(s.id,c.sequence);s={...s,status:'Recording'}}await api.stopSession(s.id,s.duration_seconds||0);refresh()}catch(e){setError(e.message)}}
 const upload=async(file,consent)=>{const created=await api.upload({file,workspace_id:workspaceId,title:file.name.replace(/\.[^.]+$/,''),folder:'Uploads',language_in:'Auto-detect',language_out:locale==='fr'?'French':'English',consent_confirmed:consent,consent_policy_version:'2026-12-11'});setSession(toUiSession(created));setSessions(x=>[toUiSession(created),...x]);navigate(`/processing/${created.id}`)}
 const start=async payload=>{const created=await api.createSession({...payload,workspace_id:workspaceId,folder:'Live recordings',source:'live'});setSession(toUiSession(created));navigate(`/record/${created.id}`)}
 const authComplete=result=>{api.setApiKey(result.api_key);location.hash='/app';location.reload()}
 const logout=async()=>{try{await api.logout()}finally{api.clearApiKey();location.hash='/login';location.reload()}}
 if(publicTypes[route])return <PublicPage type={publicTypes[route]} navigate={navigate} onAuth={authComplete} locale={locale} setLocale={setLocale}/>
 if(/^\/(session|processing|record|study)\//.test(route)&&String(session?.id)!==route.split('/')[2])return <main className="page-container" role="status">Loading session…</main>
 if(route.startsWith('/study/'))return <StudyView session={session} navigate={navigate}/>
 if(route.startsWith('/session/'))return <SessionView key={session.id} session={session} onBack={()=>navigate('/app')} onSessionChange={updated=>setSession({...session,...updated})}/>
 if(route.startsWith('/processing/'))return <ProcessingView key={session.id} session={session} onReady={d=>{setSession({...toUiSession(d),...d});refresh();navigate(`/session/${d.id}`)}} onBack={()=>navigate('/app')}/>
 if(route.startsWith('/record/'))return <LiveRecording session={session} onStop={()=>navigate(`/processing/${session?.id}`)}/>
 if(!['/app','/library','/settings'].includes(route))return <PublicPage type="404" navigate={navigate} locale={locale} setLocale={setLocale}/>
 const page=route==='/library'?'library':route==='/settings'?'settings':'dashboard',setPage=p=>navigate(p==='dashboard'?'/app':`/${p}`)
 return <><AppShell page={page} setPage={setPage} theme={theme} setTheme={setTheme} workspaces={workspaces} workspaceId={workspaceId} setWorkspaceId={setWorkspaceId} onRecord={()=>setDialog('record')} user={user} locale={locale} onLogout={logout}>
  {error&&<div className="api-error" role="alert"><strong>Account or backend unavailable.</strong> {error} <button onClick={loadAccount}>Try again</button></div>}
  {page==='dashboard'&&<Dashboard user={user} workspace={activeWorkspace} sessions={sessions} apiState={state} onUpload={()=>setDialog('upload')} onRecord={()=>setDialog('record')} onSession={openSession} onResume={resumeSession} onDiscard={discardInterrupted} locale={locale} onBilling={()=>navigate('/settings')}/>} 
  {page==='library'&&<LibraryView workspace={activeWorkspace} sessions={sessions} onSession={openSession}/>} 
  {page==='settings'&&<SettingsView user={user} workspace={activeWorkspace} onLocaleChange={setLocale}/>} 
 </AppShell>{dialog==='upload'&&<UploadDialog onClose={()=>setDialog(null)} onSubmit={upload}/>} {dialog==='record'&&<PreflightDialog onClose={()=>setDialog(null)} onStart={start}/>}</>
}
