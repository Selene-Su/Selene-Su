// Optional pixel-art authoring tool. Run with Node and pngjs 7 to rebuild
// kitten.png and route.csv after editing poses. The regular profile update
// reads the baked art and uses Python only. Each design pixel is stored 2x.
const fs = require('node:fs'), path = require('node:path')
const {PNG} = require('pngjs')
const {sin,cos,PI,round,min,max,abs,sqrt,floor}=Math;
const tau=2*PI,W=88,H=54,CX=44,CY=50, N=400
const ink=['000000','090915','111122','191a30','23243e','30324d','4c4b70','77739a','aaa3ce','e7dcff','080912','0a0a16','554058','96627d','eba3ae','ffda9a','b9763c','ffc25a','ffe493','fffef5','f6b9a0','29243e','43334b','786179','171429','39314d','222036','383955','72769a','9e9fc9','bcbee8','716799','464160','141222'].map(s=>parseInt(s,16))
const clamp=x=>max(0,min(1,x)),smooth=x=>clamp(x)**2*(3-2*clamp(x)),mix=(a,b,t)=>a+(b-a)*t
function interp(knots,t){
 if(t<=knots[0][0])return knots[0].slice(1);
 let j=1;while(j<knots.length-1&&t>knots[j][0])j++;
 const a=knots[max(0,j-2)],b=knots[j-1],c=knots[j],d=knots[min(j+1,knots.length-1)],h=c[0]-b[0],s=clamp((t-b[0])/h)
 return b.slice(1).map((v,i)=>{i++;return mix(v,c[i],smooth(s))+s*(s-1)*((s-1)*(c[i]-a[i])*h/(c[0]-a[0])+s*(d[i]-v)*h/(d[0]-b[0]))})
}
function gauss(t,w=1){return Math.exp(-(t*t)/(w*w))}
let buf,clipped=0
const idx=(x,y)=>CX+round(x)+(CY-round(y))*W
function at(x,y){return buf[idx(x,y)]||0}
function dot(x,y,c){if(round(x)<-CX+1||round(x)>CX-2||round(y)>CY-1||round(y)<-2){clipped++;return}buf[idx(x,y)]=c}
function span(a,b,y,c){for(let x=round(a);x<=round(b);x++)dot(x,y,c)}
function oval(x,y,w,h,c){for(let j=Math.ceil(y-h);j<=y+h;j++){
 const r=w*sqrt(max(0,1-((j-y)/h)**2)); for(let i=Math.ceil(x-r);i<=x+r;i++)dot(i,j,c)
}}
function stroke(points,c){
 for(let j=1;j<points.length;j++){
 const p=points[j-1],q=points[j],count=Math.ceil(Math.hypot(p[0]-q[0],p[1]-q[1])*1.55)+1
 for(let i=0;i<=count;i++){const t=i/count,r=mix(p[2],q[2],t);oval(mix(p[0],q[0],t),mix(p[1],q[1],t),r,r,c)}
 }}
