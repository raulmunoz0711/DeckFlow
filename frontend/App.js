// DECKFLOW_UI_CLEANUP_2026
import { CameraView, useCameraPermissions } from "expo-camera";
import { StatusBar } from "expo-status-bar";
import { useEffect, useRef, useState } from "react";
import { scoreStatus } from "./reportScores.mjs";
import OneTakeScan from "./OneTakeScan";
import GuidedPhotos from "./GuidedPhotos";
import CardMesh from "./CardMesh";
import { gradeBand, gradeColors } from "./gradeScale.mjs";
import { ActivityIndicator, Image, Modal, Platform, Pressable, SafeAreaView, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";

const WEB_HOST = Platform.OS === "web" && typeof window !== "undefined" ? window.location.hostname : "localhost";
const API_URL = Platform.OS === "web" ? window.location.origin : (process.env.EXPO_PUBLIC_API_URL || "http://localhost:8000");
async function apiResult(response, action) {
  const body = await response.json().catch(() => null);
  if (response.ok && body) return body;
  if (typeof body?.detail === "string") throw new Error(body.detail);
  const hint = response.status === 413 ? "Use smaller files." :
    response.status === 502 || response.status === 504 ? "The scanner is unreachable or timed out. Check the Docker gateway and backend." :
    response.status === 500 ? "The scanner hit a server error. Check the Docker backend logs." :
    "The server did not return a usable result.";
  throw new Error(`${action} (HTTP ${response.status}). ${hint}`);
}
const sampleCards = {
  "charizard-ex-223": { Front: "/sample_data/charizard_front.jpg", Back: "/sample_data/charizard_back.jpg" },
  "pikachu-160": { Front: "/sample_data/exeggcute_front.jpg", Back: "/sample_data/exeggcute_back.jpg" },
  "umbreon-vmax-215": { Front: "/sample_data/psyduck_front.jpg", Back: "/sample_data/psyduck_back.jpg" },
};

// DECKFLOW_REAL_CARD_DEMOS_V1 - real online card photos; grades are computed only after Analyze.
const demoCards = [
  { id: "charizard-ex-223", title: "Charizard V", number: "018/159", set: "Crown Zenith", variant: "Clean sample", conditionHint: "" },
  { id: "pikachu-160", title: "Exeggcute", number: "52/64", set: "Jungle", variant: "Mid sample", conditionHint: "" },
  { id: "umbreon-vmax-215", title: "Psyduck", number: "33/149", set: "Boundaries Crossed", variant: "Worn sample", conditionHint: "" },
];
function sampleReport(card) {
  const grade = card.exampleGrade;
  return {
    assessment_id: `DEMO-${card.id.toUpperCase()}`, created_at: new Date().toISOString(),
    card_name: card.title, set_name: card.set, card_number: card.number, variant: card.variant,
    estimated_grade: grade, grade_range: `${Math.max(1, grade - .5)}-${Math.min(10, grade + .5)}`,
    confidence: 0, condition: card.condition, centering: card.centering,
    defects: [
      { category: "Centering", result: `Illustrative example: ${card.centering}`, severity: "none" },
      { category: "Corners", result: "Example scenario: corners appear intact", severity: "none" },
      { category: "Edges", result: "Example scenario: minor or no visible wear", severity: "none" },
      { category: "Surface", result: "Example scenario: no obvious surface defects", severity: "none" },
      { category: "Photo quality", result: "Prepared sample — no live photo analysis", severity: "none" },
    ],
    raw_market_price: card.raw, graded_market_price: card.graded,
    recommendation: "Prepared classroom example only. This is NOT a scan or a verified grading result.",
    selling_window: "Classroom illustration; not financial advice or a current market quotation.",
    pricing_source: "STATIC DEMO VALUES — not live prices",
    identification_mode: "PREPARED DEMO — card selected manually, no OCR or automatic grading",
    is_official_grade: false, processing_ms: 0,
    front_preview: sampleCards[card.id].Front, back_preview: sampleCards[card.id].Back,
    crop_status: "Prepared example", card_candidates: [], demo_only: true,
  };
}

function Button({ children, onPress, secondary, disabled }) {
  return <Pressable accessibilityRole="button" disabled={disabled} onPress={onPress} style={({ pressed }) => [s.button, secondary && s.secondaryButton, (pressed || disabled) && s.dim]}><Text style={[s.buttonText, secondary && s.secondaryText]}>{children}</Text></Pressable>;
}

function ConstructionTape({small = false}) {
  return <View pointerEvents="none" style={{flexDirection:"row",alignSelf:"stretch",overflow:"hidden",height:small?9:16,backgroundColor:"#facc15",borderRadius:3}}>{Array.from({length:small?9:32},(_,i)=><View key={i} style={{flex:1,marginHorizontal:3,backgroundColor:"#28231b",transform:[{skewX:"-28deg"}]}} />)}</View>;
}
function ConstructionTab({selected,onPress,disabled}) {
  return <Pressable accessibilityRole="tab" accessibilityLabel="3D Scan, under construction" accessibilityState={{selected,disabled:!!disabled}} disabled={disabled} onPress={onPress} style={[s.button,s.secondaryButton,{padding:8,gap:4,minWidth:138,borderColor:selected?"#98742b":"#d7cbb9",backgroundColor:selected?"#fff2bd":"#f7f0e7"}]}><Text style={s.secondaryText}>3D Scan</Text><ConstructionTape small/><Text style={{fontSize:10,fontWeight:"800",color:"#5a461d"}}>UNDER CONSTRUCTION</Text></Pressable>;
}
function ConstructionPanel() {
  return <View testID="3d-construction" style={{borderWidth:1,borderColor:"#dfbd62",backgroundColor:"#fff9e5",borderRadius:12,padding:16,gap:12}}><ConstructionTape/><Text style={[s.panelTitle,{textAlign:"center"}]}>3D Scan — Under construction</Text><Text style={[s.muted,{textAlign:"center"}]}>3D card scanning is planned for a future release. Use Quick photos or Phone QR to identify and grade your card today.</Text><ConstructionTape/></View>;
}

function Camera({ side, close, captured }) {
  const ref = useRef(null);
  const [permission, requestPermission] = useCameraPermissions();
  const [busy, setBusy] = useState(false);
  async function snap() {
    if (!ref.current) return;
    setBusy(true);
    try {
      const photo = await ref.current.takePictureAsync({ quality: .9, base64: Platform.OS === "web" });
      captured({ uri: photo.uri, name: `card_${side.toLowerCase()}_${Date.now()}.jpg`, type: "image/jpeg" });
    } finally { setBusy(false); }
  }
  return <Modal visible animationType="slide" onRequestClose={close}><SafeAreaView style={s.cameraPage}>
    <View style={s.cameraHeader}><View><Text style={s.lightKicker}>LIVE CAMERA</Text><Text style={s.cameraTitle}>Capture card {side.toLowerCase()}</Text></View><Pressable onPress={close}><Text style={s.close}>Close</Text></Pressable></View>
    {!permission ? <ActivityIndicator color="#d9ff79" /> : !permission.granted ? <View style={s.permission}><Text style={s.permissionText}>DeckFlow needs camera permission to photograph the card.</Text><Button onPress={requestPermission}>Allow camera</Button></View> : <>
      <View style={s.cameraFrame}><CameraView ref={ref} style={StyleSheet.absoluteFill} facing="back" mode="picture" /><View pointerEvents="none" style={s.guideLayer}><View style={s.guide}><Text style={s.guideText}>ALIGN CARD HERE</Text></View></View></View>
      <Button onPress={snap} disabled={busy}>{busy ? "Capturing…" : `Capture ${side}`}</Button>
    </>}
  </SafeAreaView></Modal>;
}

function ManualCrop({ photo, close, save }) {
  const [image, setImage] = useState(null);
  const [zoom, setZoom] = useState(1);
  const [x, setX] = useState(.5);
  const [y, setY] = useState(.5);
  const [turns, setTurns] = useState(0);
  const [fineAngle, setFineAngle] = useState(0);
  const [error, setError] = useState("");
  const canvasRef = useRef(null);
  useEffect(() => {
    const img = new window.Image();
    img.onload = () => setImage(img);
    img.onerror = () => setError("Could not open original photo.");
    img.src = photo.uri;
    return () => { img.onload = null; img.onerror = null; };
  }, [photo.uri]);
  useEffect(() => {
    if (!image || !canvasRef.current) return;
    const rotated = document.createElement("canvas");
    const angle = (turns * 90 + fineAngle) * Math.PI / 180;
    const c = Math.abs(Math.cos(angle)), sn = Math.abs(Math.sin(angle));
    rotated.width = Math.round(image.naturalWidth * c + image.naturalHeight * sn);
    rotated.height = Math.round(image.naturalWidth * sn + image.naturalHeight * c);
    const ctx = rotated.getContext("2d");
    ctx.translate(rotated.width / 2, rotated.height / 2);
    ctx.rotate(angle);
    ctx.drawImage(image, -image.naturalWidth / 2, -image.naturalHeight / 2);
    const w = Math.min(rotated.width, rotated.height * 5 / 7) / zoom;
    const h = w * 7 / 5;
    const canvas = canvasRef.current;
    canvas.getContext("2d").drawImage(rotated, (rotated.width - w) * x, (rotated.height - h) * y, w, h, 0, 0, 600, 840);
  }, [image, zoom, x, y, turns, fineAngle]);
  const slider = (label, value, change, min, max, step) => <View style={{ marginVertical: 5 }}><Text>{label}: {Math.round(value * 100)}%</Text><input aria-label={label} type="range" min={min} max={max} step={step} value={value} onChange={e => change(Number(e.target.value))} /></View>;
  return <Modal visible transparent={false} onRequestClose={close}><ScrollView contentContainerStyle={{ padding: 24, maxWidth: 600, width: "100%", alignSelf: "center" }}>
    <Text style={s.blockTitle}>Adjust original card crop</Text><Text style={s.small}>Zoom out to recover missing edges. Move the crop and rotate until all four card corners fit tightly inside the preview.</Text>
    <canvas ref={canvasRef} width={600} height={840} style={{ width: "100%", maxWidth: 300, height: "auto", alignSelf: "center", border: "2px solid #22d3ee" }} />
    {slider("Zoom", zoom, setZoom, 1, 10, .05)}{slider("Horizontal position", x, setX, 0, 1, .01)}{slider("Vertical position", y, setY, 0, 1, .01)}
    <View style={{ marginVertical: 8 }}><Text>Straighten: {fineAngle.toFixed(1)}°</Text><input aria-label="Fine rotation" type="range" min={-15} max={15} step={0.1} value={fineAngle} onChange={e => setFineAngle(Number(e.target.value))} /><Button secondary onPress={() => setFineAngle(0)}>Reset angle</Button></View>
    <Button secondary onPress={() => { setTurns(t => (t + 1) % 4); setX(.5); setY(.5); }}>Rotate 90°</Button>
    <Button secondary onPress={() => { setZoom(1); setX(.5); setY(.5); setTurns(0); setFineAngle(0); }}>Reset crop</Button>
    {error ? <Text style={s.error}>{error}</Text> : null}
    <Button disabled={!image} onPress={() => { try { save(canvasRef.current.toDataURL("image/jpeg", .96)); } catch (e) { setError(e.message); } }}>Use this crop for grading</Button>
    <Button secondary onPress={close}>Cancel</Button>
  </ScrollView></Modal>;
}

function Photo({ side, photo, sample, open, useSample, rotate, adjust, resetAuto }) {
  const [editing, setEditing] = useState(false);
  return <View style={s.photo}>{editing && photo && Platform.OS === "web" ? <ManualCrop photo={photo} close={() => setEditing(false)} save={uri => { adjust(uri); setEditing(false); }} /> : null}<Text style={s.photoTitle}>{side}</Text><Image source={{ uri: photo?.previewUri || photo?.uri || sample }} style={[s.cardImage, !photo && side === "Back" && s.sampleBackUpright]} resizeMode="contain" /><Button onPress={open}>Scan {side.toLowerCase()}</Button>{photo ? <Button secondary onPress={rotate}>Rotate photo ↻</Button> : <Button secondary onPress={useSample}>Use demo image</Button>}{photo && Platform.OS === "web" ? <Button secondary onPress={() => setEditing(true)}>Adjust crop / zoom</Button> : null}{photo?.manualUri ? <Button secondary onPress={resetAuto}>Reset to auto crop</Button> : null}<Text style={s.small}>{photo?.manualUri ? "Manual crop active" : "Auto crop active"}</Text><Text numberOfLines={2} style={s.small}>{photo?.scanning ? "Detecting and clipping card…" : photo?.boundaryDetected === false ? "Guide crop used—make sure only the card fills the outline" : photo?.name || "Demo image"}</Text></View>;
}

function SurfaceImageTools({ uri }) {
  const [mode, setMode] = useState("Compare");
  const [split, setSplit] = useState(50);
  const [strength, setStrength] = useState(55);
  const [point, setPoint] = useState([0.5, 0.5]);
  const [status, setStatus] = useState("Loading image…");
  const canvas = useRef(null);
  const buffers = useRef(null);
  const W = 360, H = 504;
  useEffect(() => {
    if (Platform.OS !== "web" || !uri) return;
    let active = true;
    buffers.current = null;
    setStatus("Loading image…");
    const image = new window.Image();
    image.onload = () => {
      if (!active) return;
      try {
        const original = document.createElement("canvas");
        original.width = W; original.height = H;
        const ctx = original.getContext("2d");
        ctx.drawImage(image, 0, 0, W, H);
        const pixels = ctx.getImageData(0, 0, W, H);
        buffers.current = { original, pixels };
        setStatus("ready");
      } catch (e) { setStatus("Image pixels unavailable for inspection."); }
    };
    image.onerror = () => { if (active) setStatus("Could not load inspection photo."); };
    image.src = uri;
    return () => { active = false; };
  }, [uri]);
  useEffect(() => {
    if (Platform.OS !== "web" || status !== "ready" || !canvas.current || !buffers.current) return;
    try {
      const {original, pixels} = buffers.current;
      const ctx = canvas.current.getContext("2d");
      const src = pixels.data;
      const out = ctx.createImageData(W,H);
      const lum = (x,y) => { const k=(Math.max(0,Math.min(H-1,y))*W+Math.max(0,Math.min(W-1,x)))*4; return .299*src[k]+.587*src[k+1]+.114*src[k+2]; };
      const t = strength/100;
      for(let y=0;y<H;y++) for(let x=0;x<W;x++) {
        const k=(y*W+x)*4;
        const l=lum(x,y), dx=lum(x+1,y)-lum(x-1,y), dy=lum(x,y+1)-lum(x,y-1);
        const detail=l-(lum(x-1,y)+lum(x+1,y)+lum(x,y-1)+lum(x,y+1))/4;
        const ridge = mode==='Scratch review' ? Math.max(...[[1,0],[0,1],[1,1],[1,-1]].map(([a,b]) =>
          Math.abs(l - (lum(x+a,y+b)+lum(x-a,y-b))/2))) : 0;
        for(let c=0;c<3;c++) {
          let v=src[k+c];
          if(mode==='Edge map') v=Math.hypot(dx,dy)*(1+4*t);
          else if(mode==='Scratch review') {
            const highlight = ridge > 42 - 22*t;
            v = highlight ? [255,176,48][c] : src[k+c]*0.68;
          }
          else if(mode==='Raking light') v=128+(dx+dy)*(0.4+1.8*t);
          else v=(v-128)*(1+.65*t)+128+20*t+detail*1.2*t;
          out.data[k+c]=v;
        }
        out.data[k+3]=255;
      }
      ctx.putImageData(out,0,0);
      if(mode==='Compare') {
        const cut=Math.round(W*split/100);
        if(cut>0) ctx.drawImage(original,0,0,cut,H,0,0,cut,H);
        ctx.fillStyle='#fff'; ctx.fillRect(cut-1,0,2,H);
      } else if(mode==='Loupe') {
        ctx.drawImage(original,0,0);
        const x=point[0]*W,y=point[1]*H,r=55,z=3;
        ctx.save(); ctx.beginPath(); ctx.arc(x,y,r,0,Math.PI*2); ctx.clip();
        ctx.translate(x,y); ctx.scale(z,z); ctx.translate(-x,-y); ctx.drawImage(original,0,0); ctx.restore();
        ctx.beginPath(); ctx.arc(x,y,r,0,Math.PI*2); ctx.strokeStyle='white'; ctx.lineWidth=3; ctx.stroke();
      }
    } catch(e) { setStatus("Unable to render analysis view."); }
  }, [status, uri, mode, split, strength, point]);
  if (Platform.OS !== "web" || !uri) return null;
  const move = e => { if(mode!=="Loupe" && mode!=="Compare") return; const r=e.currentTarget.getBoundingClientRect(); const x=Math.max(0,Math.min(1,(e.clientX-r.left)/r.width)); const y=Math.max(0,Math.min(1,(e.clientY-r.top)/r.height)); if(mode==='Loupe') setPoint([x,y]); else if(e.buttons || e.type==='pointerdown') setSplit(Math.round(x*100)); };
  return <View style={{marginVertical:12,gap:8}}>
    <Text style={s.blockTitle}>Image analysis tools</Text>
    <Text style={s.small}>Compare the unenhanced crop with a visual enhancement. Edge and simulated lighting views highlight artwork as well as possible wear; they do not measure scratches or depth.</Text>
    <View style={{flexDirection:'row',flexWrap:'wrap',gap:6}}>{['Compare','Loupe','Raking light','Edge map','Enhanced','Scratch review'].map(m=><Pressable key={m} onPress={()=>setMode(m)} accessibilityRole="button" accessibilityState={{selected:mode===m}} style={{padding:8,borderWidth:1,borderRadius:6,borderColor:mode===m?'#2563eb':'#94a3b8',backgroundColor:mode===m?'#dbeafe':'#fff'}}><Text>{m}</Text></Pressable>)}</View>
    {mode==='Scratch review' && <Text style={s.small}>Orange highlights are possible surface features, not confirmed scratches. Check against the original and inspect the physical card under angled light.</Text>}
    {status!=='ready' && <Text style={s.small}>{status}</Text>}
    {mode==='Compare' && <Text style={s.small}>Original crop (left) / Enhanced (right) — drag divider</Text>}
    <canvas ref={canvas} width={W} height={H} onPointerDown={move} onPointerMove={move} style={{width:'100%',maxWidth:W,height:'auto',alignSelf:'center',borderRadius:6,touchAction:'none',cursor:mode==='Loupe'?'crosshair':mode==='Compare'?'ew-resize':'default'}} />
    {mode==='Compare' && <><Text style={s.small}>Reveal: {split}%</Text><input aria-label="Before after reveal" type="range" min="0" max="100" value={split} onChange={e=>setSplit(Number(e.target.value))}/></>}
    {mode!=='Loupe' && <><Text style={s.small}>Enhancement strength: {strength}%</Text><input aria-label="Enhancement strength" type="range" min="0" max="100" value={strength} onChange={e=>setStrength(Number(e.target.value))}/></>}
    {mode==='Loupe' && <Text style={s.small}>Move or drag over the card to inspect at 3×.</Text>}
  </View>;
}

function CardInspection({ data }) {
  const [side, setSide] = useState("front");
  const [region, setRegion] = useState("Full card");
  const [overlay, setOverlay] = useState(true);
  const ratios = data.centering_ratios;
  const uri = data[`${side}_preview`];
  const format = value => Number.isFinite(value) ? `${Math.round(value)}/${100 - Math.round(value)}` : "Not measured";
  const regions = { "Full card": [0, 0, 1], "Center": [.5, .5, 2], "Top left": [0, 0, 3], "Top right": [1, 0, 3], "Bottom left": [0, 1, 3], "Bottom right": [1, 1, 3], "Top edge": [.5, 0, 2], "Bottom edge": [.5, 1, 2], "Left edge": [0, .5, 2], "Right edge": [1, .5, 2] };
  const [x, y, scale] = regions[region];
  const width = 180, height = 252;
  const quality = data.scores?.["Photo quality"];
  const lr = ratios?.[`${side}_lr`], tb = ratios?.[`${side}_tb`];
  if (!uri || data.demo_only) return null;
  return <View style={s.note}>
    <Text style={s.blockTitle}>Card inspection · {side}</Text>
    <Text style={s.small}>2D photographic inspection only. Enlarged regions are for manual review, not verified damage detection.</Text>
    {Number.isFinite(quality) && quality < 75 ? <Text style={{ color: "#b45309", fontWeight: "700" }}>Photo quality is low. Retake both sides in diffuse light with all four corners visible before trusting the grade.</Text> : null}
    <View style={s.stats}>
      <Button secondary onPress={() => { setSide(side === "front" ? "back" : "front"); setRegion("Full card"); }}>Show {side === "front" ? "back" : "front"}</Button>
      <Button secondary onPress={() => setOverlay(!overlay)}>{overlay ? "Hide guides" : "Show guides"}</Button>
    </View>
    <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 6, marginVertical: 8 }}>
      {Object.keys(regions).map(name => <Pressable key={name} onPress={() => setRegion(name)} accessibilityRole="button" accessibilityState={{ selected: region === name }} style={{ padding: 8, borderWidth: 1, borderRadius: 6, borderColor: region === name ? "#2563eb" : "#94a3b8", backgroundColor: region === name ? "#dbeafe" : "#fff" }}><Text style={{ color: "#172554" }}>{name}</Text></Pressable>)}
    </View>
    <Text style={s.small}>{region} · {scale}×</Text>
    <View style={{ width, height, alignSelf: "center", overflow: "hidden", position: "relative" }}>
      <Image accessibilityLabel={`${side} card ${region}`} source={{ uri }} resizeMode="stretch" style={{ position: "absolute", width: width * scale, height: height * scale, left: -x * width * (scale - 1), top: -y * height * (scale - 1) }} />
      {overlay && region === "Full card" ? <View pointerEvents="none" style={{ position: "absolute", top: 0, left: 0, right: 0, bottom: 0, borderWidth: 2, borderColor: "#22d3ee" }}><View style={{ position: "absolute", left: "50%", top: 0, bottom: 0, width: 1, backgroundColor: "#22d3ee" }} /><View style={{ position: "absolute", top: "50%", left: 0, right: 0, height: 1, backgroundColor: "#22d3ee" }} /></View> : null}
    </View>
    <Text style={s.small}>Guides show the geometric midpoint, not detected print borders.</Text>
    <SurfaceImageTools key={uri} uri={uri} />
    <Text style={s.blockTitle}>Estimated centering</Text>
    {[["Left / right", lr], ["Top / bottom", tb]].map(([label, value]) => <View key={label} style={{ marginVertical: 5 }}><Text style={s.small}>{label}: {format(value)}</Text>{Number.isFinite(value) && value >= 0 && value <= 100 ? <View style={{ flexDirection: "row", height: 8, borderRadius: 4, overflow: "hidden" }}><View style={{ width: `${value}%`, backgroundColor: "#2563eb" }} /><View style={{ flex: 1, backgroundColor: "#94a3b8" }} /></View> : null}</View>)}
  </View>;
}

