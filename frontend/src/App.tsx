import {Component,lazy,Suspense,useEffect,useRef,useState} from 'react';
import type {ReactNode,FormEvent} from 'react';
import {Link,useLocation,useNavigate} from 'react-router-dom';
import {useQuery,useQueryClient} from '@tanstack/react-query';
import * as Dialog from '@radix-ui/react-dialog';
import {ArrowUpRight,BookOpen,Check,ChevronRight,Command,ExternalLink,LockKeyhole,Menu,Moon,PanelLeftClose,PanelLeftOpen,Search,Sun,X} from 'lucide-react';
import {api,getRuns,setToken,staticOnly} from './data';
import {documentation,pages,resources} from './navigation';
const Overview=lazy(()=>import('./Overview'));
const Explore=lazy(()=>import('./Explore'));
const Review=lazy(()=>import('./Review'));
class Boundary extends Component<{children:ReactNode},{failed:boolean}>{state={failed:false};static getDerivedStateFromError(){return {failed:true}}render(){return this.state.failed?<div className="panel" role="alert"><h2>View unavailable</h2><p>Reload to retry, or select a different workspace page.</p></div>:this.props.children}}
function Palette({open,setOpen}:{open:boolean;setOpen:(open:boolean)=>void}){
 const [q,query]=useState('');const navigate=useNavigate();const matches=pages.filter(p=>(p.label+' '+p.group).toLowerCase().includes(q.trim().toLowerCase()));
 function go(id:string){setOpen(false);query('');navigate('/'+id)}
 return <Dialog.Root open={open} onOpenChange={v=>{setOpen(v);query('')}}><Dialog.Trigger asChild><button className="search-trigger" aria-label="Search workspace"><Search size={16}/><span>Search workspace</span><kbd>⌘ K</kbd></button></Dialog.Trigger><Dialog.Portal><Dialog.Overlay className="overlay"/><Dialog.Content className="palette"><Dialog.Title>Search workspace</Dialog.Title><Dialog.Description>Jump to a workspace page.</Dialog.Description><input autoFocus type="search" aria-label="Search pages" value={q} onChange={e=>query(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&matches[0])go(matches[0].id)}} placeholder="Find a page or workflow…"/><div className="palette-results">{matches.map(p=><button key={p.id} onClick={()=>go(p.id)}><p.icon size={16}/>{p.label}<small>{p.group}</small></button>)}{!matches.length&&<p>No matching pages.</p>}</div><Dialog.Close aria-label="Close search" className="palette-close"><X size={16}/></Dialog.Close></Dialog.Content></Dialog.Portal></Dialog.Root>
}
function Academy(){
 const [q,set]=useState('');const found=resources.filter(r=>(r.name+r.topic).toLowerCase().includes(q.toLowerCase()));return <><div className="eyebrow">RESOURCE LIBRARY</div><h1>Engineering Academy</h1><p className="lede">Field guides and reproducible workflows from the EvalForge documentation.</p><label className="field">Search resources<input type="search" value={q} onChange={e=>set(e.target.value)}/></label><div className="library">{found.map(r=><a className="panel resource" href={documentation+r.path} key={r.path}><r.icon size={20}/><span><small>{r.topic}</small><strong>{r.name}</strong></span><ArrowUpRight size={16}/></a>)}{!found.length&&<p>No matching resources.</p>}</div></>
}
function Settings({demo,change}:{demo:boolean;change:(demo:boolean)=>void}){
 const [token,edit]=useState(''),[error,fail]=useState(''),[busy,wait]=useState(false);
 const active=useRef(true);useEffect(()=>{active.current=true;return()=>{active.current=false}},[]);
 async function connect(e:FormEvent){e.preventDefault();if(busy)return;wait(true);fail('');setToken(token.trim());edit('');try{await api('/review-queue');if(active.current)change(false);else setToken('')}catch(e){setToken('');if(active.current)fail(e instanceof Error?e.message:'Connection failed')}finally{if(active.current)wait(false)}}
 return <><div className="eyebrow">WORKSPACE PREFERENCES</div><h1>Settings</h1><p className="lede">Choose where evaluation evidence comes from.</p><section className="panel connection"><LockKeyhole size={22}/><h2>Workspace connection</h2><p>{demo?'Read-only demonstration · published offline fixture records.':'Connected to your authenticated local EvalForge API.'}</p>{staticOnly?<p>For private runs and persistent review, start EvalForge locally. The public site cannot connect to an API.</p>:demo?<form onSubmit={connect}><label className="field">API token<input type="password" autoComplete="off" required value={token} onChange={e=>edit(e.target.value)}/></label><p className="hint">Use the owner token from your local installation. It stays in memory until you disconnect or reload.</p><button className="primary" disabled={busy}>{busy?'Connecting…':'Connect'}</button></form>:<button onClick={()=>{setToken('');change(true)}}>Disconnect</button>}{error&&<p role="alert">{error}</p>}</section></>
}
type Choice={id:string;label:string};
export default function App(){
 const location=useLocation(),navigate=useNavigate(),cache=useQueryClient(); const id=location.pathname.replace(/^\//,'')||'overview';const current=pages.find(p=>p.id===id);
 const [demo,mode]=useState(true),[selected,select]=useState(''),[collapsed,collapse]=useState(false),[mobile,drawer]=useState(false),[palette,search]=useState(false);
 const [theme,setTheme]=useState(()=>{try{return localStorage.getItem('evalforge-theme')==='light'?'light':'dark'}catch{return 'dark'}});
 const blind=!demo&&['arena','review'].includes(id);
 const visible=useQuery({queryKey:['runs',demo],enabled:!blind&&!['settings','academy'].includes(id),queryFn:({signal})=>getRuns(demo,signal),select:rows=>rows.map(r=>({id:r.id,label:r.config.name})),staleTime:demo?Infinity:30000});
 const protectedRuns=useQuery({queryKey:['selector',demo,true],enabled:blind,queryFn:async({signal}):Promise<Choice[]> =>(await api<{id:string}[]>('/review-queue',undefined,signal)).map(r=>({id:r.id,label:r.id.slice(0,12)}))});
 const options=blind?protectedRuns:visible;
 const runId=options.data?.some(r=>r.id===selected)?selected:options.data?.[0]?.id||'';
 useEffect(()=>{if(blind){cache.removeQueries({predicate:q=>q.queryKey[0]!=='selector'||q.queryKey[2]!==true})}},[blind,cache]);
 useEffect(()=>{document.documentElement.dataset.theme=theme;try{localStorage.setItem('evalforge-theme',theme)}catch{/* disabled storage */}},[theme]);
 useEffect(()=>{document.title=(current?.label||'Not found')+' · EvalForge';drawer(false);window.scrollTo(0,0)},[current,location.search]);
 useEffect(()=>{const key=(e:KeyboardEvent)=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();search(v=>!v)}if(e.key==='Escape')drawer(false)};window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key)},[]);
 function change(d:boolean){cache.clear();select('');mode(d)}
 function pick(r:string){select(r);if(!demo&&!blind)void cache.invalidateQueries({queryKey:['runs',demo]})}
 return <div className={'workspace'+(collapsed?' compact':'')+(mobile?' show-menu':'')}><a className="skip" href="#content" onClick={e=>{e.preventDefault();document.getElementById('content')?.focus()}}>Skip to content</a>
 <aside className="rail"><div className="brand-row"><Link className="brand" to="/overview" aria-label="EvalForge overview"><img src={import.meta.env.BASE_URL+'forge.svg'} width="34" height="34" alt=""/><strong>EvalForge</strong></Link><button className="rail-toggle" onClick={()=>collapse(!collapsed)} aria-label={collapsed?'Expand sidebar':'Collapse sidebar'}>{collapsed?<PanelLeftOpen size={16}/>:<PanelLeftClose size={16}/>}</button><button className="mobile-only" aria-label="Close navigation" onClick={()=>drawer(false)}><X size={18}/></button></div>
 <nav aria-label="Workspace navigation">{['Workspace','Evaluation','Reliability','Resources'].map(group=><div className="nav-group" key={group}><h2>{group}</h2>{pages.filter(p=>p.group===group).map(p=><Link key={p.id} to={'/'+p.id} title={p.label} aria-label={p.label} aria-current={id===p.id?'page':undefined} onClick={()=>drawer(false)}><p.icon size={16}/><span>{p.label}</span></Link>)}</div>)}</nav>
 <Link to="/settings" className="source-badge"><i/><span>{demo?'Read-only demo':'Local API connected'}</span></Link></aside>
 {mobile&&<button className="scrim" aria-label="Dismiss navigation" onClick={()=>drawer(false)}/>}
 <div className="body"><header className="top"><button className="mobile-only" onClick={()=>drawer(!mobile)} aria-label="Open navigation" aria-expanded={mobile}><Menu size={19}/></button><div className="crumb"><span>Workspace</span><ChevronRight size={13}/>{current?.label||'Not found'}</div><div className="tools"><Palette open={palette} setOpen={search}/><button aria-label={'Switch to '+(theme==='light'?'dark':'light')+' theme'} title="Change theme" onClick={()=>setTheme(theme==='dark'?'light':'dark')}>{theme==='dark'?<Sun size={17}/>:<Moon size={17}/>}</button><a href={documentation} title="Documentation" aria-label="Documentation"><BookOpen size={17}/></a></div></header>
 <main id="content" tabIndex={-1}><div className="context-line"><span><i className={'dot '+(!demo?'connected':'')}/>{demo?'Offline fixture workspace':'Private local workspace'}</span>{!['settings','academy'].includes(id)&&options.data?.length?<label>Experiment <select aria-label="Select experiment" value={runId} onChange={e=>pick(e.target.value)}>{options.data.map(r=><option key={r.id} value={r.id}>{r.label}</option>)}</select></label>:null}</div>
 {options.isError&&<p role="alert">Run list unavailable. <button onClick={()=>void options.refetch()}>Retry</button></p>}
 <Boundary key={id+runId+demo}><Suspense fallback={<p role="status">Opening workspace…</p>}>{!current?<><h1>Page not found</h1><Link to="/overview">Back to overview</Link></>:id==='settings'?<Settings demo={demo} change={change}/>:id==='academy'?<Academy/>:id==='overview'?runId?<Overview runId={runId} demo={demo} onRun={r=>{pick(r);navigate('/experiments')}}/>:<><h1>Evaluation overview</h1><p>{options.isPending?'Loading experiments…':'No runs yet.'}</p><Link to="/experiments">Open experiments</Link></>:['arena','review','rubrics'].includes(id)?<Review key={id+runId+demo} page={id} runId={runId} demo={demo}/>:<Explore page={id} runId={runId} demo={demo} onRun={pick}/>}</Suspense></Boundary>
 </main><footer><span>EvalForge / Evaluation workspace</span><a href={documentation}>Documentation <ExternalLink size={12}/></a></footer></div></div>
}
