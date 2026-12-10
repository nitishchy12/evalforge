import {Activity,BarChart3,BookOpen,Boxes,Braces,ClipboardCheck,Database,FileChartColumn,FlaskConical,GitCompareArrows,Layers3,ListChecks,PanelsTopLeft,Scale,Settings2,ShieldCheck,SlidersHorizontal} from 'lucide-react';
export const pages=[
  {id:'overview',label:'Overview',group:'Workspace',icon:PanelsTopLeft},
  {id:'experiments',label:'Experiments',group:'Workspace',icon:FlaskConical},
  {id:'datasets',label:'Datasets',group:'Workspace',icon:Database},
  {id:'arena',label:'Model Arena',group:'Workspace',icon:Scale},
  {id:'labs',label:'Benchmark labs',group:'Evaluation',icon:Boxes},
  {id:'rubrics',label:'Rubric Studio',group:'Evaluation',icon:SlidersHorizontal},
  {id:'review',label:'Human review',group:'Evaluation',icon:ClipboardCheck},
  {id:'failures',label:'Failure analysis',group:'Reliability',icon:Activity},
  {id:'regression',label:'Regression analysis',group:'Reliability',icon:GitCompareArrows},
  {id:'controls',label:'Verifier controls',group:'Reliability',icon:ShieldCheck},
  {id:'reports',label:'Reports',group:'Resources',icon:FileChartColumn},
  {id:'academy',label:'Engineering Academy',group:'Resources',icon:BookOpen},
  {id:'settings',label:'Settings',group:'Resources',icon:Settings2},
];
export const documentation='https://nitishchy12.github.io/evalforge/';
export const resources=[
 {name:'Getting started',path:'',topic:'Installation',icon:Layers3},
 {name:'Evaluation fundamentals',path:'METHODOLOGY/',topic:'Methodology',icon:BarChart3},
 {name:'Coding benchmark engineering',path:'repo-repair/',topic:'Verifiers',icon:Braces},
 {name:'Rubric design and preference collection',path:'handbook/',topic:'Evaluation',icon:ListChecks},
 {name:'Interview preparation',path:'academy/interviews/',topic:'Field guide',icon:BookOpen},
 {name:'Engineering templates',path:'templates/records/',topic:'Templates',icon:ClipboardCheck},
 {name:'Local security model',path:'SECURITY/',topic:'Operations',icon:ShieldCheck},
 {name:'Python SDK',path:'sdk/',topic:'Integration',icon:Braces},
 {name:'CLI and offline labs',path:'extensions/',topic:'Command line',icon:FlaskConical},
];