function GradeMeter({ value }) {
  const band = gradeBand(value);
  if (!band) return null;
  return <View accessible accessibilityLabel={`Estimated grade ${value} out of 10`} style={{marginVertical:14}}>
    <View style={{height:20}}><Text style={{position:"absolute",left:`${band.position}%`,transform:[{translateX:-7}],color:band.color}}>▼</Text></View>
    <View style={{flexDirection:"row",gap:2,borderRadius:5,overflow:"hidden"}}>{gradeColors.map((color,i) => <View key={color} style={{flex:1,height:10,backgroundColor:color,opacity:i===band.index?1:.65}}/>)}</View>
    <View style={{flexDirection:"row",justifyContent:"space-between",marginTop:5}}>{[0,2,4,6,8,10].map(n=><Text key={n} style={s.small}>{n}</Text>)}</View>
  </View>;
}

function CardPreview3D({ front, back }) {
  const [angle, setAngle] = useState(0);
  if (Platform.OS !== "web" || !front || !back) return null;
  const showingBack = angle > 90 && angle < 270;
  return <View style={s.previewShelf}>
    <Text style={s.blockTitle}>Card viewer</Text>
    <Text style={s.small}>Switch sides or drag to rotate the preview.</Text>
    <div style={{perspective:700,width:132,height:184,margin:"10px auto"}}>
      <img src={showingBack ? back : front} alt={showingBack ? "Card back" : "Card front"} style={{display:"block",width:"100%",height:"100%",objectFit:"contain",transform:`rotateY(${angle-(showingBack?180:0)}deg)`}} />
    </div>
    <input aria-label="Rotate card" style={{display:"block",width:"100%",maxWidth:240,margin:"0 auto",accentColor:"#704c2d"}} type="range" min="0" max="360" value={angle} onChange={e => setAngle(Number(e.target.value))} />
    <View style={s.viewerButtons}><Button secondary onPress={() => setAngle(0)}>Front</Button><Button secondary onPress={() => setAngle(180)}>Back</Button></View>
  </View>;
}

