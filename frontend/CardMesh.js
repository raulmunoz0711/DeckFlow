import {useEffect, useRef, useState} from "react";
import {Platform} from "react-native";

const WIDTH = 460, HEIGHT = 440;
// Nominal geometry (relative units), never inferred card thickness.
const X = 1, Y = 1.4, Z = .026;
const faces = [
  {photo:0,n:[0,0,1],p:[[-X,-Y,Z],[X,-Y,Z],[-X,Y,Z],[X,Y,Z]]},
  {photo:1,n:[0,0,-1],p:[[X,-Y,-Z],[-X,-Y,-Z],[X,Y,-Z],[-X,Y,-Z]]},
  {color:"#cebaa1",n:[1,0,0],p:[[X,-Y,Z],[X,-Y,-Z],[X,Y,Z],[X,Y,-Z]]},
  {color:"#bea888",n:[-1,0,0],p:[[-X,-Y,-Z],[-X,-Y,Z],[-X,Y,-Z],[-X,Y,Z]]},
  {color:"#f2debe",n:[0,-1,0],p:[[-X,-Y,-Z],[X,-Y,-Z],[-X,-Y,Z],[X,-Y,Z]]},
  {color:"#a59077",n:[0,1,0],p:[[-X,Y,Z],[X,Y,Z],[-X,Y,-Z],[X,Y,-Z]]},
];

function warpTriangle(ctx, image, uv, points) {
  const [a,b,c] = uv, [p,q,r] = points;
  const du = b[0]-a[0], dv = b[1]-a[1], eu = c[0]-a[0], ev = c[1]-a[1];
  const det = du*ev-dv*eu;
  const m11=((q[0]-p[0])*ev-(r[0]-p[0])*dv)/det;
  const m12=((q[1]-p[1])*ev-(r[1]-p[1])*dv)/det;
  const m21=((r[0]-p[0])*du-(q[0]-p[0])*eu)/det;
  const m22=((r[1]-p[1])*du-(q[1]-p[1])*eu)/det;
  const center = [(p[0]+q[0]+r[0])/3,(p[1]+q[1]+r[1])/3];
  ctx.save();
  ctx.beginPath();
  points.forEach(([x,y],i) => {
    const dx=x-center[0], dy=y-center[1], spread=.65/Math.max(1,Math.hypot(dx,dy));
    ctx[i ? "lineTo" : "moveTo"](x+dx*spread,y+dy*spread);
  });
  ctx.closePath(); ctx.clip();
  ctx.setTransform(m11,m12,m21,m22,p[0]-m11*a[0]-m21*a[1],p[1]-m12*a[0]-m22*a[1]);
  ctx.drawImage(image,0,0);
  ctx.restore();
}

function render(ctx, images, yaw, pitch) {
  ctx.clearRect(0,0,WIDTH,HEIGHT);
  const a=yaw*Math.PI/180, b=pitch*Math.PI/180;
  function rotate([x,y,z]) {
    const tx=x*Math.cos(a)-z*Math.sin(a), tz=x*Math.sin(a)+z*Math.cos(a);
    return [tx,y*Math.cos(b)-tz*Math.sin(b),y*Math.sin(b)+tz*Math.cos(b)];
  }
  function project(p) {
    const [x,y,z]=rotate(p), k=650/(6-z);
    return [WIDTH/2+x*k,HEIGHT/2+y*k];
  }
  const visible=faces
    .map(face=>({...face,depth:face.p.reduce((sum,p)=>sum+rotate(p)[2],0)/4}))
    .filter(face=>rotate(face.n)[2]*6 > face.n.reduce((sum,axis,i)=>sum+axis*face.p[0][i],0))
    .sort((a,b)=>a.depth-b.depth);
  for (const face of visible) {
    const [tl,tr,bl,br]=face.p;
    function path([a,b,c,d]) {
      ctx.beginPath(); ctx.moveTo(...a); ctx.lineTo(...b); ctx.lineTo(...d); ctx.lineTo(...c); ctx.closePath();
    }
    const outline=face.p.map(project);
    const image=images?.[face.photo];
    if (!image) {
      path(outline);
      ctx.fillStyle=face.color || "#4d463d"; ctx.fill();
      continue;
    }
    const gridPoint=(u,v)=>project(tl.map((x,i)=>x+(tr[i]-x)*u+(bl[i]-x)*v));
    // Small triangles approximate perspective-correct texture interpolation.
    const grid=Array.from({length:13},(_,y)=>Array.from({length:9},(_,x)=>gridPoint(x/8,y/12)));
    ctx.save(); path(outline); ctx.clip();
    for(let y=0;y<12;y++) for(let x=0;x<8;x++) {
      const l=x/8*image.width, r=(x+1)/8*image.width, t=y/12*image.height, b=(y+1)/12*image.height;
      const p=grid[y][x],q=grid[y][x+1],s=grid[y+1][x],w=grid[y+1][x+1];
      warpTriangle(ctx,image,[[l,t],[r,t],[l,b]],[p,q,s]);
      warpTriangle(ctx,image,[[r,t],[r,b],[l,b]],[q,w,s]);
    }
    ctx.restore();
  }
}

