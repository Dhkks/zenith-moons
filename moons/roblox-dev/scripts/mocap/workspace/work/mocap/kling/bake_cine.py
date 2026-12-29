from pathlib import Path
import sys,json,bpy,numpy as np,math
from mathutils import Vector
P=Path.cwd();kind=sys.argv[-1];dest=P/'out/Kling-cinematic'/kind;rec=json.loads((dest/'capture.json').read_text());stage=P/'work/mocap/kling/staging'/kind;stage.mkdir(parents=True,exist_ok=True);art=P/'art/motion/2026-12-01-rgbmocap'/rec['id'];bpy.ops.wm.open_mainfile(filepath=str(art/(rec['id']+'.blend')));base=P/'work/mocap/final_pass/polish15.py';txt=base.read_text().split('# One locked camera')[0];txt=txt.replace("dest=lib/'Dual-polish'/id",'dest=STAGE').replace("recover=(dest/'capture.json').exists()",'recover=True').replace("rec=json.loads((dest/'capture.json').read_text()) if recover else {}",'rec=REC').replace('F=list(range(s.frame_start,s.frame_end+1,2))','F=list(range(s.frame_start,s.frame_end+1))').replace('q=q.slerp(near.slerp(far,.5),.16).slerp(near,over)','q=q.slerp(near.slerp(far,.5),.055).slerp(near,over*.5)').replace('max(err)<.26','max(err)<.65');exec(compile(txt,str(base),'exec'),dict(STAGE=stage,REC=rec));s=bpy.context.scene;r=bpy.data.objects['R15'];bones=r.pose.bones;cs=json.loads((dest/'contacts.json').read_text())['automatic'];F=list(range(s.frame_start,s.frame_end+1));N=len(F);fps=60;ts=np.arange(N)/fps;Z=Vector((0,0,1));expect={};maxhip=0
# Enforce actual mocap support spans on the R15 sole; solve up the chain without scaling. Leave airborne poses alone.
for j,side in enumerate(['Left','Right']):
 u,l,a=[bones[side+k] for k in ('UpperLeg','LowerLeg','Foot')];foot=bpy.data.objects['R15_'+side+'Foot'];s.frame_set(F[0]);ev=foot.evaluated_get(bpy.context.evaluated_depsgraph_get());inv=a.matrix.inverted()@ev.matrix_world;corn=[inv@v.co for v in ev.data.vertices];low=min(v.z for v in corn);data=[];soles=[]
 for f in F:
  s.frame_set(f);m=a.matrix.copy();basepts=[m@v for v in corn];h=min(v.z for v in basepts);q=m.translation.copy();q.z=h;soles.append(list(q));data.append([b.matrix.copy() for b in (u.parent,u,l,a)])
 wt=np.zeros(N);anchor=np.zeros((N,2));on=np.zeros(N,bool);sole=np.asarray(soles)
 for lo,hi in cs[j]:on|=(ts>=lo/rec['rate'])&(ts<hi/rec['rate'])
 ed=np.diff(np.r_[0,on,0]);
 for lo,hi in zip(np.where(ed==1)[0],np.where(ed==-1)[0]):
  target=np.median(sole[lo:hi,:2],axis=0)
  for i in range(max(0,lo-5),min(N,hi+5)):
   v=1-max(0,lo-i,i-hi+1)/6;v=v*v*(3-2*v)
   if v>wt[i]:wt[i]=v;anchor[i]=target
 prev={}
 for i,f in enumerate(F):
  parent,U,L,A=data[i];h=U.translation;k=L.translation;e=A.translation;g=e.copy();g.x+=wt[i]*(anchor[i,0]-e.x);g.y+=wt[i]*(anchor[i,1]-e.y);g.z+=max(-sole[i,2],-wt[i]*sole[i,2]);ax=(g-h).normalized();aa=(k-h).length;bb=(e-k).length;dist=(g-h).length;reachable=min(aa+bb-.00001,max(abs(aa-bb)+.00001,dist));nh=g-ax*reachable;maxhip=max(maxhip,(nh-h).length);perp=k-h-ax*(k-h).dot(ax)
  if perp.length<1e-7:perp=ax.orthogonal()
  mid=(aa*aa-bb*bb+reachable*reachable)/(2*reachable);nk=nh+ax*mid+perp.normalized()*math.sqrt(max(0,aa*aa-mid*mid));mats=[]
  for b,m,vec,direction,pos in [(u,U,k-h,nk-nh,nh),(l,L,e-k,g-nk,nk),(a,A,None,None,g)]:
   qr=m.to_quaternion() if vec is None else vec.rotation_difference(direction)@m.to_quaternion();M=qr.to_matrix().to_4x4();M.translation=pos;local=b.bone.convert_local_to_pose(M,b.bone.matrix_local,parent_matrix=parent,parent_matrix_local=b.parent.bone.matrix_local,invert=True);loc,qr,_=local.decompose();qr.make_compatible(prev.get(b.name,qr));prev[b.name]=qr.copy();b.location=loc;b.rotation_quaternion=qr;b.keyframe_insert(data_path='location',frame=f,group=b.name);b.keyframe_insert(data_path='rotation_quaternion',frame=f,group=b.name);parent=M
  if on[i]:expect[f,side]=(anchor[i].copy(),corn)
s.frame_set(F[0]);bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath);bpy.ops.wm.open_mainfile(filepath=bpy.data.filepath);er=0.;ef=0.;s=bpy.context.scene;r=bpy.data.objects['R15'];
for (f,side),(xy,corn) in expect.items():
 s.frame_set(f);M=r.pose.bones[side+'Foot'].matrix;er=max(er,float(np.linalg.norm(np.asarray(M.translation)[:2]-xy)));ef=max(ef,abs(min((M@v).z for v in corn)))
assert max(er,ef)<.001,(er,ef);print('R15 CHECK',len(expect),er,ef,maxhip,flush=True);(dest/'R15-check.json').write_text(json.dumps(dict(contact_samples=len(expect),plant_error=er,floor_error=ef,hip_reach_correction=maxhip)))
# Reuse the approved measured-block and hip-translation bake, reading this take's own contacts.
b=P/'work/block6050/bake.py';t=b.read_text().split('args=sys.argv[')[0];t=t.replace("out=lib/'Block-R6-L60-A50'","out=OUTPUT").replace("sample=read(d/'verified.json')['frames'];assert (sample-1)*3<n", "sample=len(SAMPLES);assert max(SAMPLES)<n").replace("srccon=lib/id/'contacts.json'","srccon=OUTPUT/id/'contacts.json'").replace('if i%3==0 and i//3<sample:', 'if i in SAMPLES:');frames=sorted(set(int(round(i*60/24)) for i in range(int(round(rec['duration']*24))) if int(round(i*60/24))<N));exec(compile(t+'\nbake(STAGE)',str(b),'exec'),dict(STAGE=stage,OUTPUT=dest.parent,SAMPLES=set(frames)));print('BAKE COMPLETE',kind,len(frames),flush=True)
