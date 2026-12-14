import { useEffect, useRef, useState } from "react";
import { Platform } from "react-native";

const button = {font:"inherit",fontWeight:700,padding:"9px 13px",borderRadius:8,border:"1px solid #947052",background:"#fffaf3",color:"#37281e"};

function WebScan({ disabled, submit }) {
  const player = useRef(null);
  const stream = useRef(null);
  const recorder = useRef(null);
  const generation = useRef(0);
  const timer = useRef(null);
  const started = useRef(0);
  const captured = useRef({front:[],back:[]});
  const [live, setLive] = useState(false);
  const [opening, setOpening] = useState(false);
  const [recording, setRecording] = useState(false);
  const [file, setFile] = useState(null);
  const [url, setUrl] = useState("");
  const [face, setFace] = useState(null);
  const [views, setViews] = useState({front:[],back:[]});
  const [duration, setDuration] = useState(0);
  const [corners, setCorners] = useState([]);
  const [format, setFormat] = useState("");
  const [message, setMessage] = useState("");
  const [secureLink, setSecureLink] = useState("");

  useEffect(() => {
    if (window.isSecureContext) return;
    const controller = new AbortController();
    fetch("/api/public-url", {signal:controller.signal})
      .then(res => res.ok ? res.json() : null)
      .then(data => {
        if (!data?.url) return;
        const target = new URL(data.url);
        if (target.protocol === "https:") {
          target.search = window.location.search;
          setSecureLink(target.href);
        }
      }).catch(() => {});
    return () => controller.abort();
  }, []);

  function stopCamera() {
    generation.current++;
    clearTimeout(timer.current);
    const active = recorder.current;
    if (active && active.state !== "inactive") active.stop();
    recorder.current = null;
    stream.current?.getTracks().forEach(track => track.stop());
    stream.current = null;
  }
  useEffect(() => () => stopCamera(), []);
  useEffect(() => {
    if (!file) { setUrl(""); return; }
    const objectUrl = URL.createObjectURL(file);
    setUrl(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [file]);
  useEffect(() => {
    const video = player.current;
    if (!video) return;
    if (live) {
      video.srcObject = stream.current;
      video.play().catch(() => setMessage("Tap play or check browser camera permissions."));
    }
  }, [live, url]);

  useEffect(() => {
    if (!live) return;
    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d");
    let closed = false, busy = false;
    const controller = new AbortController();
    const refresh = async () => {
      const video = player.current;
      if (busy || !ctx || !video || video.readyState < 2 || !video.videoWidth) return;
      busy = true;
      try {
        const scale = Math.min(1, 720 / Math.max(video.videoWidth, video.videoHeight));
        canvas.width = Math.round(video.videoWidth*scale);
        canvas.height = Math.round(video.videoHeight*scale);
        ctx.drawImage(video,0,0,canvas.width,canvas.height);
        const blob = await new Promise(resolve => canvas.toBlob(resolve,"image/jpeg",.72));
        if (!blob || closed) return;
        const body = new FormData();
        body.append("frame",blob,"preview.jpg");
        const recordingAtCapture = recorder.current;
        const stale = setTimeout(() => { if (!closed) {setCorners([]);setFace(null);} },650);
        try {
        const response = await fetch("/api/scan-outline",{method:"POST",body,signal:controller.signal});
        const data = response.ok ? await response.json() : null;
        if (!closed) {
          setCorners(data?.corners?.length === 4 ? data.corners : []);
          setFace(data?.face || null);
          if (recordingAtCapture && recordingAtCapture === recorder.current && recordingAtCapture.state === "recording" && data?.thumbnail && (data.face === "front" || data.face === "back")) {
            const now = performance.now();
            const group = captured.current[data.face];
            if (group.length < 3 && (!group.length || now-group[group.length-1].at >= 850)) {
              captured.current = {...captured.current,[data.face]:[...group,{at:now,src:data.thumbnail}]};
              setViews(captured.current);
            }
          }
        }
        } finally { clearTimeout(stale); }
      } catch { if (!closed) {setCorners([]);setFace(null);} }
      finally { busy = false; }
    };
    const interval = setInterval(refresh,350);
    return () => { closed = true; clearInterval(interval); controller.abort(); };
  }, [live]);

  async function openCamera() {
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setMessage(!window.isSecureContext ? "This HTTP link cannot open the camera. Open the HTTPS camera link or scan the new HTTPS QR from the laptop." : "Live recording is unavailable in this browser. Open the link in Safari or Chrome, or upload a clip.");
      return;
    }
    setMessage(""); setOpening(true);
    const token = ++generation.current;
    try {
      const input = await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:"environment"},width:{ideal:1920},height:{ideal:1080},frameRate:{ideal:30,max:30}}});
      if (generation.current !== token) { input.getTracks().forEach(track => track.stop()); return; }
      stream.current = input;
      const settings = input.getVideoTracks()[0]?.getSettings?.() || {};
      setFormat(settings.width && settings.height ? `Camera capture: ${settings.width} × ${settings.height}` : "");
      setFile(null); setDuration(0); setFace(null); setCorners([]); setLive(true);
    } catch (error) { if (generation.current === token) setMessage(error?.name === "NotAllowedError" ? "Camera permission denied. Allow camera access for this site and try again." : "Camera unavailable. Close other camera apps and try again."); }
    finally { if (generation.current === token) setOpening(false); }
  }
  function startRecording() {
    if (!stream.current || recorder.current) return;
    setMessage(""); captured.current = {front:[],back:[]}; setViews(captured.current);
    try {
      const mimeType = ["video/mp4","video/webm;codecs=vp8","video/webm"].find(type => MediaRecorder.isTypeSupported(type));
      const active = new MediaRecorder(stream.current,{...(mimeType ? {mimeType} : {}),videoBitsPerSecond:8_000_000});
      const chunks = [], token = generation.current;
      active.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
      active.onstop = () => {
        if (token !== generation.current) return;
        const type = (active.mimeType || mimeType || chunks[0]?.type || "video/webm").split(";")[0];
        const elapsed = (performance.now()-started.current)/1000;
        stopCamera(); setLive(false); setRecording(false); setCorners([]); setDuration(elapsed);
        if (chunks.length) setFile(new File(chunks,type === "video/mp4" ? "card-scan.mp4" : "card-scan.webm",{type}));
        else setMessage("No recording was saved. Try the Camera app upload instead.");
      };
      active.onerror = () => { stopCamera(); setLive(false); setRecording(false); setCorners([]); setMessage("Recording stopped unexpectedly. Try uploading one clip."); };
      active.start(250);
      recorder.current = active;
      started.current = performance.now();
      setRecording(true);
      timer.current = setTimeout(() => { if (active.state === "recording") active.stop(); },27000);
    } catch { stopCamera(); setLive(false); setCorners([]); setMessage("The browser could not start recording. Upload one clip instead."); }
  }
  function chooseFile(event) {
    const chosen = event.target.files?.[0];
    if (!chosen) return;
    stopCamera(); setLive(false); setRecording(false); setCorners([]); setDuration(0); setFace(null);
    setFormat(""); setMessage(""); setFile(chosen);
    event.target.value = "";
  }
  const canSend = file && (!duration || duration <= 30.1) && file.size <= 60*1024*1024;
  return <section style={{background:"#fffaf3",border:"1px solid #e4d7c7",borderRadius:12,padding:14,color:"#37281e",font:"inherit"}}>
    <h3 style={{margin:"0 0 6px"}}>One-take card scan</h3>
    {secureLink ? <p><a href={secureLink}>Open secure camera link</a></p> : null}
    <p style={{margin:"0 0 12px",lineHeight:1.4}}>Hold the whole front in view for 3–5 seconds, tilt slowly, then turn it over and show the blue back. Keep the same distance. No need to mark the flip.</p>
    {live || url ? <div style={{position:"relative",lineHeight:0,margin:"auto",maxWidth:460}}>
      <video key={live ? "live" : "review"} ref={player} playsInline muted autoPlay={live} controls={!live} src={live ? undefined : url}
        style={{display:"block",width:"100%",height:"auto",borderRadius:8,background:"#211e19"}}
        onLoadedMetadata={event => {const v=event.currentTarget;if(!live && Number.isFinite(v.duration) && v.duration>0)setDuration(v.duration);}} />
      {live && corners.length === 4 ? <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" style={{position:"absolute",inset:0,width:"100%",height:"100%",pointerEvents:"none"}}>
        <polygon points={corners.map(([x,y])=>`${x*100},${y*100}`).join(" ")} fill="none" stroke="#141414" strokeWidth="6" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
        <polygon points={corners.map(([x,y])=>`${x*100},${y*100}`).join(" ")} fill="none" stroke="#ffe052" strokeWidth="3" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
      </svg> : null}
    </div> : null}
    {live ? <p aria-live="polite" style={{margin:"8px 0"}}>{face === "back" ? "Pokémon back detected" : face === "front" ? "Possible front detected" : "Show all four corners and hold steady"}</p> : null}
    {recording || (file && views.front.length+views.back.length > 0) ? <div aria-label="Live capture samples" style={{display:"flex",flexWrap:"wrap",gap:16,marginTop:10}}>
      {["front","back"].map(side => <div key={side} style={{flex:"1 1 126px"}}><strong>{side === "front" ? "Front views" : "Back views"} · {views[side].length}/3</strong>
        <div style={{display:"flex",gap:5,marginTop:4}}>{[0,1,2].map(i => <span key={i} style={{display:"grid",placeItems:"center",width:39,height:47,background:views[side][i] ? "#b4e9f2" : "#eee4d6",borderRadius:"50%",overflow:"hidden"}}>{views[side][i] ? <img alt={`${side} view ${i+1}`} src={views[side][i].src} style={{height:"86%",maxWidth:"80%",objectFit:"contain"}} /> : null}</span>)}</div></div>)}
    </div> : null}
    <div style={{display:"flex",flexWrap:"wrap",gap:8,marginTop:10}}>
      {!live ? <button type="button" style={button} onClick={openCamera} disabled={disabled || opening}>{opening ? "Opening camera…" : "Open live camera"}</button> : null}
      {live && !recording ? <button type="button" style={button} onClick={startRecording}>Record one scan</button> : null}
      {recording ? <button type="button" style={button} onClick={() => recorder.current?.state === "recording" && recorder.current.stop()}>Stop recording</button> : null}
      {live && !recording ? <button type="button" style={button} onClick={() => {stopCamera();setLive(false);setCorners([]);}}>Close camera</button> : null}
    </div>
    {!live ? <label style={{display:"block",marginTop:10}}>Or upload one MP4, MOV, or WebM (60 MB max)<input aria-label="Upload one clip" type="file" accept="video/*,.mov,.mp4,.webm" disabled={disabled || opening} style={{display:"block",maxWidth:"100%",marginTop:4}} onChange={chooseFile}/></label> : null}
    {file && !live ? <div style={{marginTop:10}}>
      <p style={{margin:"0 0 6px"}}>The scanner will look for the two faces automatically.</p>
      {file.size>60*1024*1024 ? <p>Clip exceeds 60 MB. Use a shorter 1080p clip.</p> : null}
      {duration>30.1 ? <p>Use a clip of 30 seconds or less.</p> : null}
      <button type="button" style={{...button,marginTop:10}} disabled={disabled || !canSend} onClick={() => submit(file)}>{disabled ? "Analyzing…" : "Analyze this scan"}</button>
    </div> : null}
    {format ? <small style={{display:"block",marginTop:8}}>{format}</small> : null}
    {message ? <p role="status" style={{margin:"8px 0 0"}}>{message}</p> : null}
  </section>;
}

export default function OneTakeScan(props) {
  return Platform.OS === "web" ? <WebScan {...props} /> : null;
}
