// NEW: Video and 3D grading — real WebGL mesh with captured front/back textures.
import React, { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

export default function CardViewer3D({ model, regions=[] }) {
  const host = useRef(null);
  const controlsRef = useRef(null);
  const overlayRef = useRef(null);
  const [error,setError] = useState("");
  const [show,setShow] = useState(true);
  useEffect(() => {
    if (!host.current || !model) return;
    setError("");
    const container = host.current;
    let renderer, controls, observer, stopped=false;
    const scene = new THREE.Scene();
    const disposables = [];
    try {
      renderer = new THREE.WebGLRenderer({antialias:true,alpha:false});
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1,2));
      renderer.setClearColor(0x14231e);
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      container.appendChild(renderer.domElement);
      const camera = new THREE.PerspectiveCamera(38,1,0.01,20);
      camera.position.set(0.4,0.15,2.7);
      controls = new OrbitControls(camera,renderer.domElement);
      controls.enableDamping = true;
      controls.enablePan = false;
      controls.minDistance = 1.5; controls.maxDistance = 5;
      controlsRef.current = {camera,controls};
      const width=model.width_mm/model.height_mm, height=1, depth=model.thickness_mm/model.height_mm;
      const geometry = new THREE.BoxGeometry(width,height,depth);
      disposables.push(geometry);
      const loader=new THREE.TextureLoader();
      function texture(uri) {
        const t=loader.load(uri,()=>{},undefined,()=>{if(!stopped)setError("Unable to load card texture.");});
        t.colorSpace=THREE.SRGBColorSpace; disposables.push(t); return t;
      }
      const front=texture(model.front_texture), back=texture(model.back_texture);
      const edge=new THREE.MeshBasicMaterial({color:0x777777});
      const frontMat=new THREE.MeshBasicMaterial({map:front});
      const backMat=new THREE.MeshBasicMaterial({map:back});
      disposables.push(edge,frontMat,backMat);
      scene.add(new THREE.Mesh(geometry,[edge,edge,edge,edge,frontMat,backMat]));
      const overlay=new THREE.Group(); overlayRef.current=overlay; scene.add(overlay);
      // Coordinates are normalized to the back image as viewed from behind.
      for (const region of regions.filter(r=>r.side==="back")) {
        const rw=Math.max(.012,region.width*width), rh=Math.max(.012,region.height*height);
        const g=new THREE.PlaneGeometry(rw,rh);
        const m=new THREE.MeshBasicMaterial({color:0xff4433,transparent:true,opacity:.58,depthWrite:false,side:THREE.DoubleSide});
        disposables.push(g,m);
        const patch=new THREE.Mesh(g,m);
        patch.position.set((.5-region.x-region.width/2)*width,(.5-region.y-region.height/2)*height,-depth/2-.001);
        overlay.add(patch);
      }
      function resize(){const w=Math.max(1,container.clientWidth); const h=340;renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();}
      resize(); observer=new ResizeObserver(resize);observer.observe(container);
      renderer.setAnimationLoop(()=>{controls.update();renderer.render(scene,camera);});
    } catch(e){setError(e.message || "WebGL unavailable");}
    return ()=>{stopped=true;observer?.disconnect();renderer?.setAnimationLoop(null);controls?.dispose();disposables.forEach(x=>x.dispose());renderer?.dispose();renderer?.domElement.remove();controlsRef.current=null;overlayRef.current=null;};
  },[model,regions]);
  useEffect(()=>{if(overlayRef.current)overlayRef.current.visible=show;},[show,model,regions]);
  function view(x,y,z){const ref=controlsRef.current;if(!ref)return;ref.camera.position.set(x,y,z);ref.controls.target.set(0,0,0);ref.controls.update();}
  return <div style={{border:"1px solid #ccd5d0",borderRadius:10,padding:10,margin:"12px 0"}}>
    <h3 style={{margin:"0 0 8px"}}>Interactive 3D card</h3>
    <div ref={host} style={{width:"100%",height:340,background:"#14231e",touchAction:"none"}} />
    {error && <p role="alert">{error} — use the 2D inspection below.</p>}
    <div style={{display:"flex",gap:6,flexWrap:"wrap",marginTop:8}}>
      <button onClick={()=>view(0,0,2.7)}>Front</button><button onClick={()=>view(0,0,-2.7)}>Back</button><button onClick={()=>view(2.7,0,0)}>Edge</button><button onClick={()=>setShow(v=>!v)}>{show?"Hide":"Show"} possible wear</button>
    </div>
    <p style={{fontSize:12}}>Drag to rotate, scroll or pinch to zoom. Actual video textures; nominal geometry only. Gray edges are unmeasured. Red regions indicate possible back-border whitening, not verified defects. {regions.length} candidate regions.</p>
  </div>;
}
