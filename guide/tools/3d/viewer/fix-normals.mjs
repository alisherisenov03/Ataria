// Пересчёт нормалей корпуса: взвешивание по углу и площади, острые рёбра сохраняются
import {NodeIO} from '@gltf-transform/core'; import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS); const d=await io.read(process.argv[2]); const COS=Math.cos(32*Math.PI/180);
for(const n of d.getRoot().listNodes()){ if(!['body','base','seat','hub'].includes(n.getName()))continue;
 for(const p of n.getMesh().listPrimitives()){ const P=p.getAttribute('POSITION').getArray(), I=p.getIndices()?p.getIndices().getArray():Uint32Array.from({length:P.length/3},(_,i)=>i);
  const T=I.length/3, fn=new Float64Array(T*3), w=new Float64Array(T*3), map=new Map();
  for(let t=0;t<T;t++){const v=[0,1,2].map(k=>{const i=I[t*3+k];return[P[i*3],P[i*3+1],P[i*3+2]]});const s=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];const e=s(v[1],v[0]),f=s(v[2],v[0]);let c=[e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0]];const l=Math.hypot(...c)||1e-20;for(let k=0;k<3;k++)fn[t*3+k]=c[k]/l;
   for(let k=0;k<3;k++){const a=s(v[(k+1)%3],v[k]),b=s(v[(k+2)%3],v[k]);const ang=Math.acos(Math.max(-1,Math.min(1,(a[0]*b[0]+a[1]*b[1]+a[2]*b[2])/((Math.hypot(...a)*Math.hypot(...b))||1e-20))));w[t*3+k]=l<1e-14?0:ang*l;const key=v[k].map(q=>Math.round(q*2e5)).join();(map.get(key)||map.set(key,[]).get(key)).push(t*3+k);}}
  const NP=new Float32Array(T*9),NN=new Float32Array(T*9);
  for(const L of map.values())for(const c of L){const t=(c/3|0)*3;let x=0,y=0,z=0;for(const q of L){const u=(q/3|0)*3;if(fn[t]*fn[u]+fn[t+1]*fn[u+1]+fn[t+2]*fn[u+2]>COS){x+=fn[u]*w[q];y+=fn[u+1]*w[q];z+=fn[u+2]*w[q]}}const l=Math.hypot(x,y,z);const o=l>1e-18?[x/l,y/l,z/l]:[fn[t],fn[t+1],fn[t+2]];NN.set(o,c*3);const i=I[c]*3;NP.set([P[i],P[i+1],P[i+2]],c*3);}
  p.setIndices(null);for(const s of p.listSemantics())if(!['POSITION','NORMAL'].includes(s))p.setAttribute(s,null);
  const B=d.getRoot().listBuffers()[0];p.setAttribute('POSITION',d.createAccessor().setType('VEC3').setArray(NP).setBuffer(B));p.setAttribute('NORMAL',d.createAccessor().setType('VEC3').setArray(NN).setBuffer(B));console.log(n.getName(),T);
 }}
await io.write(process.argv[3],d);
