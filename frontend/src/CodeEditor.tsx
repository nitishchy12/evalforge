import {useEffect,useRef} from 'react';
import * as monaco from 'monaco-editor/editor/editor.api.js';
import Worker from 'monaco-editor/editor/editor.worker.js?worker';
self.MonacoEnvironment={getWorker:()=>new Worker()};
export default function CodeEditor({value,language='plaintext',onChange}:{value:string;language?:string;onChange?:(v:string)=>void}){
 const host=useRef<HTMLDivElement>(null),editor=useRef<monaco.editor.IStandaloneCodeEditor|null>(null),cb=useRef(onChange);cb.current=onChange;
 useEffect(()=>{if(!host.current)return;const model=monaco.editor.createModel('',language);
  const ed=monaco.editor.create(host.current,{model,ariaLabel:'Technical evidence',readOnly:!cb.current,automaticLayout:true,minimap:{enabled:false},wordWrap:'on',scrollBeyondLastLine:false,fontSize:13});
  editor.current=ed;const recolor=()=>monaco.editor.setTheme(document.documentElement.dataset.theme==='light'?'vs':'vs-dark');
  recolor();const observer=new MutationObserver(recolor);observer.observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
  const event=ed.onDidChangeModelContent(()=>cb.current?.(ed.getValue()));return()=>{observer.disconnect();event.dispose();ed.dispose();model.dispose();editor.current=null}},[language]);
 useEffect(()=>{if(editor.current&&editor.current.getValue()!==value)editor.current.setValue(value)},[value,language]);return <div ref={host} style={{height:270,minWidth:0}}/>
}