function WebMesh({front,back}) {
  const canvas = useRef(null), drag = useRef(null);
  const [images,setImages] = useState(null);
  const [error,setError] = useState(false);
  const [yaw,setYaw] = useState(-14), [pitch,setPitch] = useState(-10);
  useEffect(()=>{
    let active=true;
    setImages(null); setError(false);
    Promise.all([front,back].map(url=>new Promise((resolve,reject)=>{
      const image=new Image();
      image.onload=()=>resolve(image); image.onerror=reject; image.src=url;
    }))).then(results=>{if(active)setImages(results);},()=>{if(active)setError(true);});
    return ()=>{active=false;};
  },[front,back]);
  useEffect(()=>{
    const ctx=canvas.current?.getContext("2d");
    if(!ctx || !images)return;
    const frame=requestAnimationFrame(()=>render(ctx,images,yaw,pitch));
    return ()=>cancelAnimationFrame(frame);
  },[images,yaw,pitch]);
  return <section aria-label="3D card preview" style={{background:"#f7f0e7",border:"1px solid #e4d7c7",borderRadius:14,padding:14,color:"#37281e",font:"14px system-ui,sans-serif"}}>
    <strong>3D card preview</strong>
    <p style={{margin:"6px 0 10px"}}>Drag to inspect both scanned faces on a textured card mesh. Thickness is illustrative, not measured. Grading still uses the captured images.</p>
    {error ? <p role="status">Could not load the scanned card textures.</p> : !images ? <p role="status">Preparing card textures…</p> : null}
    <canvas ref={canvas} width={WIDTH} height={HEIGHT} role="img" aria-label="Rotatable card mesh" style={{display:"block",margin:"auto",width:"100%",maxWidth:340,height:"auto",borderRadius:8,background:"#291f19",touchAction:"none",cursor:drag.current?"grabbing":"grab"}}
      onPointerDown={e=>{drag.current={id:e.pointerId,x:e.clientX,y:e.clientY};e.currentTarget.setPointerCapture(e.pointerId);}}
      onPointerMove={e=>{
        const d=drag.current;
        if(d?.id!==e.pointerId)return;
        const dx=e.clientX-d.x, dy=e.clientY-d.y;
        drag.current={...d,x:e.clientX,y:e.clientY};
        setYaw(value=>((value+dx*.74+180)%360+360)%360-180);
        setPitch(value=>Math.max(-65,Math.min(65,value-dy*.58)));
      }}
      onLostPointerCapture={()=>{drag.current=null;}} />
    <label style={{display:"block",marginTop:10}}>Rotate card<input aria-label="Rotate card" type="range" min="-180" max="180" value={Math.round(yaw)} onChange={e=>setYaw(Number(e.target.value))} style={{display:"block",width:"100%"}} /></label>
    <div style={{display:"flex",gap:8,marginTop:8}}>
      <button type="button" onClick={()=>{setYaw(0);setPitch(0);}}>Front</button>
      <button type="button" onClick={()=>{setYaw(180);setPitch(0);}}>Back</button>
      <button type="button" onClick={()=>{setYaw(-14);setPitch(-10);}}>Reset</button>
    </div>
  </section>;
}

export default function CardMesh(props) {
  return Platform.OS === "web" && props.front && props.back ? <WebMesh {...props} /> : null;
}
