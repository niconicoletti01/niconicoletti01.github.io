function robotScene(t=0){
  const faces=[], add=(pts,c)=>faces.push({pts,c});
  const plus=(a,b)=>a.map((v,i)=>v+b[i]), sub=(a,b)=>a.map((v,i)=>v-b[i]), mul=(a,s)=>a.map(v=>v*s);
  const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const unit=a=>mul(a,1/(Math.hypot(...a)||1));
  const mix=(a,b,s)=>plus(a,mul(sub(b,a),s));
  const colors={white:[190,205,216],metal:[107,131,145],dark:[27,39,48],rim:[54,70,82],cyan:[65,218,216],black:[18,28,35]};
  function tube(a,b,profile,c,n=22){
    const d=unit(sub(b,a)),u=unit(cross(d,Math.abs(d[1])>.9?[1,0,0]:[0,1,0])),v=cross(d,u);
    const rings=profile.map(([s,r])=>Array.from({length:n},(_,i)=>plus(mix(a,b,s),plus(mul(u,r*Math.cos(i*2*Math.PI/n)),mul(v,r*Math.sin(i*2*Math.PI/n))))));
    add([...rings[0]].reverse(),c);add(rings[rings.length-1],c);
    for(let k=0;k<rings.length-1;k++)for(let i=0;i<n;i++)add([rings[k][i],rings[k][(i+1)%n],rings[k+1][(i+1)%n],rings[k+1][i]],c);
  }
  function cyl(a,b,r,c,n=22){tube(a,b,[[0,r],[1,r]],c,n);}
  function link(a,b,r1,r2){tube(a,b,[[0,r1*.83],[.07,r1],[.18,r1],[.76,r2],[.93,r2],[1,r2*.82]],colors.white,24);}
  function joint(p,axis,r,w){
    const d=unit(axis),a=plus(p,mul(d,-w/2)),b=plus(p,mul(d,w/2));
    tube(a,b,[[0,r*.91],[.08,r],[.92,r],[1,r*.91]],colors.dark,26);
    for(const s of [-1,1]){
      const q=plus(p,mul(d,s*w/2)),end=plus(q,mul(d,s*.055));
      cyl(q,end,r*.89,colors.white,26);
      cyl(end,plus(end,mul(d,s*.018)),r*.67,colors.rim,26);
      cyl(plus(end,mul(d,s*.019)),plus(end,mul(d,s*.027)),r*.56,colors.cyan,26);
      cyl(plus(end,mul(d,s*.028)),plus(end,mul(d,s*.044)),r*.49,colors.metal,26);
      const u=unit(cross(d,Math.abs(d[1])>.9?[1,0,0]:[0,1,0])),v=cross(d,u);
      for(let k=0;k<6;k++){const kq=plus(plus(end,mul(d,s*.046)),plus(mul(u,r*.32*Math.cos(k*Math.PI/3)),mul(v,r*.32*Math.sin(k*Math.PI/3))));cyl(kq,plus(kq,mul(d,s*.014)),.019,colors.dark,6);}
    }
  }
  function box(center,size,c){
    const [x,y,z]=center,[a,b,d]=size.map(v=>v/2);
    const p=[[-a,-b,-d],[a,-b,-d],[a,b,-d],[-a,b,-d],[-a,-b,d],[a,-b,d],[a,b,d],[-a,b,d]].map(v=>plus(v,center));
    for(const ix of [[0,3,2,1],[4,5,6,7],[0,1,5,4],[3,7,6,2],[0,4,7,3],[1,2,6,5]])add(ix.map(i=>p[i]),c);
  }
  const a=[-.88,.53,0],b=[-.88,1.08,0],c=[-.40,2.38,.05],d=[.66+.055*Math.sin(t),2.56+.07*Math.sin(t),.13],e=[1.17+.08*Math.sin(t),1.90+.10*Math.sin(t),.27],f=[1.25+.08*Math.sin(t),1.63+.10*Math.sin(t),.29];
  tube([-.88,.03,0],[-.88,.18,0],[[0,.54],[.1,.60],[.86,.60],[1,.53]],colors.dark,36);
  cyl([-.88,.18,0],[-.88,.22,0],.49,colors.cyan,36);
  tube([-.88,.22,0],a,[[0,.45],[.08,.46],[.92,.31],[1,.30]],colors.metal,28);
  for(let k=0;k<6;k++){let q=[-.88+.47*Math.cos(k*Math.PI/3),.181,.47*Math.sin(k*Math.PI/3)];cyl(q,plus(q,[0,.035,0]),.038,colors.metal,8);}
  link(a,b,.30,.26);joint(b,[0,0,1],.32,.42);link(b,c,.245,.21);
  // A darker actuator cover and slim metallic highlight on the upper arm.
  cyl(mix(b,c,.22),mix(b,c,.74),.17,colors.white,20);
  joint(c,[0,0,1],.28,.39);link(c,d,.205,.185);joint(d,[0,0,1],.25,.36);
  link(d,e,.185,.135);joint(e,[0,0,1],.19,.25);
  cyl(e,f,.137,colors.dark,22);cyl(plus(f,[0,.02,0]),plus(f,[0,-.045,0]),.18,colors.metal,22);
  box(plus(f,[0,-.105,0]),[.29,.15,.25],colors.dark);
  for(const s of [-1,1]){
    box(plus(f,[s*.105,-.23,0]),[.065,.18,.12],colors.white);
    box(plus(f,[s*.083,-.325,0]),[.095,.055,.12],colors.rim);
  }
  cyl([f[0],f[1]-.12,f[2]],[f[0],f[1]-.39,f[2]],.036,colors.cyan,16);
  // Illustrative assembly fixture, not a reconstruction of a tested physical system.
  box([.94,.075,.22],[.79,.15,.64],colors.rim);
  const socketCenter=[1.25,.15,.29],outer=.15,inner=.069,n=24;
  for(let i=0;i<n;i++){const a=i*2*Math.PI/n,b=(i+1)*2*Math.PI/n;const p=(r,h,k)=>[socketCenter[0]+r*Math.cos(k),h,socketCenter[2]+r*Math.sin(k)];add([p(outer,.15,a),p(outer,.15,b),p(outer,.27,b),p(outer,.27,a)],colors.metal);add([p(outer,.27,a),p(outer,.27,b),p(inner,.27,b),p(inner,.27,a)],colors.white);add([p(inner,.27,a),p(inner,.27,b),p(inner,.15,b),p(inner,.15,a)],colors.dark);}
  return {faces,dot,sub,cross,unit};
}