function ScanGuide() {
  return <View style={s.hero}>
    <View style={s.heroText}>
      <Text style={s.heroTitle}>How to scan your card</Text>
      <Text style={s.heroCopy}>1. Lay the card flat on a dark, matte surface. Use soft light and turn off the flash.</Text>
      <Text style={s.heroCopy}>2. Film the front for 3–5 seconds. Move your phone slowly from straight-on to a shallow angle, keeping all four corners visible.</Text>
      <Text style={s.heroCopy}>3. Without stopping, turn the card over. Hold the blue back in view at the same distance.</Text>
    </View>
    {Platform.OS === "web" ? <figure style={{flex:"1 1 300px",margin:0,padding:16,alignSelf:"center",minWidth:0}}>
      <img src="/phone-scan-guide.svg" alt="Hold the phone above a stationary card, move the phone to a shallow angle, then flip the card and repeat." style={{display:"block",width:"100%",maxWidth:620,margin:"auto"}} />
    </figure> : null}
  </View>;
}

function PrintingLookup({ onSelect, openInitially = false }) {
  const [query, setQuery] = useState("");
  const [setName, setSetName] = useState("");
  const [matches, setMatches] = useState([]);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  async function lookup() {
    setBusy(true); setStatus("Searching catalog…"); setMatches([]);
    try {
      const response = await fetch(`${API_URL}/api/card-lookup?q=${encodeURIComponent(query.trim())}&set_name=${encodeURIComponent(setName.trim())}`);
      if (!response.ok) throw new Error("Catalog lookup failed. Try again.");
      const { matches: rows } = await response.json();
      setMatches(rows);
      setStatus(rows.length ? "Select the exact print to update prices." : "No match. Check the printed name, number and set.");
    } catch (e) { setStatus(e.message); } finally { setBusy(false); }
  }
  return <Fold title="Find or correct the card printing" initialOpen={openInitially}>
    <TextInput value={query} onChangeText={setQuery} accessibilityLabel="Card name and printed number" placeholder="Example: Charizard V 018/159" placeholderTextColor="#c8bcac" style={s.input} />
    <TextInput value={setName} onChangeText={setSetName} accessibilityLabel="Set name" placeholder="Set name (optional)" placeholderTextColor="#c8bcac" style={s.input} />
    <Button disabled={busy || query.trim().length < 3} onPress={lookup}>Find card</Button>
    {status ? <Text accessibilityLiveRegion="polite" style={s.small}>{status}</Text> : null}
    {matches.map(row => <Pressable key={row.tcgdex_id} accessibilityRole="button" style={s.candidate} onPress={() => onSelect(row)}>
      {row.image_url ? <Image accessible={false} style={{width:42,height:58}} resizeMode="contain" source={{uri:row.image_url+"/low.webp"}} /> : null}
      <View style={{flex:1}}><Text style={s.choiceTitle}>{row.card_name}</Text><Text style={s.small}>{row.set_name} · {row.card_number}</Text></View>
    </Pressable>)}
  </Fold>;
}

