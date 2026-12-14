import {useRef,useState} from 'react';
import {guideBox} from './photoAlignment.mjs';
const clamp=n=>Math.max(0,Math.min(1,n));
export default function FaceAlignment({url,side,value,onChange}) {
  const svg=useRef(null),group=useRef(null),drag=useRef(null);
  const [size,setSize]=useState(null),[angle,setAngle]=useState(value?.viewAngle||0),[lens,setLens]=useState(null);
  const corners=value?.corners || [[.12,.08],[.88,.08],[.88,.92],[.12,.92]];
  const name=value?.name || [.19,.13,.81,.24];
  const w=size?.[0]||1,h=size?.[1]||1,r=Math.max(w,h)*.022;
  function point(e){const p=svg.current.createSVGPoint();p.x=e.clientX;p.y=e.clientY;const q=p.matrixTransform(group.current.getScreenCTM().inverse());return [q.x/w,q.y/h];}
  function update(c,n=name,a=angle){onChange({corners:c,name:side==='front'?n:undefined,viewAngle:a});}
  function start(e,kind,i){e.preventDefault();e.currentTarget.setPointerCapture(e.pointerId);drag.current={kind,i,at:point(e),corners:corners.map(p=>[...p]),name:[...name]};if(kind==='corner')setLens(corners[i]);}
  function move(e){const d=drag.current;if(!d)return;const p=point(e);let c=d.corners.map(q=>[...q]),n=[...d.name];if(d.kind==='corner'){c[d.i]=[clamp(d.corners[d.i][0]+p[0]-d.at[0]),clamp(d.corners[d.i][1]+p[1]-d.at[1])];setLens(c[d.i]);}
    else if(d.kind==='nameMove'){const dx=Math.max(-n[0],Math.min(1-n[2],p[0]-d.at[0])),dy=Math.max(-n[1],Math.min(1-n[3],p[1]-d.at[1]));n=[n[0]+dx,n[1]+dy,n[2]+dx,n[3]+dy];}
    else {n[2]=Math.min(1,Math.max(n[0]+.02,n[2]+p[0]-d.at[0]));n[3]=Math.min(1,Math.max(n[1]+.02,n[3]+p[1]-d.at[1]));}
    update(c,n);}
  function end(){drag.current=null;setLens(null);}
  function turn(dir){const a=angle+dir*90;setAngle(a);update(dir===1?[corners[3],...corners.slice(0,3)]:[...corners.slice(1),corners[0]],name,a);}
  const rad=angle*Math.PI/180, vw=Math.abs(w*Math.cos(rad))+Math.abs(h*Math.sin(rad)),vh=Math.abs(w*Math.sin(rad))+Math.abs(h*Math.cos(rad));
  const transform=`rotate(${angle} ${w/2} ${h/2})`;
  const poly=corners.map(([x,y])=>`${x*w},${y*h}`).join(' ');
  const span=Math.max(w,h)*.17;
  const lensX=lens?lens[0]*w:0,lensY=lens?lens[1]*h:0;
  return <div style={{margin:'10px auto',maxWidth:520}}>
    <p style={{margin:'4px 0'}}>Align green corners; hold a dot to see a magnified view. Blue box selects the name.</p>
    <div style={{display:'flex',gap:8,flexWrap:'wrap',alignItems:'center'}}><button type='button' onClick={()=>turn(-1)}>↶ 90°</button><button type='button' onClick={()=>turn(1)}>↷ 90°</button><label>Fine view rotation <input type='range' min='-45' max='45' step='.5' value={angle-Math.round(angle/90)*90} onChange={e=>{const a=Math.round(angle/90)*90+Number(e.target.value);setAngle(a);update(corners,name,a);}}/></label></div>
    {!size&&<img src={url} alt='Loading photo' style={{width:'100%'}} onLoad={e=>{const w=e.currentTarget.naturalWidth,h=e.currentTarget.naturalHeight;setSize([w,h]);if(!value){const g=guideBox(w,h);onChange({corners:[[g.x/w,g.y/h],[(g.x+g.w)/w,g.y/h],[(g.x+g.w)/w,(g.y+g.h)/h],[g.x/w,(g.y+g.h)/h]],...(side==='front'?{name:[(g.x+g.w*.09)/w,(g.y+g.h*.055)/h,(g.x+g.w*.91)/w,(g.y+g.h*.16)/h]}:{})});}}}/>}
    {size&&<div style={{position:'relative',touchAction:'none'}}><svg ref={svg} viewBox={`${(w-vw)/2-r} ${(h-vh)/2-r} ${vw+2*r} ${vh+2*r}`} style={{width:'100%',height:'auto',aspectRatio:`${vw+2*r} / ${vh+2*r}`,display:'block',touchAction:'none',background:'#222'}} onPointerMove={move} onPointerUp={end} onPointerCancel={end} onLostPointerCapture={end}>
      <g ref={group} transform={transform}><image href={url} width={w} height={h}/><polygon points={poly} fill='none' stroke='#43ef91' strokeWidth={r*.22}/>
      {side==='front'&&<><rect x={name[0]*w} y={name[1]*h} width={(name[2]-name[0])*w} height={(name[3]-name[1])*h} fill='#3388ff' fillOpacity='.15' stroke='#3388ff' strokeWidth={r*.22} onPointerDown={e=>start(e,'nameMove')}/><circle cx={name[2]*w} cy={name[3]*h} r={r} fill='#3388ff' stroke='white' onPointerDown={e=>start(e,'nameResize')}/></>}
      {corners.map(([x,y],i)=><g key={i} onPointerDown={e=>start(e,'corner',i)}><circle cx={x*w} cy={y*h} r={r*1.8} fill='transparent'/><circle cx={x*w} cy={y*h} r={r*.65} fill='#43ef91' stroke='#153c28' strokeWidth={r*.12} pointerEvents='none'/></g>)}</g></svg>
      {lens&&<div style={{position:'absolute',top:lens[1]>.5?8:'auto',bottom:lens[1]>.5?'auto':8,right:8,width:140,height:140,border:'2px solid white',borderRadius:12,overflow:'hidden',background:'#222',pointerEvents:'none',boxShadow:'0 2px 12px #0008'}}><svg viewBox={`${lensX-span/2} ${lensY-span/2} ${span} ${span}`} width='140' height='140'><image href={url} width={w} height={h}/><polygon points={poly} fill='none' stroke='#43ef91' strokeWidth={span/100}/><path d={`M${lensX-span*.13} ${lensY}h${span*.26} M${lensX} ${lensY-span*.13}v${span*.26}`} stroke='white' strokeWidth={span/100} fill='none'/></svg></div>}
    </div>}
    <p style={{fontSize:12}}>Fine rotation changes the editing view; the four corners straighten the saved card automatically.</p><button type='button' onClick={()=>onChange(null)}>Use automatic detection instead</button>
  </div>;
}