function bez(p,q,r,s,w,w2,c,n=50){
 for(let j=0;j<=n;j++){const u=j/n,a=1-u,m=0.5-0.5*cos(PI*u),z=mix(w,w2,m);const loc=i=>a*a*a*p[i]+3*a*a*u*q[i]+3*a*u*u*r[i]+u*u*u*s[i];oval(loc(0),loc(1),z,z,c)}
}
function finish(){
 const p=buf.slice()
 for(let k=W;k<p.length-W;k++){
   if(!p[k]){
    if(p[k+W])buf[k]=[1,10,11].includes(p[k+W])?7:(p[k+W]>=6?9:8)
    else if(p[k+1]||p[k-1])buf[k]=p[k-W]?6:7
    else if(p[k-W])buf[k]=6
   }else if(!p[k+W] && p[k]<=4 && p[k]>=2)buf[k]=p[k]+2
 }
}
function head(X,Y,yaw,tilt,ears,blink,up){
 X=round(X);Y=round(Y)
 const hs=i=>round(tilt*i*.105),put=(i,j,c)=>dot(X+i,Y+j+hs(i),c)
 const row=(a,b,j,c)=>{for(let i=a;i<=b;i++)put(i,j,c)}
 const speed=abs(yaw),sgn=yaw<0?-1:1,pad=round(3.22*yaw),rise=round(up)
 // Cheeks and crown. The iris follows the gaze ahead of the turn.
 for(let s of [-1,1]){
  let flick=s<0?ears[0]:ears[1]
  const sweep=round(flick*1.8),drop=round(abs(flick)*2)
  for(let j=0;j<11;j++){
    const z=1-j/10,dy=round(z*z*drop)
    let headShift=s===sgn?0:round(z*speed*1.85)
    let left=round(8-0.82*j+z*sweep)-headShift,right=round(8.25+.14*j+z*sweep)-headShift
    for(let i=left;i<=right;i++){
      let col=i===left?(s===-1?7:6):(i===right?(s===1?6:5):3)
      if(i>=left+2&&i<right&&j>2)col=j>6?12:13
      if(i===right-1&&j===6)col=14
      if(j===0)col=8
      put(i*s,13-j-dy,col)
    }
  }
 }
 let widths=[4,7,9,9,10,10,10,10,10,10,10,10,9,8,7,5,3]
 widths.forEach((w,k)=>{
  const j=8-k
  row(-w,w,j,j>=6?4:j>=4?3:j>=-4?2:1)
  for(let s of [-1,1]){
    if(j>=6)put(s*w,j,5)
    if(j<=4&&j>=-3)put(s*w,j,s<0?4:3)
    if(j< -3)put(s*w,j,3)
  }
 })
 row(-4,2,8,6);row(-6,-3,7,5);row(-7,-6,6,5);row(-2,2,9,6);put(-3,10,7);put(-2,9,7)
 // Keep the ears separate from the lit crown, and a few tufts at the cheek.
 for(let s of [-1,1]){
  put(s*9,5,3);put(s*9,6,4);put(s*8,6,3);put(s*8,7,12)
  put(s*10,-2,4);put(s*11,-2,5);put(s*10,-3,3);put(s*10,-4,4)
  put(s*8,-5,3);put(s*7,-5,4);put(s*9,-4,3)
  put(s*10,-1,5)
 }
 for(let s of [-1,1]){
    const near=s*yaw<0
    let ex=pad+s*5,ey=-1+rise
    if(speed>.6&&!near)ex-=s
    if(speed>.95&&near)ex+=sgn
    const eye=(i,j,c)=>dot(X+ex+i,Y+ey+j+hs(ex),c)
    if(blink>.82){
        for(let i=-2;i<=2;i++)eye(i,(abs(i)===2?0:-1),i===2||i===-2?6:8)
    }else{
       const look=speed>.62
       let shape=look?['..ddd..','.aawkk.','abwkkkb','abkkkqb','abkkkhb','.bhhhb.','..qhq..']:['..ddd..','.awwaa.','bwkkkka','bkkkkkb','bkkkqkb','.bhhhb.','..qhq..']
       if(look&&!near)shape=speed>.95?['.ddd','awwk','bwkk','bkkk','bkkq','.bhh','..q.']:['.ddd.','aawwk','abwkk','abkkk','abkkq','.bhhh','..qh.']
       if(blink>.24)shape=['.aaaa.','awkkka','bkkkqb','.hhhh.']
       const colors={a:16,b:17,w:19,h:18,k:10,q:15,d:12}
       shape.forEach((r,k)=>{for(let l=0;l<r.length;l++)if(r[l]!=='.'){
         let dx=(l-floor(shape[0].length/2))*(look?sgn:1),dy=floor(shape.length/2)-k
         if(look&&!near&&speed<.75)dx+=sgn
         eye(dx,dy,colors[r[l]])
       }})
    }
 }
 const nx=pad+round(1.85*yaw)
 put(nx,-4+rise,20);put(nx-1,-4+rise,14);put(nx,-5+rise,13)
 put(nx-1,-6+rise,5);put(nx+1,-6+rise,5)
 put(nx,-7,4);put(nx-1,-7,3)
 if(speed>.7){put(10*sgn,-3,3);put(10*sgn,-4,3);put(9*sgn,-5,4);put(10*sgn,-1,3)}
 for(let s of [-1,1]){
   let bank=round(2*speed)*(s===sgn?0:1)
   for(let j=0;j<3;j++)put(s*(10+j-bank),-3+(j>1?1:0),j===2?5:6)
   put(s*(10-bank),-5,6);put(s*(11-bank),-5,5)
 }
}

