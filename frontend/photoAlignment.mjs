export function guideBox(width,height) {
  const h=Math.min(height*.77,width*.80*1.4), w=h/1.4;
  return {x:(width-w)/2,y:(height-h)/2,w,h};
}

export function alignedCorners(points,width,height) {
  if (!Array.isArray(points)||points.length!==4||!width||!height) return false;
  const {x,y,w,h}=guideBox(width,height);
  const target=[[x,y],[x+w,y],[x+w,y+h],[x,y+h]];
  const fits=(p,t)=>Array.isArray(p)&&Math.abs(p[0]*width-t[0])<=w*.19&&Math.abs(p[1]*height-t[1])<=h*.15;
  return target.every(t=>points.some(p=>fits(p,t)));
}

export function nextSteady(previous,corners,at) {
  if (!corners) return null;
  const comparable=previous&&at-previous.last<=1300&&[previous.first,previous.corners].every(prior=>
    corners.every(([x,y],i)=>Math.hypot(x-prior[i][0],y-prior[i][1])<=.027));
  return comparable ? {...previous,count:previous.count+1,corners,last:at} : {count:1,start:at,last:at,corners,first:corners};
}