function projectRobot(scene,yaw=.46,pitch=.21,w=680,h=570){
 const {faces,dot,sub,cross,unit}=scene, camera=[Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),Math.cos(yaw)*Math.cos(pitch)],right=[Math.cos(yaw),0,-Math.sin(yaw)],up=unit(cross(camera,right)),center=[.05,1.40,0],scale=Math.min(w/4.15,h/3.6),origin=[w*.5,h*.51];
 const proj=p=>{const q=sub(p,center);return [origin[0]+dot(q,right)*scale,origin[1]-dot(q,up)*scale,dot(q,camera)];};
 const light=unit([-.45,.85,.58]);
 const polygons=faces.map(({pts,c})=>{const ps=pts.map(proj);const normal=unit(cross(sub(pts[1],pts[0]),sub(pts[2],pts[0])));let l=.48+.49*Math.abs(dot(normal,light))+.09*Math.abs(dot(normal,camera));if(c[1]>200&&c[0]<100)l=.85+.15*Math.abs(dot(normal,light));return {p:ps,depth:ps.reduce((s,p)=>s+p[2],0)/ps.length,color:c.map(x=>Math.min(255,Math.round(x*l)))};}).sort((a,b)=>a.depth-b.depth);
 return {polygons,proj};
}

function initRobot(){
 const stage=document.querySelector('.robot-stage'),canvas=document.querySelector('#robot-canvas');if(!stage||!canvas)return;
 const ctx=canvas.getContext('2d');if(!ctx)return;
 const reduce=matchMedia('(prefers-reduced-motion: reduce)'),wire=document.querySelector('#robot-wire'),solid=document.querySelector('#robot-solid'),reset=document.querySelector('#robot-reset'),pause=document.querySelector('#robot-pause');
 let yaw=.46,pitch=.21,mode='solid',drag=null,paused=reduce.matches,visible=true,frame=0,last=0,phase=0,w=680,h=570,ratio=1;
 function paint(){const model=projectRobot(robotScene(paused?0:phase),yaw,pitch,w,h);ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);
   ctx.lineWidth=.65;ctx.strokeStyle='rgba(78,168,181,.21)';
   const line=(a,b)=>{ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();};
   for(let i=-5;i<=5;i++){line(model.proj([i*.35,0,-1.7]),model.proj([i*.35,0,1.7]));line(model.proj([-1.9,0,i*.34]),model.proj([1.9,0,i*.34]));}
   for(const f of model.polygons){ctx.beginPath();f.p.forEach((p,i)=>i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));ctx.closePath();
     if(mode==='solid'){const color=`rgb(${f.color.join(',')})`;ctx.fillStyle=color;ctx.strokeStyle=color;ctx.lineWidth=.72;ctx.fill();ctx.stroke();}
     else{ctx.fillStyle='rgba(11,28,37,.79)';ctx.fill();ctx.strokeStyle='rgba(119,222,222,.53)';ctx.lineWidth=.66;ctx.stroke();}
   }
 }
 function resize(){const r=canvas.getBoundingClientRect();w=Math.max(1,r.width);h=Math.max(1,r.height);ratio=Math.min(devicePixelRatio||1,2);canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);paint();}
 function tick(now){frame=0;if(!visible||paused||document.hidden)return;const dt=last?Math.min(now-last,80):0;last=now;if(now-(tick.drawn||0)>=32){if(!drag){phase+=dt*.0014;yaw+=dt*.000055;}paint();tick.drawn=now;}frame=requestAnimationFrame(tick);}
 function run(){if(!frame&&visible&&!paused&&!document.hidden){last=0;frame=requestAnimationFrame(tick);}}
 function setMode(m){mode=m;solid.setAttribute('aria-pressed',String(m==='solid'));wire.setAttribute('aria-pressed',String(m==='wire'));paint();}
 function setPause(value){paused=value;pause.setAttribute('aria-pressed',String(paused));pause.textContent=paused?'Play motion':'Pause motion';if(paused&&frame){cancelAnimationFrame(frame);frame=0;}paint();run();}
 solid.addEventListener('click',()=>setMode('solid'));wire.addEventListener('click',()=>setMode('wire'));reset.addEventListener('click',()=>{yaw=.46;pitch=.21;phase=0;paint();});pause.addEventListener('click',()=>setPause(!paused));
 canvas.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY,yaw,pitch};canvas.setPointerCapture(e.pointerId);});
 canvas.addEventListener('pointermove',e=>{if(!drag)return;yaw=drag.yaw+(e.clientX-drag.x)*.009;pitch=Math.max(-.08,Math.min(.62,drag.pitch+(e.clientY-drag.y)*.005));paint();});
 const end=()=>{drag=null;};canvas.addEventListener('pointerup',end);canvas.addEventListener('pointercancel',end);canvas.addEventListener('lostpointercapture',end);
 canvas.addEventListener('keydown',e=>{if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();if(e.key==='ArrowLeft')yaw-=.12;if(e.key==='ArrowRight')yaw+=.12;if(e.key==='ArrowUp')pitch=Math.min(.62,pitch+.08);if(e.key==='ArrowDown')pitch=Math.max(-.08,pitch-.08);paint();});
 if('ResizeObserver'in window)new ResizeObserver(resize).observe(canvas);else window.addEventListener('resize',resize,{passive:true});
 if('IntersectionObserver'in window)new IntersectionObserver(es=>{visible=es[0].isIntersecting;if(!visible&&frame){cancelAnimationFrame(frame);frame=0;}run();}).observe(stage);
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&frame){cancelAnimationFrame(frame);frame=0;}run();});
 if(reduce.addEventListener)reduce.addEventListener('change',e=>setPause(e.matches));
 resize();stage.classList.add('robot-ready');setPause(paused);
}
initRobot();