// Frames of forepaw contact, measured along the grid. Each jump has its own apex.
const beats=[
 [15,86,156,4],[27,144,156,11],[40,211,136,5],[51,267,136,5],[63,327,156,4],[74,381,156,3],[85,433,156,23],[103,518,115,5],[114,571,136,11],[128,642,116,5],[139,694,116,6],[151,754,136,14],[164,820,115,3],[174,869,115,5],[185,922,135,0]]
const walk=[
 // p, pelvis, shoulder, head, inclination, arch, tail lift
 [0,-10,15,8,12,14,21,-.75,0, 7],
 [.115,-9,16,7,10,14,19,-.58,1.1,10],
 [.23,-7,15,6,10,13,19,-.4,2.8,12],
 [.335,-6,12,5,12,12,21,.13,3.2,11],
 [.45,-7,10,6,13,13,23,.37,2.1,6],
 [.57,-9,10.5,7.5,15,15,25,.67,1,4],
 [.7,-11,13,9,15,16,24,.5,0,2],
 [.8,-12,15,10,14.5,17,23,.2,-.7,3],
 [.91,-11,16,9,13.5,15,22,-.25,-.3,4],
 [1,-10,15,8,12,14,21,-.75,0,7],
 [1.115,-9,16,7,10,14,19,-.58,1.1,10]
]
// Leading arm, wrist and tip. Time offset for the second contact in each pair.
const fore=[
 [-.09,12,9,20,6,24,4],
 [0,10,8,14,3,17,1],
 [.12,6,6,9,2,12,1],
 [.25,1,6,3,2.5,6,1],
 [.32,-1,7,1,3,4,2],
 [.44,2,8,6,6,8,4],
 [.55,5,11,11,10,12,7],
 [.64,8,12,15,12,17,9],
 [.75,13,12,20,11,23,10],
 [.83,15,11,22,10,26,8],
 [.91,12,9,20,6,24,4],
 [1,10,8,14,3,17,1],
 [1.12,6,6,9,2,12,1]
]
const hind=[
 [-.12,-12,11,-18,9,-22,7],
 [0,-8,10,-14,6,-16,4],
 [.125,-4,10,-9,6,-9,3],
 [.22,0,9,-6,6,-3,2.5],
 [.31,2,8,-4,4,0,1],
 [.43,-1,7,-7,3,-5,1],
 [.55,-7,7,-13,2,-12,1],
 [.65,-11,8,-17,4,-20,2],
 [.78,-14,11,-21,9,-26,7],
 [.88,-12,11,-18,9,-22,7],
 [1,-8,10,-14,6,-16,4],
 [1.125,-4,10,-9,6,-9,3]
]
function state(f){
 let t=(f+400)%400, ord=floor((t+15)/200),dir=ord%2?-1:1
 let q=t-ord*200, z=dir>0?q:200-q
 if(q<15||q>=185){
   let k=q-200*(q>=185)
   let l=dir>0?beats[0]:beats.at(-1)
   return {x:l[1]+dir*(4*gauss((k-15)/4)-4*gauss((k+15)/4)),y:l[2],k,dir,stop:true,f}
 }
 let i=0;while(i<beats.length-2&&z>beats[i+1][0])i++
 const a=beats[dir>0?i:i+1],b=beats[dir>0?i+1:i]
 let u=clamp((z-a[0])/(b[0]-a[0])),v=u
 let startHop=abs(a[0]-(dir>0?15:185))<.1
 let phase=startHop?.54+u*.46:u
 let x=mix(a[1],b[1],v),aerial=clamp((phase-.49)/.51),h=beats[i][3]+(startHop?5:0)
 if(i===0||i===beats.length-2){
   const start=(i===0)===(dir===1)
   if(start)x+=dir*(4-9*sin(u*PI))*(1-u)
   else x-=dir*(4-9*sin((1-u)*PI))*u
 }
 const y=mix(a[2],b[2],smooth(aerial))-4*aerial*(1-aerial)*h
 return {x,y,p:phase,dir,stop:false,f,h,dy:a[2]-b[2],first:abs(q-15)<11,last:abs(q-185)<11}
}
function anim(s){
 const {dir,f}=s
 let p=s.p||0,k=s.k||0
 const pose=interp(walk,p)
 let [hx,hy,sx,sy,gx,gy,tilt,arch,lift]=pose
 let yaw=.91,turn=1,tiltEar=[.15,.1],blink=0,gaze=0,pend=0
 let feats=[]
 for(let j=0;j<2;j++){
   let v=(p+(j===0?.137:0))%1
   let back=interp(hind,v),front=interp(fore,v)
   feats.push({back,front})
 }
 let tip=[-33+2*sin(f*.31),hy+lift+2*cos(f*.21)],bend=[-22,hy+lift-1],tailCurl=3
 if(s.stop){
   // Come to rest, glance up, follow the tip with the eyes, rock back before pushing off.
   let v=smooth((k+11)/9),ease=2*v-1
   turn=ease

   const mid=interp([
     [-15,-10,15,8,12,14,21,.72,0,7],
     [-12,-8,12,6,10,11,19,.38,2,10],
     [-9,-6,9,5,14,7,24,-.4,2,12],
     [-5,-5,8,3,16,4,26,-.42,2,13],
     [1,-5,8,3,16,4,27,.38,2,13],
     [6,-4,8,3,16,5,26,.9,2,12],
     [9,-5,8,5,13,8,23,.4,2,10],
     [12,-7,9,5,9,11,18,-.43,3,11],
     [15,-9,11,8,14,15,24,.42,1,5]],k)
   ;[hx,hy,sx,sy,gx,gy,tilt,arch,lift]=mid
   hx*=turn;sx*=turn;gx*=2*smooth((k+12)/10)-1
   yaw=2*smooth((k+13)/19)-1
   if(k>-6&&k<6)yaw*=.38
   blink=clamp(2.1-abs(k+2)*1.1)
   tiltEar=[.92*gauss((k-3.4)/1.15),.77*gauss((k+6)/1.1)]
   gaze=1.08*gauss((k-2)/5)

   let [tipx,tipy,bendx,bendy,roll]=interp([[-15,32,20,22,20,4],[-12,29,25,19,16,4],[-9,24,26,15,13,5],[-6,8,20,1,12,6],[-3,-15,14,-13,7,7],[0,-25,12,-17,5,5],[5,-28,15,-18,6,4],[10,-29,24,-18,14,4],[15,-35,28,-22,17,5]],k)
   tip=[tipx,tipy];bend=[bendx,bendy];tailCurl=roll

   for(let j=0;j<2;j++){
     let d=j?1:-1
     const g=feats[j],squash=1-smooth((k+15)/6),launch=smooth((k-9)/6)
     const fore0=interp(fore,j?0:.137),hind0=interp(hind,j?0:.137)
     let X=round(4*turn)-d*2.65, Y=1+(j===1?3*gauss((k-7)/2):0)+3*gauss((k+8+j*3)/1.9)
     let fp=[X*.86,8,X,3.7+Y*.34,X+turn,Y]
     let bp=[hx+d*3.2+turn*3.7,6,hx+d*4-2*turn,2.4,hx+d*4+turn*3.4,1]
     let first=interp(fore,.54+(j===0?.137:0)),second=interp(hind,.54+(j===0?.137:0))
     for(let n=0;n<6;n++){
       g.front[n]=mix(mix(fp[n],fore0[n]*(n%2?1:-1),squash),first[n],launch)
       g.back[n]=mix(mix(bp[n],hind0[n]*(n%2?1:-1),squash),second[n],launch)
     }
   }
   pend=sin(.43*k)*1.8
 }else{
   const liftUp=clamp((s.h-5)/18)
   tilt+=.5*sin(p*tau+.9)+.55*liftUp*sin(PI*p)
   let wind=.34+.33*sin(p*tau-1.45)+.19*cos(f*.38)
   tiltEar=[-wind,.16*wind]
   gaze=clamp(s.dy/18+.25)*sin(PI*p)-.95*clamp(-s.dy/16)*gauss((p-.87)/.17)
   yaw=.97+.075*sin(tau*p-2.9)-.54*gauss((f-69)/5.3)-.46*gauss((f-277)/7)
   pend=1.45*sin(p*tau+.23)
   const delayed=.5+.28*sin(p*tau-1.53)+.22*sin(f*.23-1.7)
   tip=[-32-3*delayed-1.5*cos(f*.33),22+6*delayed+3.3*sin(f*.24)]
   bend=[-22,hy+lift*.58+2.6*sin(f*.26)]
   tailCurl=3.8+2.2*delayed
 }
 return {hx,hy,sx,sy,gx,gy,tilt,arch,lift,yaw,turn,tiltEar,blink,gaze,pend,feats,tip,bend,tailCurl}
}

