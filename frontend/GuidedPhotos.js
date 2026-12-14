import {useEffect,useRef,useState} from "react";
import FaceAlignment from "./FaceAlignment";
import {Platform} from "react-native";
import {alignedCorners,guideBox,nextSteady} from "./photoAlignment.mjs";

const views = [
  ["front","Front","Keep the card upright and line up all four corners. Use the dashed boxes for the name and the attacks/energy area. Layouts vary, so match the outer frame first."],
  ["back","Back","Line up all four corners, with the Poké Ball in the middle and the Pokémon logo upright."],
  ["edge_left","Left edge","With the front facing you, find the left edge. Turn the card edge-on and line up the entire edge horizontally."],
  ["edge_right","Right edge","With the front facing you, find the right edge. Turn the card edge-on and line up the entire edge horizontally."],
];
const btn = {padding:"10px 14px",borderRadius:9,border:"1px solid #947052",background:"#fffaf3",color:"#37281e",font:"inherit",fontWeight:700};

function Overlay({size, index, ready}) {
  const [width,height]=size;
  const {x,y,w,h}=guideBox(width,height);
  return <svg viewBox={`0 0 ${width} ${height}`} aria-hidden="true" style={{position:"absolute",inset:0,width:"100%",height:"100%",pointerEvents:"none"}}>
    <g fill="none" stroke="#15120c" strokeWidth="6">
      {index<2 ? <rect x={x} y={y} width={w} height={h} rx={w*.05} vectorEffect="non-scaling-stroke" /> : <path d={`M ${width*.11} ${height*.46} v ${height*.08} M ${width*.89} ${height*.46} v ${height*.08} M ${width*.11} ${height*.50} H ${width*.89}`} vectorEffect="non-scaling-stroke" />}
    </g>
    <g fill="none" stroke={ready?"#53f69e":"#ffe251"} strokeWidth="2.5">
      {index<2 ? <rect x={x} y={y} width={w} height={h} rx={w*.05} vectorEffect="non-scaling-stroke" /> : <path d={`M ${width*.11} ${height*.46} v ${height*.08} M ${width*.89} ${height*.46} v ${height*.08} M ${width*.11} ${height*.50} H ${width*.89}`} vectorEffect="non-scaling-stroke" />}
      {index===0 ? <g opacity=".8" strokeDasharray="4 4" strokeWidth={Math.max(2,width*.004)}><rect x={x+w*.09} y={y+h*.055} width={w*.82} height={h*.105} rx={w*.02} /><rect x={x+w*.09} y={y+h*.59} width={w*.82} height={h*.25} rx={w*.02} /></g> : null}
      {index===1 ? <circle cx={width/2} cy={height/2} r={w*.22} strokeDasharray="6 5" vectorEffect="non-scaling-stroke" /> : null}
    </g>
  </svg>;
}