function Report({ data, selectCandidate }) {
  if (!data) return <View style={s.empty}><Text style={s.spark}>✦</Text><Text style={s.emptyTitle}>No report yet</Text><Text style={s.muted}>Capture both sides or use the sample, then analyze the card.</Text></View>;
  const status = scoreStatus(data.scores);
  return <View style={s.report}>
    {data.demo_only ? <View style={s.demoNotice}><Text style={s.noteTitle}>PREPARED CLASSROOM DEMO — NOT A LIVE GRADE</Text><Text style={s.noteText}>This result and its prices are illustrative values. Use the QR scanner for experimental image-based assessment.</Text></View> : null}
    <View style={s.reportHead}><View style={s.identity}><Text style={s.kicker}>CARD PRINTING</Text><Text style={s.cardName}>{data.card_number === "Unknown" ? "Printing not confirmed" : data.card_name}</Text><Text style={s.muted}>{data.card_number === "Unknown" ? "Try a clearer front photo or search the printed name and number below." : `${data.set_name} · ${data.card_number}`}</Text><Text style={s.small}>{status.label}</Text></View><View style={[s.grade, { borderColor: gradeBand(data.estimated_grade)?.color || status.color, borderWidth: 2 }]}><Text style={s.gradeLabel}>UNOFFICIAL</Text><Text style={s.gradeValue}>{data.estimated_grade}</Text><Text style={s.gradeLabel}>Range {data.grade_range}</Text></View></View>
    {data.card_candidates?.length && (data.card_candidates.length > 1 || data.card_number === "Select below") ? <View style={s.candidateBox}><Text style={s.blockTitle}>Possible card matches</Text><Text style={s.small}>Choose the exact printing to look up its market price.</Text>{data.card_candidates.map((candidate, index) => {
      const selected = candidate.card_name === data.card_name && candidate.card_number === data.card_number && candidate.set_name === data.set_name;
      return <Pressable key={`${candidate.justtcg_id || candidate.card_number}-${index}`} onPress={() => selectCandidate(candidate)} style={[s.candidate, selected && s.selectedCandidate]}><View style={{flex:1}}>{candidate.image_url ? <Image source={{uri:candidate.image_url + "/low.webp"}} resizeMode="contain" style={{width:66,height:90,marginBottom:6}} /> : null}<Text style={s.choiceTitle}>{candidate.card_name}</Text><Text style={s.small}>{candidate.set_name} · {candidate.card_number} · {candidate.variant}</Text></View><Text style={s.selectText}>{selected ? "SELECTED" : "VIEW PRICE"}</Text></Pressable>;
    })}</View> : null}
    {!data.demo_only ? <PrintingLookup onSelect={selectCandidate} openInitially={data.card_number === "Unknown"} /> : null}
    <View style={s.stats}><View style={s.stat}><Text style={s.small}>Raw market estimate</Text><Text style={s.price}>{data.raw_market_price > 0 ? `$${data.raw_market_price.toFixed(2)}` : "No USD quote for this printing"}</Text></View><View style={s.stat}><Text style={s.small}>Modeled graded value (not sale data)</Text><Text style={s.price}>{data.graded_market_price > 0 ? `$${data.graded_market_price.toFixed(2)}` : "Estimate unavailable"}</Text></View></View>
    <Text style={s.small}>Condition estimate: {data.condition}. Measurements are image signals, not graded sub-scores.</Text>
    {data.measurements ? <View style={s.measurementArea}><Text style={s.blockTitle}>Scan measurements</Text><View style={s.measurementGrid}>
      {[
        ["Focus variance", data.measurements.focus_variance, ""],
        ["Bright pixels", data.measurements.highlight_pixels_pct, "%"],
        ["Edge-whitening signal", data.measurements.edge_whitening_signal_pct, "%"],
        ["Corner-wear signal", data.measurements.corner_wear_signal_pct, "%"],
      ].map(([label, value, unit]) => <View key={label} style={s.measurementCell}><Text style={s.statValue}>{Number.isFinite(value) ? value + unit : "Not measured"}</Text><Text style={s.small}>{label}</Text></View>)}
    </View></View> : null}
    {data.measurements?.surface_evaluable === 0 ? <View style={s.note}><Text style={s.noteTitle}>Surface check incomplete</Text><Text style={s.noteText}>Retake with sharp focus and even light. The provisional estimate does not account for scratches on an unreadable face.</Text></View> : null}
    <GradeMeter value={data.estimated_grade} />
    {data.edge_review ? <View style={s.note}><Text style={s.noteTitle}>Edge inspection</Text>
      {["left","right","top","bottom"].filter(side=>data.edge_review[side]).map(side=>{const edge=data.edge_review[side];return <Text key={side} style={s.noteText}>{side[0].toUpperCase()+side.slice(1)}: {edge.status === "retake" ? "Retake — edge not readable" : `${edge.whitening_pct}% bright wear signal${edge.possible_bow ? " · Possible bow; retake straight-on to rule out angle" : ""}`}</Text>;})}
      <Text style={s.small}>Rim evidence: up to {data.measurements?.rim_deduction || 0} points before rounding. A possible bow does not change the grade. These photos don’t measure physical size or thickness.</Text>
    </View> : null}
    {data.repeat_stabilized ? <Text style={s.small}>Repeat scan: kept the earlier, lower estimate. Both faces looked nearly identical and this scan showed no new surface warning.</Text> : null}
    {!data.demo_only ? (data.scan_frames && Platform.OS === "web"
      ? <CardMesh front={data.front_preview} back={data.back_preview} />
      : <CardPreview3D front={data.front_preview} back={data.back_preview} />) : null}
    {data.scan_frames ? <Fold title="Captured scan views" initialOpen>
      <Text style={s.small}>These are the accepted views from your recording. Check that both faces are complete. The 3D preview uses these images; it does not measure depth.</Text>
      {Object.entries(data.scan_frames).map(([side, frames]) => <View key={side} style={s.note}><Text style={s.blockTitle}>{side === "front" ? "Front" : "Back"}</Text><View style={s.stats}>
        {frames.map(frame => <View key={frame.frame} style={{width:"30%", minWidth:0}}><Image accessibilityLabel={`${side} accepted scan view`} source={{uri:frame.face_crop || frame.preview}} resizeMode="contain" style={{width:"100%",height:110}} />{Number.isFinite(frame.seconds) ? <Text style={s.small}>{frame.seconds}s</Text> : null}</View>)}
      </View></View>)}
    </Fold> : null}
    <Fold title="Inspect surface & centering"><CardInspection data={data} /></Fold>
    <Text style={s.blockTitle}>Visible-defect review</Text>{data.defects.map(d => <View key={`${d.category}:${d.result}`} style={s.defect}><View style={[s.dot, d.severity === "none" && s.good]} /><View style={s.defectCopy}><Text style={s.defectTitle}>{d.category}</Text><Text style={s.small}>{d.category === "Photo quality" ? d.result.split(" | Experimental CLIP:")[0] : d.result}</Text></View></View>)}
    <View style={s.note}><Text style={s.noteTitle}>Recommendation</Text><Text style={s.noteText}>{data.recommendation}</Text></View><View style={[s.note, s.greenNote]}><Text style={s.noteTitle}>Selling window</Text><Text style={s.noteText}>{data.selling_window}</Text></View>
    <Text style={s.source}>Identification: {data.identification_mode}{"\n"}Pricing: {data.pricing_source}</Text>
  </View>;
}

function MobileUpload({ sessionId }) {
  const [front, setFront] = useState(null);
  const [back, setBack] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [pickerVersion, setPickerVersion] = useState(0);
  const [mode, setMode] = useState("guided");
  const [hint, setHint] = useState("");
  async function send(videoFile) {
    const video = mode === "video";
    if (video ? !videoFile : (!front || !back)) return setMessage(video ? "Record or choose one clip first." : "Choose both card photos first.");
    setBusy(true); setMessage("");
    try {
      const form = new FormData();
      if (video) {
        form.append("video", videoFile, videoFile.name);
        form.append("card_hint", hint.trim());
      } else {
        form.append("front", front, front.name); form.append("back", back, back.name);
      }
      const response = await fetch(`${API_URL}/api/mobile-sessions/${sessionId}/${video ? "single-video" : "upload"}`, { method:"POST", body:form });
      await apiResult(response, "Phone upload failed");
      setMessage(video ? "✓ Video analysis complete. Check Your results on the laptop." : "✓ Photos sent. Check the laptop and choose Analyze photos.");
      setFront(null); setBack(null); setPickerVersion(value => value + 1);
    } catch (e) { setMessage(e.message || "Could not reach the laptop."); } finally { setBusy(false); }
  }
  function changeMode(next) {
    setMode(next); setFront(null); setBack(null); setMessage(""); setPickerVersion(v => v + 1);
  }
  async function sendGuided(files,adjustments={}) {
    setBusy(true);setMessage("");
    try {
      const form=new FormData();
      for (const [key,file] of Object.entries(files)) form.append(key,file,file.name);
      form.append("two_view","true");
      for(const side of ["front","back"]) if(adjustments[side]) form.append(`${side}_alignment`,JSON.stringify(adjustments[side]));
      form.append("card_hint",hint.trim());
      await apiResult(await fetch(`${API_URL}/api/mobile-sessions/${sessionId}/guided-photos`,{method:"POST",body:form}),"Guided scan failed");
      setMessage("✓ Card report sent. Check the laptop.");setPickerVersion(v=>v+1);
    } catch(e) {setMessage(e.message || "Could not send the card photos.");} finally {setBusy(false);}
  }
  const picker = (label, file, setFile) => <View style={s.mobilePicker}><Text style={s.photoTitle}>{label}</Text><input aria-label={label} key={`${label}-${pickerVersion}`} type="file" accept={mode === "video" ? "video/*" : "image/*"} disabled={busy} onChange={e => setFile(e.target.files?.[0] || null)} style={{fontSize:16,width:"100%",color:"#f4ebdc"}} />{file ? <Text style={s.mobileReady}>✓ {file.name}</Text> : null}</View>;
  return <SafeAreaView style={s.mobilePage}><ScrollView><View style={s.mobileCard}>
    <Text style={s.mobileTitle}>Scan with your phone</Text>
    <View style={[s.stats,{flexWrap:"wrap"}]}><Button secondary={mode !== "guided"} disabled={busy} onPress={() => changeMode("guided")}>Quick photos</Button><ConstructionTab selected={mode === "3d"} disabled={busy} onPress={() => changeMode("3d")} /></View>
    {mode === "3d" ? <ConstructionPanel /> : mode === "guided" || mode === "video" ? <>
      <TextInput style={s.input} value={hint} onChangeText={setHint} placeholder="Card name and number (optional)" placeholderTextColor="#756c61" />
      {mode === "guided" ? <GuidedPhotos key={pickerVersion} disabled={busy} submit={sendGuided} /> : <OneTakeScan key={pickerVersion} disabled={busy} submit={send} />}
    </> : <>
      <Text style={s.muted}>Photograph both sides flat on a dark surface, then select the photos here.</Text>
      {picker("1. Card front",front,setFront)}{picker("2. Card back",back,setBack)}
      <Button onPress={() => send()} disabled={busy || !front || !back}>{busy ? "Working…" : "Send photos to laptop"}</Button>
    </>}
    {message ? <Text accessibilityLiveRegion="polite" style={message.startsWith("✓") ? s.mobileSuccess : s.error}>{message}</Text> : null}
  </View></ScrollView></SafeAreaView>;
}