// Two inserts in the turn. Each starts and ends in the exact same seated pose.
// Coordinates are local to the paws, positive y points up.
function restPose(body, kind, frame) {
 const lick = kind === 'groom'
 const t = frame / (lick ? 57 : 45)
 const reach = (a,b,c,d)=>smooth((t-a)/(b-a))*(1-smooth((t-c)/(d-c)))
 const blend=(name,to,mixBy)=>body[name]=mix(body[name],to,mixBy)
 const pair=(name,to,mixBy)=>body[name]=body[name].map((v,i)=>mix(v,to[i],mixBy))
 function limb(j,which,points,w){
   const leg=body.feats[j][which]
   for(let i=0;i<6;i++)leg[i]=mix(leg[i],points[i],w)
 }
 if(lick){
   // Lean over the supporting paw, roll the other wrist in, then dip twice.
   const sit=reach(0,.24,.75,1), paw=reach(.04,.30,.72,.95)
   const dip=gauss(t-.37,.075)+gauss(t-.635,.081)
   const tongue=gauss(t-.386,.054)+gauss(t-.65,.055)
   const eyes=reach(.21,.33,.69,.81)
   blend('hx',-6.3,sit)
   blend('hy',7.8,sit)
   blend('sx',2.2,sit)
   blend('sy',15.3,sit)
   blend('gx',4.9+.75*dip,sit)
   blend('gy',25.2-2.3*dip,sit)
   blend('tilt',-1.3-.25*dip,sit)
   blend('yaw',.51-.18*dip,sit)
   blend('gaze',-1.1,sit)
   blend('blink',1,eyes)
   blend('pend',-.5+sin(4*PI*t),sit)
   pair('tiltEar',[.58*gauss(t-.48,.045),.51*gauss(t-.81,.039)],sit)
   pair('tip',[-28+2.8*sin(PI*2*t),11+2.8*cos(PI*3*t)],sit)
   pair('bend',[-18,4.4+1.5*sin(PI*2*t)],sit)
   blend('tailCurl',4.6+1.7*sin(PI*2*t),sit)
   limb(0,'front',[5,8,7,3,8,1],sit)
   // The elbow swings out, the forearm folds back towards the muzzle.
   const x=10.45+3.2*sin(PI*paw)-1.15*dip, y=12.1-.55*dip
   limb(1,'front',[6.7,7.8,12.2,9.2,x,y],paw)
   body.paw={x:body.feats[1].front[4],y:body.feats[1].front[5],paw,dip,tongue}
 }else{
   // The paws slide out before the chest drops. Plant the toes and send
   // the hips back, finishing with a slow curl of the tail.
   const shift=reach(.01,.31,.72,.98), paws=reach(.05,.4,.72,.978)
   const bow=reach(.12,.47,.63,.91),long=reach(.25,.55,.66,.82)
   const up=reach(.02,.39,.67,.97), close=reach(.21,.41,.66,.8)
   blend('hx',-10-2*long,up)
   blend('hy',17.5+1.5*long,up)
   blend('sx',9+1.7*long,shift)
   blend('sy',6.6,bow)
   blend('gx',15.8+1.1*long,shift)
   blend('gy',11.9-.5*long,bow)
   blend('yaw',.96,shift)
   blend('tilt',-.85+.43*long,shift)
   blend('arch',-3.5,bow)
   blend('blink',1,close)
   blend('gaze',-.4,shift)
   blend('pend',1.5*cos(PI*3*t),up)
   pair('tiltEar',[-.55,.84*gauss(t-.63,.066)],up)
   pair('tip',[-14+3.6*sin(PI*2*t),39+2*sin(PI*2*t)],up)
   pair('bend',[-22,27+2*long],up)
   body.liftTail=up
   blend('tailCurl',5+1.7*sin(PI*3*t),up)
   for(let j=0;j<2;j++){
     const a=j?1:-1
     limb(j,'back',[-10+2*a,11,-16+2*a,5,-13+2*a,1],up)
     const toe=j?26:32
     limb(j,'front',[15,5.5-2*bow,toe-6,j?2:3.1,toe,j?1:2.3],paws)
   }
 }
 return body
}

