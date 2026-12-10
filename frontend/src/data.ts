import {z} from 'zod';
export const assetBase = import.meta.env.BASE_URL + 'fixtures/';
export const staticOnly = import.meta.env.VITE_STATIC_DEMO === '1';
let credential = '';
export function setToken(value:string){credential=value}
const requestOptions = (signal?:AbortSignal):RequestInit => ({signal,cache:'no-store',redirect:'error',credentials:'omit',referrerPolicy:'no-referrer'});
async function request(path:string,body?:unknown,signal?:AbortSignal) {
  if(staticOnly) throw new Error('This is a read-only public demonstration.');
  if(!/^\/[a-zA-Z0-9]/.test(path)||path.includes('\\')||path.includes('..')) throw new Error('Invalid API path');
  const response=await fetch('/api'+path,{...requestOptions(signal),method:body===undefined?'GET':'POST',headers:{Authorization:'Bearer '+credential,...(body===undefined?{}:{'Content-Type':'application/json'})},body:body===undefined?undefined:JSON.stringify(body)});
  if(!response.ok) {const err=await response.json().catch(()=>null);throw new Error(response.status===401?'Authentication failed. Check your local API token.':('Request '+response.status+': '+(typeof err?.message==='string'?err.message:'The service could not complete this operation.')))}
  return response;
}
export async function api<T>(path:string,body?:unknown,signal?:AbortSignal):Promise<T>{return (await request(path,body,signal)).json()}
export async function apiBlob(path:string,signal?:AbortSignal){return (await request(path,undefined,signal)).blob()}
async function fixture<T>(filename:string,signal?:AbortSignal):Promise<T>{const r=await fetch(assetBase+filename,requestOptions(signal));if(!r.ok) throw new Error('Recorded fixture not available. Rebuild the frontend fixtures.');return r.json()}
const runSchema=z.object({id:z.string(),status:z.string(),created:z.string(),config:z.object({name:z.string(),split:z.string(),a:z.object({model:z.string(),provider:z.string()}).passthrough(),b:z.object({model:z.string(),provider:z.string()}).passthrough()}).passthrough(),provenance:z.record(z.string(),z.any())});
export type Run=z.infer<typeof runSchema>;
export async function getRuns(demo:boolean,signal?:AbortSignal):Promise<Run[]>{return z.array(runSchema).parse(demo?await fixture('runs.json',signal):await api('/experiments',undefined,signal))}
// Report contains heterogeneous verifier evidence and versioned task-specific fields.
export type Report=Record<string,any>;
export async function getReport(runId:string,demo:boolean,signal?:AbortSignal,basis='recorded'):Promise<Report>{
  if(!demo)return api('/experiments/'+encodeURIComponent(runId)+'/report?basis='+encodeURIComponent(basis),undefined,signal);
  const split=({'fba9865f-bd31-49db-b461-4c3d68489b24':'development','0e10a800-6c09-49a3-a841-165f1aafea4f':'heldout',development:'development',heldout:'heldout'} as Record<string,string>)[runId];
  if(!split||basis!=='recorded') throw new Error('No public snapshot for this selection');
  return fixture(split+'.json',signal);
}