// An original mascot: a little playing-card critter built from plain Views, so it
// needs no images or extra packages and looks the same on web, iOS and Android.
function DeckBuddy({ step }) {
  const swing = step % 2 ? 1 : -1;   // legs swap and the body bounces every tick
  const blink = step === 7;          // one quick blink per lap
  const spark = (size, extra) => <View style={[s.buddySpark, { width: size, height: size }, extra]} />;
  return <View style={s.runner}>
    {spark(5, { left: 2, top: 22 - swing * 3, opacity: .35 })}
    {spark(7, { left: 12, top: 15 + swing * 3, opacity: .6 })}
    {spark(9, { left: 22, top: 24 - swing * 2, opacity: .9 })}
    <View style={[s.buddyBody, { transform: [{ translateY: swing > 0 ? -4 : 0 }, { rotate: "7deg" }] }]}>
      <View style={s.buddyEyes}><View style={[s.buddyEye, { height: blink ? 1 : 6 }]} /><View style={[s.buddyEye, { height: blink ? 1 : 6 }]} /></View>
      <View style={s.buddyMark} />
    </View>
    <View style={[s.buddyLeg, { left: 42, transform: [{ rotate: `${swing * 30}deg` }] }]} />
    <View style={[s.buddyLeg, { left: 56, transform: [{ rotate: `${-swing * 30}deg` }] }]} />
  </View>;
}



function LoadingRunner() {
  const [step, setStep] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setStep(v => (v + 1) % 20);
    }, 100);

    return () => clearInterval(timer);
  }, []);

  return (
    <View style={s.loadingScene}>
      <View style={[s.loadingTrack, {
        height: 115,
        overflow: "visible",
        justifyContent: "flex-end",
      }]}>
        <View
          style={{
            marginLeft: `${step * 4}%`,
            height: 105,
            justifyContent: "flex-end",
            alignItems: "center",
            alignSelf: "flex-start",
          }}
        >
          <Image
            source={{ uri: "/pikachu-running.gif" }}
            style={{ width: 110, height: 100 }}
            resizeMode="contain"
          />
        </View>
      </View>

      <Text style={s.loadingTitle}>
        Pikachu is checking your card!
      </Text>

      <Text style={s.muted}>
        Scanning corners, edges, centering and surface...
      </Text>
    </View>
  );
}

function Fold({ title, children, initialOpen = false }) {
  const [open, setOpen] = useState(initialOpen);
  return <View style={s.fold}>
    <Pressable accessibilityRole="button" accessibilityState={{expanded:open}} onPress={() => setOpen(value => !value)} style={s.foldHeader}>
      <Text style={s.blockTitle}>{title}</Text><Text style={s.blockTitle}>{open ? "−" : "+"}</Text>
    </Pressable>
    {open ? children : null}
  </View>;
}