// Foreground details on the curled paw and the tip of the tongue.
function groomDetail(g,gx,gy,yaw,tilt,gaze){
 const {paw,tongue}=g
 if(paw<.24)return
 const x=round(g.x),y=round(g.y)
 if(paw>.48){
    stroke([[6,7.6,2.15],[x+1,y-2,2.2],[x,y+.75,2.1]],3)
    oval(x+.25,y+.45,2.85,2.51,3)
    oval(x,y+1.15,2.46,1.98,5)
    span(x-1,x+1,y+3,8)
    dot(x-2,y+2,7);dot(x+2,y+2,6)
    dot(x,y+2,6);dot(x+1,y+2,7)
    dot(x-2,y+1,6);dot(x-2,y,4)
 }
 if(tongue>.17){
    const nx=round(3.22*yaw)+round(1.85*yaw)
    const tx=round(gx)+nx,ty=round(gy)-6+round(gaze)+round(tilt*nx*.105)
    const h=round(tongue*3.2)
    for(let n=0;n<h;n++){
       dot(tx,ty-n,14);dot(tx+1,ty-n,13)
    }
    if(h>1)dot(tx,ty-h,20)
 }
}


function draw(frame){
 const groom=frame>=400 && frame<456, stretch=frame>=456
 let m=state(groom?202:stretch?4:frame)
 let pose=anim(m)
 if(groom || stretch) restPose(pose,groom?'groom':'stretch',frame-(groom?399:455))
 let {hx,hy,sx,sy,gx,gy,tilt,arch,lift,yaw,turn,tiltEar,blink,gaze,pend,feats,tip,bend,tailCurl}=pose
 buf=new Uint8Array(W*H)
 let sign=turn<0?-1:1
 let [tx,ty]=tip,[bx,by]=bend
 let k=tailCurl
 let tailDir=m.stop?smooth((m.k+9)/7)*2-1:1
 let end=[tx+2.8*tailDir,ty-k*1.02]
 let anchor=[hx,hy+.6]
 let wave=m.stop?1.4:2.4*sin(tau*m.p+1.4)
 bez(anchor,[hx-turn*7,hy-wave],[bx+turn*5,by-wave],bend,2.5,2.08,3,27)
 let curl=m.stop?gauss(m.k/7):0
 const high=pose.liftTail||0
 bez(bend,[bx-turn*(6-high*4),by+wave+high*10],
     [tx-8*tailDir,ty+k*(1.74+curl)-high*5],end,2.08,1.72,3,36)
 for(let y=2;y<36;y++)for(let x=-41;x<=41;x++)if(at(x,y)){
    if(!at(x,y+1))dot(x,y,6)
    else if(!at(x,y-1))dot(x,y,1)
    else if(at(x,y+1)&&at(x,y+2)&&!at(x,y-2))dot(x,y,2)
 }
 function limb(g,back,near){
    let [ax,ay,wx,wy,px,py]=g, x=back?hx:sx,y=back?hy:sy
    let color=near?2:1
    stroke([[x,y,back?4.1:3.35],[ax,ay,back?3.05:2.25],[wx,wy,1.76],[px,py+.33,1.36]],color)
    oval(px,py+.52,2.42,1.76,color)
    if(near){
      stroke([[x-1*turn,y+.47,1.4],[ax-.68*turn,ay+.75,1],[wx-.42*turn,wy+.4,.7]],3)
      oval(px+.4*turn,py+.43,1.66,1,4)
      dot(px+.62*turn,py,5)
    }else{
      dot(px+turn,py,3)
    }
 }
 limb(feats[0].back,true,false)
 limb(feats[0].front,false,false)
 let leg0=buf.slice()
 buf=new Uint8Array(W*H)
 const stand=m.stop?1-abs(turn)*.15-.85*clamp((abs(m.k)-8)/7):0
 // Back, flank, breast and ruff form one continuously flexing silhouette.
 oval(hx,hy,6.9+stand,6.3+stand,2)
 oval(sx,sy,6.5,6,2)
 bez([hx,hy],[hx*.53+sx*.47,hy+arch],[sx*.65+hx*.35,sy+arch],[sx,sy],6.4,5.8,2,35)
 stroke([[sx,sy,5.9],[gx-1*yaw,gy-3,5.65]],2)
 limb(feats[1].back,true,true)
 limb(feats[1].front,false,true)
 for(let i=0;i<buf.length;i++){
   if(buf[i]){
     let x=i%W-CX,y=CY-floor(i/W),col=buf[i]
     if(y>4){
       if(buf[i-W*3]==0&&buf[i+W]&&y>hy*.7)col=4
       if(!buf[i-W]&&y>=hy)col=5
       if(buf[i-W*2]&&!buf[i+W]&&y>4)col=1
       if(abs(x-hx)<6&&abs(y-hy)<4)col=2
       if(abs(x-hx+turn*3)<1.6&&abs(y-hy+1)<2.7)col=3
       if(x*sign>sx*sign-1&&y>6&&y<sy+3)col=3
       if(m.stop&&y>7&&y<sy&&abs(x-gx)<2.3)col=1
     }
     if(!buf[i+1]&&buf[i+W]&&buf[i-W]&&leg0[i+1])col=5
     buf[i]=col
   }else if(leg0[i]){buf[i]=leg0[i]}
 }
 const xx=round(gx-2.5*yaw),yy=round(gy-9)
 for(let i=-5;i<=5;i++){
   let y=yy+round(i*i*.07)
   if(at(xx+i,y))dot(xx+i,y,i===-4||i===1?17:16)
 }
 let zx=round(xx+pend*.7),zy=stretch?max(3,yy-2):yy-2
 dot(zx,zy+2,17);dot(zx,zy+1,15);dot(zx-1,zy,17);dot(zx,zy,19);dot(zx+1,zy,15);dot(zx,zy-1,17);dot(zx,zy-2,16)
 head(gx,gy,yaw,tilt,tiltEar,blink,gaze)
 if(pose.paw)groomDetail(pose.paw,gx,gy,yaw,tilt,gaze)
 finish()
 if(m.dir<0){
   const mirrored=buf.slice()
   for(let i=0;i<buf.length;i++){const xx=i%W;mirrored[i-xx+W-1-xx]=buf[i]}
   buf=mirrored
 }
 return buf
}
const ratio=2,sheet=new PNG({width:W*20*ratio,height:H*25*ratio}),frames=[]
function paint(can,sp,left,top,scale=1){
 for(let j=0;j<H;j++)for(let i=0;i<W;i++){
   if(!sp[j*W+i])continue;
   const col=ink[sp[j*W+i]]
   for(let dy=0;dy<scale;dy++)for(let dx=0;dx<scale;dx++){
     let index=((top+j*scale+dy)*can.width+left+i*scale+dx)*4
     can.data.writeUInt32BE(col*256+255,index)
   }
 }
}

for(let j=0;j<500;j++){
 const sp=draw(j)
 paint(sheet,sp,(j%20)*W*ratio,floor(j/20)*H*ratio,ratio)
 if(j<N){
   const s=state(j)
   frames.push([Number(s.x.toFixed(3)),Number(s.y.toFixed(3))])
 }
}
if(clipped)throw Error('Pixels outside frame: '+clipped)
const file=PNG.sync.write(sheet,{deflateLevel:9,deflateStrategy:0})
fs.writeFileSync(path.join(__dirname,'kitten.png'),file)
fs.writeFileSync(path.join(__dirname,'route.csv'),'x,y\n'+frames.map(row=>row.join(',')).join('\n')+'\n')