function WebGuidedPhotos({submit,disabled}) {
  const [index,setIndex]=useState(0), [files,setFiles]=useState({}), [live,setLive]=useState(false);
  const [opening,setOpening]=useState(false), [snapping,setSnapping]=useState(false), [size,setSize]=useState(null), [message,setMessage]=useState("");
  const [preview,setPreview]=useState("");
  const [adjustments,setAdjustments]=useState({});
  const [editing,setEditing]=useState(false);
  const [aligned,setAligned]=useState(false), [liveHint,setLiveHint]=useState("");
  const video=useRef(null), stream=useRef(null), generation=useRef(0);
  const busyFrame=useRef(false), activeStep=useRef(0);
  const [key,label,prompt]=views[index];
  const count=Number(!!files.front)+Number(!!files.back);
  function stop() {generation.current++;stream.current?.getTracks().forEach(t=>t.stop());stream.current=null;}
  useEffect(()=>()=>stop(),[]);
  useEffect(()=>{
    if (!files[key]) {setPreview("");return;}
    const url=URL.createObjectURL(files[key]);setPreview(url);
    return ()=>URL.revokeObjectURL(url);
  },[files,key]);
  async function open() {
    if (!window.isSecureContext) {setMessage("Open the HTTPS QR link in Safari or Chrome for live auto-capture. You can still take or upload both photos below.");return;}
    if (!navigator.mediaDevices?.getUserMedia) {setMessage("This browser can't open a live camera. Try Safari or Chrome, or use Take photo below.");return;}
    const token=++generation.current;
    setOpening(true);setMessage("");
    try {
      let source;
      try {source=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:"environment"},width:{ideal:1920},height:{ideal:1080}}});}
      catch(e) {if (!["OverconstrainedError","NotFoundError"].includes(e.name)) throw e;source=await navigator.mediaDevices.getUserMedia({audio:false,video:true});}
      if (token!==generation.current) {source.getTracks().forEach(t=>t.stop());return;}
      stream.current=source;setSize(null);setLive(true);setLiveHint("Fit the whole card inside the outline.");
      const player=video.current;
      player.muted=true;player.playsInline=true;player.srcObject=source;
      player.play().catch(()=>{if(token===generation.current)setMessage("Tap Start preview, or use Take photo below.");});
    } catch(e) {if(token===generation.current)setMessage(e.name==="NotAllowedError"?"Camera access was blocked. Allow Camera for this website in your browser settings, or use Take photo below.":"Couldn't open the camera. Close other camera apps or use Take photo below.");}
    finally {if(token===generation.current)setOpening(false);}
  }
  function save(file) {
    if (!file) return;
    if (file.size>10*1024*1024) {setMessage("The photo is over 10 MB. Use a smaller JPEG, PNG, or WebP.");return;}
    if (file.type && !["image/jpeg","image/png","image/webp"].includes(file.type)) {setMessage("Use a JPEG, PNG or WebP photo. For iPhone HEIC, try the live camera or choose a JPEG copy.");return;}
    setFiles(old=>({...old,[key]:file}));setAdjustments(old=>({...old,[key]:null}));setEditing(false);setAligned(false);
    if (index===0 && !files.back) {
      activeStep.current=1;setIndex(1);setMessage("Front saved. Turn the card over for the back.");setLiveHint("Center the Poké Ball in the outline.");
    } else {
      stop();setLive(false);setMessage(`${label} saved.`);
    }
  }
  function frame() {
    if (!video.current?.videoWidth || video.current.readyState<2) return null;
    const c=document.createElement("canvas"), v=video.current;
    const scale=Math.min(1,1920/Math.max(v.videoWidth,v.videoHeight));
    c.width=Math.round(v.videoWidth*scale);c.height=Math.round(v.videoHeight*scale);
    c.getContext("2d").drawImage(v,0,0,c.width,c.height);
    return c;
  }
  async function capture(source) {
    if (busyFrame.current) return;
    const c=source||frame();if(!c)return;
    const token=generation.current;
    busyFrame.current=true;setSnapping(true);
    try {
      const blob=await new Promise(resolve=>c.toBlob(resolve,"image/jpeg",.94));
      if (token===generation.current && activeStep.current===index && blob) save(new File([blob],`${key}.jpg`,{type:"image/jpeg"}));
    } finally {busyFrame.current=false;setSnapping(false);}
  }
  useEffect(()=>{
    if (!live || index>1 || disabled) return;
    const token=generation.current, controller=new AbortController();
    let pending=false, steady=null;
    const poll=async()=>{
      if(pending||busyFrame.current||token!==generation.current||activeStep.current!==index)return;
      const image=frame();if(!image)return;
      pending=true;
      try {
        const small=document.createElement("canvas"), scale=Math.min(1,720/Math.max(image.width,image.height));
        small.width=Math.round(image.width*scale);small.height=Math.round(image.height*scale);
        small.getContext("2d").drawImage(image,0,0,small.width,small.height);
        let blob=await new Promise(resolve=>small.toBlob(resolve,"image/jpeg",.72));
        if(blob?.size>340000)blob=await new Promise(resolve=>small.toBlob(resolve,"image/jpeg",.45));
        if(!blob||controller.signal.aborted)return;
        const form=new FormData();form.append("frame",blob,"preview.jpg");form.append("photo_side",key);
        const response=await fetch("/api/scan-outline",{method:"POST",body:form,signal:controller.signal});
        if(controller.signal.aborted||token!==generation.current||activeStep.current!==index)return;
        if (!response.ok) throw new Error("alignment check unavailable");
        const check=await response.json();
        if(controller.signal.aborted||token!==generation.current||activeStep.current!==index)return;
        const good=check.ready&&alignedCorners(check.corners,image.width,image.height);
        const now=performance.now();steady=nextSteady(steady,good?check.corners:null,now);setAligned(!!good);
        setLiveHint(good?"Hold still — auto-capturing…":check.face&&check.face!=="unknown"&&check.face!==key?`Turn the card to its ${label.toLowerCase()}.`:"Fit all four corners inside the guide. Keep the card flat and avoid glare.");
        if(steady&&steady.count>=3&&now-steady.start>=550) await capture(image);
      } catch {if(!controller.signal.aborted){steady=null;setAligned(false);setLiveHint("Auto-capture is unavailable. Use Capture manually or Take photo.");}}
      finally {pending=false;}
    };
    const timer=setInterval(poll,320);
    return ()=>{clearInterval(timer);controller.abort();};
  },[live,index,disabled]);
  return <section style={{padding:14,border:"1px solid #e4d7c7",borderRadius:12,background:"#fffaf3",color:"#37281e"}}>
    <h3 style={{marginTop:0}}>{index<2?`${index+1}/2 · ${label}`:`Optional · ${label}`}</h3>
    <p>{prompt} {index>=2 ? "Use a matte dark backdrop and light the edge from the side. Don’t press or bend the card." : "Use a plain dark backdrop. Move back if the card touches the camera frame."}</p>
    <div aria-label="Choose a view to capture or retake" style={{display:"flex",flexWrap:"wrap",gap:6,marginBottom:10}}>
      {views.map(([id,name],i)=><button key={id} type="button" aria-pressed={index===i} disabled={disabled||snapping} style={{...btn,background:index===i?"#f9e399":"#fffaf3"}} onClick={()=>{activeStep.current=i;setIndex(i);setEditing(false);setAligned(false);setMessage("");setLiveHint("");}}>{files[id]?"✓ ":""}{name}{i>=2?" (optional)":""}</button>)}
    </div>
    <div hidden={!live} style={{position:"relative",width:size?`min(100%, ${Math.round(52*size[0]/size[1])}dvh, 640px)`:"100%",margin:"auto",background:"#222"}}>
      <video ref={video} autoPlay muted playsInline onResize={e=>{const v=e.currentTarget;if(v.videoWidth)setSize([v.videoWidth,v.videoHeight]);}} onLoadedMetadata={e=>{const v=e.currentTarget;if(v.videoWidth)setSize([v.videoWidth,v.videoHeight]);}} style={{display:"block",width:"100%",height:"auto"}} />
      {live && size ? <Overlay size={size} index={index} ready={aligned} /> : null}
    </div>
    {!live && preview && index<2 && editing ? <FaceAlignment url={preview} side={key} value={adjustments[key]} onChange={value=>{setAdjustments(old=>({...old,[key]:value}));if(!value)setEditing(false);}} /> : null}
    {!live && preview && !editing ? <img src={preview} alt={`${label} capture, full frame`} style={{display:"block",maxWidth:"100%",maxHeight:210,margin:"0 auto 10px",objectFit:"contain"}} /> : null}
    {!live && preview && index<2 ? <button type="button" style={btn} disabled={disabled} onClick={()=>{setEditing(!editing);}}>{editing?"Done adjusting":adjustments[key]?"Edit manual alignment":"Adjust card corners / name"}</button>:null}
    {live && index<2 ? <p role="status">{liveHint || "Keep the full card inside the outline."}</p> : null}
    <div style={{display:"flex",flexWrap:"wrap",gap:8,margin:"10px 0"}}>
      {live ? <>{!size || message.includes("Start preview")?<button type="button" style={btn} onClick={()=>video.current?.play().then(()=>setMessage("")).catch(()=>setMessage("Preview blocked. Use Take photo below."))}>Start preview</button>:null}<button type="button" style={btn} disabled={disabled||snapping||!size} onClick={()=>capture()}>{index<2?"Capture manually":`Capture ${label.toLowerCase()}`}</button><button type="button" style={btn} disabled={snapping} onClick={()=>{stop();setLive(false);setAligned(false);}}>Close camera</button></> : <button type="button" style={btn} disabled={opening||disabled} onClick={open}>{opening?"Opening…":"Open web camera"}</button>}
    </div>
    <label style={{display:"block"}}>Take {label.toLowerCase()} photo <input aria-label={`Take ${label.toLowerCase()} photo`} type="file" disabled={snapping||disabled} accept="image/jpeg,image/png,image/webp" capture="environment" onChange={e=>{save(e.currentTarget.files?.[0]);e.currentTarget.value="";}} style={{maxWidth:"100%"}} /></label>
    <label style={{display:"block"}}>Or upload {label.toLowerCase()} <input aria-label={`Upload ${label.toLowerCase()}`} type="file" disabled={snapping||disabled} accept="image/jpeg,image/png,image/webp" onChange={e=>{save(e.currentTarget.files?.[0]);e.currentTarget.value="";}} style={{maxWidth:"100%"}} /></label>
    <p role="status">{message || `${count} of 2 required views captured`}</p>
    <button type="button" style={btn} disabled={count!==2||snapping||disabled||editing} onClick={()=>{stop();setLive(false);submit(files,adjustments);}}>{disabled?"Analyzing…":"Grade card"}</button>
  </section>;
}

export default function GuidedPhotos(props) {
  return Platform.OS==="web"?<WebGuidedPhotos {...props}/>:null;
}