function DesktopApp() {
  const [scanMode, setScanMode] = useState(Platform.OS === "web" ? "guided" : "photo");
  const [stage, setStage] = useState("scan");
  const pageRef = useRef(null);
  const [photos, setPhotos] = useState({ Front: null, Back: null });
  const [cameraSide, setCameraSide] = useState(null);
  const [cardId, setCardId] = useState("charizard-ex-223");
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [cardHint, setCardHint] = useState("");
  const [phoneSession, setPhoneSession] = useState(null);
  const lastPhoneUpload = useRef(0);
  const lastPhoneVideo = useRef(0);
  const [phoneLinkStatus, setPhoneLinkStatus] = useState("Connecting to Cloudflare…");
  const [phoneLinkReady, setPhoneLinkReady] = useState(false);
  const [qrRetry, setQrRetry] = useState(0);
  const samples = sampleCards[cardId] || sampleCards["charizard-ex-223"];
  function selectDemo(card) {
    setCardId(card.id);
    setPhotos({ Front: null, Back: null });
    setCardHint(`${card.title} ${card.number}`);
    setError("");
    setResult(null);
  }

  useEffect(() => { refreshHistory(); }, []);
  useEffect(() => { if (result) setStage("result"); }, [result]);
  useEffect(() => { pageRef.current?.scrollTo({y:0,animated:false}); }, [stage]);
  useEffect(() => {
    if (Platform.OS !== "web") return;
    let stopped = false, timer, controller;
    const sessionId = phoneSession?.session_id;
    const sessionBase = phoneSession?.upload_url?.split("/?mobile_session=")[0];
    let failures = 0;
    const discover = async () => {
      controller = new AbortController();
      const deadline = setTimeout(() => controller.abort(), 8000);
      try {
        const response = await fetch(`${API_URL}/api/public-url`, {signal:controller.signal, cache:"no-store"});
        const body = await response.json();
        if (!response.ok || !body.url) throw new Error(body.detail || "Phone link unavailable.");
        if (stopped) return;
        const base = body.url.replace(/\/+$/, "");
        if (!sessionId || base !== sessionBase) {
          const next = await createPhoneSession(base, controller.signal);
          if (stopped) return;
          lastPhoneUpload.current = 0;
          lastPhoneVideo.current = 0;
          setPhoneSession(next);
        }
        failures = 0;
        setPhoneLinkReady(true);
        setPhoneLinkStatus("Phone link active");
      } catch (e) {
        if (stopped) return;
        failures += 1;
        setPhoneLinkReady(false);
        setPhoneLinkStatus(sessionId ? "Reconnecting — your QR may be temporarily offline." : failures < 2 ? "Connecting to Cloudflare…" : "Cloudflare is unavailable or rate-limited. Retrying automatically.");
      } finally {
        clearTimeout(deadline);
        if (!stopped) timer = setTimeout(discover, failures ? Math.min(30000, 5000 * failures) : 10000);
      }
    };
    discover();
    return () => { stopped = true; clearTimeout(timer); controller?.abort(); };
  }, [phoneSession?.session_id, phoneSession?.upload_url, qrRetry]);
  useEffect(() => {
    if (!phoneSession?.session_id) return;
    let stopped = false, pending = false;
    const timer = setInterval(async () => {
      if (pending || stopped) return;
      pending = true;
      try {
        const response = await fetch(`${API_URL}/api/mobile-sessions/${phoneSession.session_id}`);
        if (stopped) return;
        if (response.status === 404) {
          setPhoneLinkReady(false);
          setPhoneSession(null);
          return;
        }
        if (!response.ok) return;
        const status = await response.json();
        if (stopped) return;
        setPhoneSession(old => old?.session_id === status.session_id ? {...old,...status,qr_data_url:status.qr_data_url || old.qr_data_url} : old);
        if ((status.upload_count || 0) > lastPhoneUpload.current) {
          lastPhoneUpload.current = status.upload_count;
          await receivePhonePhotos(phoneSession.session_id);
          setScanMode("photo"); setStage("scan");
        }
        if ((status.video_count || 0) > lastPhoneVideo.current) {
          const report = await apiResult(await fetch(`${API_URL}/api/mobile-sessions/${phoneSession.session_id}/video-report`), "Could not load phone result");
          if (status.video_count > lastPhoneVideo.current) {
            lastPhoneVideo.current = status.video_count;
            setError(""); setResult(report);
          }
        }
      } catch {} finally { pending = false; }
    }, 1500);
    return () => { stopped = true; clearInterval(timer); };
  }, [phoneSession?.session_id]);
  async function refreshHistory() { try { const r = await fetch(`${API_URL}/api/assessments`); if (r.ok) setHistory(await r.json()); } catch {} }
  async function appendPhoto(form, key, photo, sample) {
    if (Platform.OS === "web") { const response = await fetch(photo?.manualUri || photo?.uri || sample); if (!response.ok) throw new Error(`Could not read the ${key} photo.`); form.append(key, await response.blob(), photo?.name || `sample_${key}.jpg`); }
    else if (photo) form.append(key, { uri: photo.uri, name: photo.name, type: photo.type });
    else throw new Error(`Capture the card ${key} before analyzing on a phone.`);
  }
  async function clipPhoto(side, photo, requestedRotation = photo.rotation || 0) {
    const nextPhoto = { ...photo, rotation: requestedRotation, scanning: true };
    setPhotos(old => ({ ...old, [side]: nextPhoto }));
    try {
      const form = new FormData();
      if (Platform.OS === "web") {
        const response = await fetch(photo.uri);
        form.append("image", await response.blob(), photo.name);
      } else form.append("image", { uri: photo.uri, name: photo.name, type: photo.type });
      form.append("rotation", String(requestedRotation));
      form.append("side", side.toLowerCase());
      const response = await fetch(`${API_URL}/api/crop`, { method: "POST", body: form });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Card clipping failed.");
      setPhotos(old => ({ ...old, [side]: { ...photo, rotation: requestedRotation, previewUri: body.preview, boundaryDetected: body.boundary_detected, scanning: false } }));
    } catch (e) {
      setPhotos(old => ({ ...old, [side]: { ...photo, boundaryDetected: false, scanning: false } }));
      setError(e.message || "Could not clip the card image.");
    }
  }
  async function createPhoneSession(baseUrl, signal) {
    const form = new FormData(); form.append("public_base_url", baseUrl);
    const response = await fetch(`${API_URL}/api/mobile-sessions`, {method:"POST",body:form,signal});
    return await apiResult(response, "Could not create QR session");
  }
  async function receivePhonePhotos(sessionId) {
    const [frontResponse, backResponse] = await Promise.all([fetch(`${API_URL}/api/mobile-sessions/${sessionId}/image/front`), fetch(`${API_URL}/api/mobile-sessions/${sessionId}/image/back`)]);
    const frontPhoto = {uri:URL.createObjectURL(await frontResponse.blob()),name:"Phone card front.jpg",type:"image/jpeg",rotation:0};
    const backPhoto = {uri:URL.createObjectURL(await backResponse.blob()),name:"Phone card back.jpg",type:"image/jpeg",rotation:0};
    setCardHint(""); setResult(null);
    await Promise.all([clipPhoto("Front",frontPhoto),clipPhoto("Back",backPhoto)]);
  }
  async function analyze(sampleOnly = false) {
    if (!sampleOnly && (!photos.Front || !photos.Back)) {
      setError("Add both sides of your card before scanning.");
      return;
    }
    setLoading(true); setError(""); setResult(null);
    try {
      const form = new FormData();
      const selected = demoCards.find(card => card.id === cardId);
      await appendPhoto(form, "front", sampleOnly ? null : photos.Front, samples.Front);
      await appendPhoto(form, "back", sampleOnly ? null : photos.Back, samples.Back);
      form.append("card_id", cardId);
      form.append("card_hint", sampleOnly && selected ? `${selected.title} ${selected.number}` : cardHint);
      form.append("set_hint", sampleOnly ? selected?.set || "" : "");
      if (!sampleOnly) for (const [side, photo] of [["front", photos.Front], ["back", photos.Back]]) {
        form.append(`${side}_rotation`, String(photo?.rotation || 0));
        form.append(`${side}_manual`, String(!!photo?.manualUri));
      }
      const body = await apiResult(await fetch(`${API_URL}/api/assessments`, { method: "POST", body: form }), "Photo analysis failed");
      setResult(body);
      await refreshHistory();
    } catch (e) { setError(e.message || "Cannot reach the DeckFlow API."); } finally { setLoading(false); }
  }
  async function analyzeVideos(video) {
    setLoading(true); setError(""); setResult(null);
    try {
      const form = new FormData();
      form.append("video", video, video.name);
      form.append("card_hint", cardHint);
      const body = await apiResult(await fetch(`${API_URL}/api/assessments/single-video`, {method:"POST",body:form}), "Video analysis failed");
      setResult(body);
      await refreshHistory();
    } catch (e) { setError(e.message || "Video analysis failed."); } finally { setLoading(false); }
  }
  async function analyzeGuided(files,adjustments={}) {
    setLoading(true);setError("");setResult(null);
    try {
      const form=new FormData();
      for (const [key,file] of Object.entries(files)) form.append(key,file,file.name);
      form.append("two_view","true");
      for(const side of ["front","back"]) if(adjustments[side]) form.append(`${side}_alignment`,JSON.stringify(adjustments[side]));
      form.append("card_hint",cardHint.trim());
      setResult(await apiResult(await fetch(`${API_URL}/api/assessments`,{method:"POST",body:form}),"Guided scan failed"));
      await refreshHistory();
    } catch(e) {setError(e.message || "Could not grade the card photos.");} finally {setLoading(false);}
  }
  async function selectCandidate(candidate) {
    if (!result) return;
    setError("");
    try {
      const response = await fetch(`${API_URL}/api/candidate-price`, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...candidate,estimated_grade:result.estimated_grade,condition:result.condition})});
      const priced = await response.json(); if (!response.ok) throw new Error(priced.detail || "Could not load that card's price.");
      setResult(old => old?.assessment_id !== result.assessment_id ? old : ({...old,...priced,
        card_candidates: [...(old.card_candidates || []).filter(item => item.tcgdex_id !== candidate.tcgdex_id), candidate],
        identification_mode:"Printing confirmed by you. Grade still comes from your scan."}));
    } catch (e) { setError(e.message || "Could not load that card's price."); }
  }
  return <View style={s.background}>
    <View pointerEvents="none" style={StyleSheet.absoluteFill}><Image accessible={false} source={{uri:"/sample_data/library-background.webp"}} style={s.siteArt} resizeMode="cover" /></View>
    <SafeAreaView style={s.safe}><StatusBar style="light" />{cameraSide && <Camera side={cameraSide} close={() => setCameraSide(null)} captured={p => { const side = cameraSide; if (side === "Front") setCardHint(""); setCameraSide(null); clipPhoto(side, p); }} />}
    <ScrollView ref={pageRef} contentContainerStyle={s.page}>
      <View style={s.header}><View style={s.brand}><View style={s.logo}><Text style={s.logoText}>DF</Text></View><View><Text style={s.brandTitle}>DeckFlow</Text><Text style={s.small}>Card scanning studio</Text></View></View><View style={s.badge}><Text style={s.badgeText}>Collector’s workbench</Text></View></View>
      <View style={s.stageBar}>
        <Button secondary={stage !== "scan"} disabled={loading} onPress={() => setStage("scan")}>1. Capture card</Button>
        <Button secondary={stage !== "result"} disabled={!result || loading} onPress={() => setStage("result")}>2. Identify & review</Button>
      </View>
      {error ? <Text accessibilityRole="alert" style={s.error}>{error}</Text> : null}
      {loading ? <View style={s.panel}><LoadingRunner /></View> : null}
      <View testID="capture-panel" style={[s.panel, (stage !== "scan" || loading) && {display:"none"}]}>
        <Text style={s.panelTitle}>Scan a card</Text>
        <Text style={s.muted}>Choose one way to capture it. We’ll look up the printing and show the scan report next.</Text>
        <View style={s.stageBar}>
          <Button secondary={!(["guided","photo"].includes(scanMode))} onPress={() => {setScanMode(Platform.OS === "web" ? "guided" : "photo");setError("");}}>Quick photos</Button>
          <Button secondary={scanMode !== "phone"} onPress={() => {setScanMode("phone");setError("");}}>Phone QR</Button>
          <ConstructionTab selected={scanMode === "3d"} onPress={() => {setScanMode("3d");setError("");}} />
          <Button secondary={scanMode !== "sample"} onPress={() => {setScanMode("sample");setError("");}}>Try a sample</Button>
        </View>
        {scanMode !== "sample" && scanMode !== "phone" && scanMode !== "3d" ? <Fold title="Optional: enter the printed card number"><TextInput value={cardHint} onChangeText={setCardHint} placeholder="Example: Pikachu 025/165" style={s.input} placeholderTextColor="#756c61" /></Fold> : null}
        {scanMode === "guided" && stage === "scan" ? <GuidedPhotos disabled={loading} submit={analyzeGuided} /> : null}
        <View style={scanMode !== "photo" && {display:"none"}}>
          <View style={s.photos}>{["Front","Back"].map(side => <View key={side} style={s.photoSlot}>
            <Text style={s.blockTitle}>{side} photo</Text>
            <View style={s.photoPreview}>{photos[side] ? <Image source={{uri:photos[side].rotation ? photos[side].previewUri || photos[side].uri : photos[side].uri}} resizeMode="contain" style={s.captureImage} /> : <View style={s.targetCard}><Text style={[s.small,{textAlign:"center"}]}>Keep all four corners in frame</Text></View>}</View>
            {photos[side]?.boundaryDetected === false ? <Text style={s.small}>Showing the full photo. Retake from farther back with all four edges visible.</Text> : null}
            {Platform.OS === "web" ? <input style={{width:"100%",boxSizing:"border-box",font:"inherit"}} aria-label={side+" photo"} type="file" accept="image/jpeg,image/png,image/webp" onChange={event => {const file=event.target.files?.[0]; if(file) clipPhoto(side,{uri:URL.createObjectURL(file),name:file.name,type:file.type,rotation:0});event.target.value="";}} /> : null}
            <Button secondary onPress={() => setCameraSide(side)}>Use camera</Button>
            {photos[side] ? <Button secondary disabled={photos[side].scanning} onPress={() => clipPhoto(side,photos[side],((photos[side].rotation || 0)+1)%4)}>Rotate photo</Button> : null}
          </View>)}</View>
          <Button onPress={() => analyze(false)} disabled={loading || !photos.Front || !photos.Back || photos.Front.scanning || photos.Back.scanning || photos.Front.boundaryDetected === false || photos.Back.boundaryDetected === false}>Identify and grade</Button>
        </View>
        {scanMode === "phone" ?
        <View style={s.phoneBox}><Text style={s.phoneTitle}>Use your phone camera</Text><Text style={s.small}>Scan once, then keep this page open. Capture the front and back, adjust the card corners, then send the report from your phone.</Text>{phoneSession ? <View style={s.qrRow}><Image source={{uri:phoneSession.qr_data_url}} style={s.qrImage} /><View style={{flex:1}}><Text style={s.phoneState}>{phoneSession.upload_count ? `✓ ${phoneSession.upload_count} card${phoneSession.upload_count === 1 ? "" : "s"} received · ready for another` : "● Ready for your first card"}</Text><Text style={s.small}>{phoneLinkStatus}</Text><Text selectable style={s.small}>{phoneSession.upload_url}</Text></View></View> : <View style={s.qrLoading}><ActivityIndicator color="#72f5ea" /><Text style={s.small}>{phoneLinkStatus}</Text></View>}{!phoneLinkReady ? <Button secondary onPress={() => {setPhoneLinkStatus("Checking Cloudflare…");setQrRetry(n => n + 1);}}>Check connection again</Button> : null}</View>
 : null}
        {scanMode === "3d" ? <ConstructionPanel /> : null}
        {scanMode === "sample" ? <View style={s.demoPanel}><Text style={s.blockTitle}>Choose a sample to analyze</Text><View style={s.demoChoices}>{demoCards.map(card => <Pressable key={card.id} accessibilityRole="button" accessibilityState={{selected:cardId===card.id}} onPress={() => selectDemo(card)} style={[s.demoChoice,cardId===card.id && s.demoSelected]}><Image source={{uri:sampleCards[card.id].Front}} resizeMode="contain" style={s.demoCardImage}/><Text style={s.choiceTitle}>{card.title}</Text><Text style={s.small}>{card.set} · {card.number}</Text></Pressable>)}</View><Button onPress={() => analyze(true)}>Analyze sample</Button></View> : null}
        <Fold title="How to get a clear scan"><ScanGuide /></Fold>
      </View>
      {stage === "result" && !loading && result ? <View testID="report-panel" style={s.panel}><Text style={s.panelTitle}>Your scan report</Text><Report key={result.assessment_id} data={result} selectCandidate={selectCandidate} /><Button secondary onPress={() => {setPhotos({Front:null,Back:null});setCardHint("");setError("");setResult(null);setStage("scan");}}>Scan another card</Button></View> : null}

      <Fold title="Recent assessments">
      <View>{history.length ? <View style={s.history}>{history.map(x => <Pressable key={x.created_at} onPress={() => {setResult(x);setStage("result");}} style={s.historyItem}><View><Text style={s.choiceTitle}>{x.card_name}</Text><Text style={s.small}>{x.set_name} · {x.card_number}</Text></View><View style={s.historyRight}><Text style={s.historyGrade}>{x.estimated_grade}</Text><Text style={s.small}>${x.raw_market_price.toFixed(2)} raw</Text></View></Pressable>)}</View> : <Text style={s.muted}>No assessments saved in this session.</Text>}</View>
      </Fold>
    </ScrollView></SafeAreaView></View>;
}

const demoStyles = {
  demoPanel:{backgroundColor:"#f6f5ec",borderWidth:1,borderColor:"#dddcc9",padding:12,borderRadius:12,marginTop:14,marginBottom:12,gap:8},
  demoChoices:{flexDirection:"row",flexWrap:"wrap",gap:9},
  demoChoice:{flexGrow:1,flexBasis:135,maxWidth:195,borderWidth:2,borderColor:"#dddcc9",backgroundColor:"white",borderRadius:11,alignItems:"center",padding:8,gap:3},
  demoSelected:{borderColor:"#267b52"},
  demoCardImage:{width:100,height:139},
  demoHint:{fontSize:10,color:"#267b52",fontWeight:"800"},
  demoNotice:{padding:11,backgroundColor:"#fff2dc",borderWidth:1,borderColor:"#d7a866",borderRadius:10,marginBottom:13},
};
const s = StyleSheet.create({sampleBackUpright:{transform:[{rotate:"90deg"}],height:230,width:"100%"},...demoStyles,background:{flex:1,backgroundColor:"#f3ead8"},backgroundImage:{opacity:.34},safe:{flex:1,backgroundColor:"rgba(250,247,239,.72)"},page:{width:"100%",maxWidth:1220,alignSelf:"center",padding:24,gap:20},header:{flexDirection:"row",justifyContent:"space-between",alignItems:"center"},brand:{flexDirection:"row",alignItems:"center",gap:12},logo:{width:48,height:48,borderRadius:12,backgroundColor:"#173c2e",alignItems:"center",justifyContent:"center"},logoText:{color:"white",fontWeight:"800"},brandTitle:{fontSize:20,fontWeight:"800",color:"#18201d"},badge:{backgroundColor:"rgba(223,232,223,.94)",paddingVertical:8,paddingHorizontal:12,borderRadius:30},badgeText:{color:"#24533e",fontSize:12,fontWeight:"800"},hero:{maxWidth:760,paddingVertical:26},kicker:{color:"#a75d39",letterSpacing:2,fontSize:11,fontWeight:"800",marginBottom:10},heroTitle:{fontSize:46,lineHeight:49,fontWeight:"700",color:"#18201d",marginBottom:14},heroCopy:{fontSize:16,lineHeight:25,color:"#4f5853"},grid:{flexDirection:"row",gap:20,alignItems:"flex-start",flexWrap:"wrap"},panel:{backgroundColor:"rgba(255,255,255,.94)",borderRadius:18,padding:24,minWidth:320,flexGrow:1,flexBasis:480,boxShadow:"0 12px 38px rgba(36,57,47,.14)"},step:{color:"#a75d39",fontSize:11,fontWeight:"800",letterSpacing:1},panelTitle:{fontSize:19,fontWeight:"800",color:"#18201d",marginVertical:6},muted:{color:"#747d78",fontSize:13,lineHeight:19},small:{color:"#7c8580",fontSize:11},input:{borderWidth:1,borderColor:"#bfcac3",backgroundColor:"white",borderRadius:10,padding:12,marginTop:14,color:"#18201d"},sampleLabel:{fontSize:9,fontWeight:"800",letterSpacing:1,color:"#858b87",marginTop:13},sampleChoices:{flexDirection:"row",gap:6,flexWrap:"wrap",marginVertical:8},sampleChoice:{borderWidth:1,borderColor:"#dfe4df",borderRadius:20,paddingVertical:7,paddingHorizontal:10},activeChoice:{backgroundColor:"#eaf2ed",borderColor:"#35664f"},choiceTitle:{fontWeight:"800",color:"#26332d"},photos:{flexDirection:"row",gap:12,flexWrap:"wrap"},photo:{flex:1,minWidth:175,borderWidth:1,borderColor:"#dfe4df",borderRadius:14,padding:11,gap:8},photoTitle:{fontWeight:"800",color:"#26332d"},cardImage:{width:"100%",height:230,backgroundColor:"#edf0ed",borderRadius:9},button:{backgroundColor:"#173c2e",borderRadius:11,paddingVertical:13,paddingHorizontal:16,alignItems:"center",marginTop:10},secondaryButton:{backgroundColor:"white",borderWidth:1,borderColor:"#bfcac3"},dim:{opacity:.6},buttonText:{color:"white",fontWeight:"800",fontSize:13},secondaryText:{color:"#173c2e"},error:{color:"#9b3a2d",backgroundColor:"#fff0ed",padding:11,borderRadius:9,marginTop:10},disclaimer:{color:"#858b87",fontSize:10,textAlign:"center",marginTop:11},empty:{minHeight:360,alignItems:"center",justifyContent:"center",gap:8},spark:{fontSize:32,color:"#a75d39"},emptyTitle:{fontWeight:"800",color:"#38423d"},report:{marginTop:14},reportHead:{flexDirection:"row",justifyContent:"space-between",gap:12},identity:{flex:1},cardName:{fontSize:27,fontWeight:"800",color:"#18201d",marginBottom:5},grade:{backgroundColor:"#173c2e",borderRadius:14,padding:13,minWidth:105,alignItems:"center"},gradeLabel:{fontSize:9,color:"white"},gradeValue:{fontSize:38,fontWeight:"800",color:"white"},stats:{flexDirection:"row",gap:7,marginVertical:15},stat:{flex:1,backgroundColor:"#f3f5f2",borderRadius:10,padding:10},statValue:{fontSize:12,fontWeight:"800",color:"#26332d"},price:{fontSize:20,fontWeight:"800",color:"#18201d"},blockTitle:{fontSize:13,fontWeight:"800",color:"#26332d"},defect:{flexDirection:"row",gap:9,paddingVertical:9,borderBottomWidth:1,borderBottomColor:"#edf0ed"},dot:{width:8,height:8,borderRadius:4,backgroundColor:"#c5944e",marginTop:4},good:{backgroundColor:"#4d9a72"},defectTitle:{fontSize:12,fontWeight:"800",color:"#26332d"},note:{backgroundColor:"#fff5e9",borderLeftWidth:3,borderLeftColor:"#bd714c",padding:11,borderRadius:8,marginTop:9},greenNote:{backgroundColor:"#edf5f0",borderLeftColor:"#3f775d"},noteTitle:{fontSize:11,fontWeight:"800",color:"#26332d"},noteText:{fontSize:11,color:"#615f5b",marginTop:3},source:{fontSize:9,color:"#858b87",lineHeight:14,marginTop:11},history:{flexDirection:"row",flexWrap:"wrap",gap:9,marginTop:12},historyItem:{minWidth:210,flexGrow:1,flexDirection:"row",justifyContent:"space-between",backgroundColor:"#f3f5f2",borderRadius:10,padding:12},historyRight:{alignItems:"flex-end"},historyGrade:{fontSize:18,fontWeight:"800",color:"#173c2e"},attribution:{fontSize:9,color:"#615f5b",textAlign:"center",backgroundColor:"rgba(255,255,255,.75)",padding:6,borderRadius:8},cameraPage:{flex:1,backgroundColor:"#111a16",padding:20},cameraHeader:{flexDirection:"row",justifyContent:"space-between",alignItems:"center",marginBottom:15},lightKicker:{color:"#d9ff79",fontSize:11,fontWeight:"800",letterSpacing:2},cameraTitle:{color:"white",fontSize:21,fontWeight:"800"},close:{color:"white",fontWeight:"800",padding:10},cameraFrame:{flex:1,borderRadius:16,overflow:"hidden"},guide:{position:"absolute",top:"8%",bottom:"8%",left:"28%",right:"28%",borderWidth:3,borderColor:"#d9ff79",borderRadius:15,alignItems:"center",justifyContent:"flex-end"},guideText:{backgroundColor:"#d9ff79",color:"#173c2e",fontSize:10,fontWeight:"800",padding:6},permission:{flex:1,justifyContent:"center",alignItems:"center",padding:30},permissionText:{color:"white",textAlign:"center"}
});

Object.assign(s, StyleSheet.create({
  guideLayer:{...StyleSheet.absoluteFillObject,alignItems:"center",justifyContent:"center"},
  guide:{width:"42%",maxWidth:390,aspectRatio:2.5/3.5,borderWidth:4,borderColor:"#d9ff79",borderRadius:18,alignItems:"center",justifyContent:"flex-end"},
  aiStatus:{flexDirection:"row",alignItems:"center",gap:9,backgroundColor:"#edf7f0",borderWidth:1,borderColor:"#b9dbc5",borderRadius:10,padding:10,marginVertical:12},
  liveDot:{width:10,height:10,borderRadius:5,backgroundColor:"#25a55f",boxShadow:"0 0 0 4px rgba(37,165,95,.15)"},
  aiLive:{fontSize:10,fontWeight:"900",letterSpacing:1.2,color:"#16713f"},
  phoneBox:{backgroundColor:"#f6f8f6",borderWidth:1,borderColor:"#d6e0d9",borderRadius:12,padding:12,marginBottom:12},phoneTitle:{fontSize:13,fontWeight:"900",color:"#173c2e"},qrRow:{flexDirection:"row",alignItems:"center",gap:12,marginTop:12},qrImage:{width:132,height:132,backgroundColor:"white"},phoneState:{fontWeight:"900",color:"#16713f",marginBottom:6},
  qrLoading:{minHeight:90,flexDirection:"row",alignItems:"center",justifyContent:"center",gap:10},
  mobilePage:{flex:1,backgroundColor:"#eef3ee",padding:18,justifyContent:"center"},mobileCard:{backgroundColor:"white",borderRadius:18,padding:20,gap:14,maxWidth:520,width:"100%",alignSelf:"center"},mobileTitle:{fontSize:27,fontWeight:"900",color:"#18201d"},mobilePicker:{borderWidth:1,borderColor:"#d6e0d9",borderRadius:12,padding:14,gap:9},mobileReady:{color:"#16713f",fontWeight:"800"},mobileSuccess:{color:"#16713f",fontWeight:"800",backgroundColor:"#edf7f0",padding:12,borderRadius:9}
  ,candidateBox:{marginTop:4,marginBottom:14,backgroundColor:"#fffaf0",borderWidth:1,borderColor:"#ead9b8",borderRadius:12,padding:11,gap:7}
  ,candidate:{flexDirection:"row",alignItems:"center",gap:10,borderWidth:1,borderColor:"#e3ddd0",backgroundColor:"white",borderRadius:10,padding:10}
  ,selectedCandidate:{borderColor:"#3f775d",backgroundColor:"#edf5f0"}
  ,selectText:{fontSize:9,fontWeight:"900",letterSpacing:.7,color:"#a75d39"}
  ,loadingScene:{minHeight:360,justifyContent:"center",paddingHorizontal:22}
  ,loadingTrack:{height:54,justifyContent:"flex-end",borderBottomWidth:3,borderBottomColor:"#d8c8aa",marginBottom:17,overflow:"hidden"}
  ,runner:{width:78,height:50}
  ,buddyBody:{position:"absolute",left:34,top:2,width:32,height:38,borderRadius:7,backgroundColor:"#fff8e6",borderWidth:3,borderColor:"#26332d",alignItems:"center",paddingTop:6}
  ,buddyEyes:{flexDirection:"row",gap:7,paddingLeft:4,height:6,alignItems:"center"}
  ,buddyEye:{width:5,borderRadius:3,backgroundColor:"#26332d"}
  ,buddyMark:{width:9,height:9,marginTop:7,backgroundColor:"#e0a526",transform:[{rotate:"45deg"}]}
  ,buddyLeg:{position:"absolute",top:38,width:6,height:12,borderRadius:3,backgroundColor:"#26332d"}
  ,buddySpark:{position:"absolute",backgroundColor:"#e0a526",transform:[{rotate:"45deg"}]}
  ,loadingTitle:{fontSize:18,fontWeight:"900",color:"#26332d",marginBottom:5}
  ,handNote:{alignSelf:"flex-start",marginTop:18,color:"#7b533e",fontSize:13,fontStyle:"italic",backgroundColor:"rgba(255,248,218,.88)",paddingVertical:8,paddingHorizontal:12,borderRadius:5,transform:[{rotate:"-1deg"}]}
}));

const brass = "#704c2d", ink = "#2b231d", quiet = "#66564a", line = "#e4d7c7", tile = "#f7f0e7";
const workbench = {
  background:{flex:1,backgroundColor:"#f3ebe0"},
  safe:{flex:1,backgroundColor:"rgba(35,27,20,.40)"},
  siteArt:{width:"100%",height:"100%"},
  header:{...s.header,backgroundColor:"#fffaf3",borderRadius:14,padding:12,gap:8,flexWrap:"wrap"},
  panel:{backgroundColor:"#fff",borderRadius:18,padding:22,borderWidth:1,borderColor:line,minWidth:0,width:"100%",flexGrow:0,flexShrink:0,boxShadow:"0 8px 24px rgba(44,31,78,.12)"},
  hero:{flexDirection:"row",flexWrap:"wrap",alignItems:"stretch",backgroundColor:"#231a43",borderRadius:18,overflow:"hidden"},
  heroText:{flexGrow:1,flexBasis:280,padding:28,justifyContent:"center"},
  heroTitle:{...s.heroTitle,fontSize:37,lineHeight:41,maxWidth:550,color:"#fff"},
  heroCopy:{...s.heroCopy,maxWidth:440,color:"#e7def5",marginTop:5},
  previewShelf:{backgroundColor:tile,borderColor:line,borderWidth:1,borderRadius:14,padding:14,gap:5},
  viewerButtons:{flexDirection:"row",justifyContent:"center",gap:8},
  measurementArea:{marginTop:14,gap:8},
  measurementGrid:{flexDirection:"row",flexWrap:"wrap",gap:6},
  measurementCell:{backgroundColor:tile,borderRadius:8,padding:9,minWidth:112,flexGrow:1,flexBasis:"43%"},
  defectCopy:{flex:1,minWidth:0},
  stageBar:{flexDirection:"row",flexWrap:"wrap",gap:8,marginBottom:14},
  photoSlot:{flexGrow:1,flexBasis:230,minWidth:0,borderWidth:1,borderColor:line,borderRadius:12,padding:12,gap:10},
  photoPreview:{height:156,alignItems:"center",justifyContent:"center",backgroundColor:tile,borderRadius:8},
  captureImage:{width:"100%",height:"100%"},
  targetCard:{alignSelf:"center",width:105,height:146,borderWidth:2,borderStyle:"dashed",borderColor:line,borderRadius:10,padding:10,justifyContent:"center"},
  reportHead:{...s.reportHead,flexWrap:"wrap",alignItems:"flex-start"},
  identity:{flexGrow:1,flexBasis:175,minWidth:0},
  fold:{backgroundColor:"#fffaf3",borderWidth:1,borderColor:line,borderRadius:12,padding:12,marginTop:10,flexShrink:0,gap:10},
  foldHeader:{flexDirection:"row",justifyContent:"space-between",alignItems:"center",minHeight:30},
};
for (const key of ["brandTitle","panelTitle","blockTitle","phoneTitle","emptyTitle","cardName","choiceTitle","statValue","price","defectTitle","noteTitle","photoTitle","mobileTitle","loadingTitle"]) workbench[key] = {...s[key],color:ink};
for (const key of ["small","muted","noteText","source","disclaimer"]) workbench[key] = {...s[key],color:quiet};
for (const key of ["kicker","step","badgeText","spark","phoneState","selectText","demoHint","aiLive","historyGrade","mobileReady"]) workbench[key] = {...s[key],color:brass};
for (const key of ["badge","note","greenNote","stat","historyItem","demoPanel","demoChoice","demoNotice","phoneBox","aiStatus","candidateBox","candidate","photo","mobilePicker","cardImage","grade"]) workbench[key] = {...s[key],backgroundColor:tile,borderColor:line};
Object.assign(s, StyleSheet.create({
  ...workbench,
  logo:{...s.logo,backgroundColor:brass,borderWidth:1,borderColor:brass},
  input:{...s.input,backgroundColor:tile,color:ink,borderColor:line},
  button:{...s.button,backgroundColor:brass},
  buttonText:{...s.buttonText,color:"#fff"},
  secondaryButton:{...s.secondaryButton,backgroundColor:tile,borderColor:line},
  secondaryText:{...s.secondaryText,color:brass},
  selectedCandidate:{borderColor:brass,backgroundColor:"#eee9ff"},
  demoSelected:{borderColor:brass},
  defect:{...s.defect,borderBottomColor:line},
  mobilePage:{...s.mobilePage,backgroundColor:"#f3ebe0"},
  mobileCard:{...s.mobileCard,backgroundColor:"#fff"},
  gradeLabel:{...s.gradeLabel,color:quiet},
  gradeValue:{...s.gradeValue,color:ink},
}));

export default function App() {
  const sessionId = Platform.OS === "web" && typeof window !== "undefined" ? new URLSearchParams(window.location.search).get("mobile_session") : null;
  return sessionId ? <MobileUpload sessionId={sessionId} /> : <DesktopApp />;
}
