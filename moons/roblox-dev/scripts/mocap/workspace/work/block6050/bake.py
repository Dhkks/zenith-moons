import bpy,json,traceback,math,sys,contextlib,io
import numpy as np
from pathlib import Path
from mathutils import Vector
p=Path.cwd();lib=p/'out/dance-library';dual=lib/'Dual-polish';out=lib/'Block-R6-L60-A50';out.mkdir(exist_ok=True);w=p/'work/block6050';read=lambda f:json.loads(f.read_text(encoding='utf-8-sig'));sides=['Left','Right'];keys=[a+' '+b for b in ['Leg','Arm'] for a in sides];rec=read(p/'work/block-limb-test/measurement.json');Z=Vector((0,0,1));faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
def bake(d):
 id=d.name;to=out/id;to.mkdir(exist_ok=True);meta=read(d/'bake.json');name=meta['name'];src=d/(name+' - R6 and R15.blend');bpy.ops.wm.open_mainfile(filepath=str(src));s=bpy.context.scene;r=bpy.data.objects['R6'];ref=bpy.data.objects['R15'];rb=r.pose.bones;rs=ref.pose.bones;tor=rb['Torso'];fps=s.render.fps/s.render.fps_base;assert fps==60;F=list(range(s.frame_start,s.frame_end+1));n=len(F);orig=bpy.data.actions[meta['original6']];pol=r.animation_data.action;assert pol.name==meta['polished6'] and ref.animation_data.action.name==meta['polished15'];sample=read(d/'verified.json')['frames'];assert (sample-1)*3<n;dg=bpy.context.evaluated_depsgraph_get();T=[];B=[];El=[];Wr=[];G=[];K=[];A=[];Off=tor.bone.head_local-Vector((0,0,3));top={};bottom={};corn={};offset=rb['Left Leg'].bone.head_local-rs['LeftUpperLeg'].bone.head_local
 for o in list(s.objects):
  if o.type=='MESH' and o.name.startswith('R6_') and any(a in o.name for a in ['Leg','Foot','Arm','Hand']):bpy.data.objects.remove(o,do_unlink=True)
 for k in keys:
  part=rec['parts'][k];assert part['size']==dict(X=1,Y=2,Z=1);c=part['CFrame'];ct=Off+Vector((c['X'],-c['Z']-.5,c['Y']));v=[ct+Vector((x,y,z)) for x in (-.5,.5) for y in (-.5,.5) for z in (-1,1)];me=bpy.data.meshes.new('Measured '+k);me.from_pydata(v,[],faces);me.update();o=bpy.data.objects.new('R6_Block'+k.replace(' ',''),me);s.collection.objects.link(o);o.vertex_groups.new(name=k).add(list(range(8)),1.,'REPLACE');o.modifiers.new('Rigid joint','ARMATURE').object=r;inv=rb[k].bone.matrix_local.inverted();top[k]=inv@(ct+Z);bottom[k]=inv@(ct-Z);corn[k]=[inv@x for x in v];o.color=((.85,.59,.36,1) if k.endswith('Arm') else (.87,.39,.16,1)) if k.startswith('Left') else ((.46,.73,.82,1) if k.endswith('Arm') else (.20,.51,.70,1));mat=bpy.data.materials.new('Matte '+k);mat.diffuse_color=o.color;me.materials.append(mat)
 # Match the approved limb references, but evaluate through the unmodified captured torso, not a compensating body shift.
 head=[]
 for f in F:
  s.frame_set(f);B.append({k:rb[k].matrix.copy() for k in keys});head.append(rb['Head'].matrix_basis.copy());K.append([list(rs[a+'LowerLeg'].head+offset) for a in sides]);A.append([list(rs[a+'Foot'].head+offset) for a in sides]);El.append([rs[a+'LowerArm'].head+offset for a in sides]);Wr.append([rs[a+'Hand'].head+offset for a in sides]);gs=[]
  for a in sides:
   u,e,v=[rs[a+t].head for t in ('UpperArm','LowerArm','Hand')];g=max(0,min(1,(math.degrees((e-u).angle(v-e))-4)/16));gs.append(g*g*(3-2*g))
  G.append(gs)
 r.animation_data.action=orig
 for f in F:s.frame_set(f);T.append(tor.matrix.copy())
 act=orig.copy();act.name=name+' | R6 legs 60 arms 50';act.use_fake_user=True;pol.use_fake_user=True;r.animation_data.action=act;bag=act.layers[0].strips[0].channelbag(r.animation_data.action_slot);paths={rb[k].path_from_id(ch) for k in keys+['Head'] for ch in ('location','rotation_quaternion')};
 for fc in list(bag.fcurves):
  if fc.data_path in paths:bag.fcurves.remove(fc)
 cap=d/'capture.json';srccon=lib/id/'contacts.json';cr=[[],[]];cfps=30
 if cap.exists() or not srccon.exists():
  take=Path(read(cap)['blend']).stem if cap.exists() else id;npz=list((p/'work/mocap/projects'/take).rglob('corrected_initial_contacts.npz'));assert len(npz)==1
  for j,a,b in np.load(npz[0])['automatic']:
   if j<2:cr[j].append((int(a),int(b)))
 else:
  cs=read(srccon);cr=(cs.get('ranges') or cs['automatic'])[:2];cfps=cs['fps']
 K=np.array(K);A=np.array(A);wt=np.zeros((n,2));anchor=np.zeros((n,2,2));mask=np.zeros((n,2),bool);time=np.arange(n)/fps;limits=0
 for j in range(2):
  for a,b in cr[j]:mask[:,j]|=(time>=a/cfps)&(time<b/cfps)
  ed=np.diff(np.r_[0,mask[:,j],0]);
  for lo,hi in zip(np.where(ed==1)[0],np.where(ed==-1)[0]):
   tar=np.median(A[lo:hi,j,:2],axis=0)
   for i in range(max(0,lo-5),min(n,hi+5)):
    v=1-max(0,lo-i,i-hi+1)/6;v=v*v*(3-2*v)
    if v>wt[i,j]:wt[i,j]=v;anchor[i,j]=tar
 prev={};expected=[]
 def apply(b,loc,q,f):
  q.make_compatible(prev.get(b.name,q));prev[b.name]=q.copy();b.location=loc;b.rotation_quaternion=q;b.keyframe_insert(data_path='location',frame=f,group=b.name);b.keyframe_insert(data_path='rotation_quaternion',frame=f,group=b.name)
 for i,f in enumerate(F):
  s.frame_set(f);loc,rot,_=head[i].decompose();apply(rb['Head'],loc,rot,f);targets={}
  for j,a in enumerate(sides):
   for limb in ('Leg','Arm'):
    k=a+' '+limb;b=rb[k];m=B[i][k];q=m.to_quaternion();old=m@top[k];axis=(bottom[k]-top[k]).normalized()
    if limb=='Arm':
     tp=old.lerp(El[i][j],.5*G[i][j]);direction=(Wr[i][j]-tp).normalized();rot=(q@axis).rotation_difference(direction)@q
    else:
     xy=np.array(old)[:2]*.4+K[i,j,:2]*.6;u=wt[i,j];target=(1-u)*A[i,j,:2]+u*anchor[i,j];length=(bottom[k]-top[k]).length;ds=(target-xy)/length;mag=np.linalg.norm(ds)
     if mag>.997:ds*=.997/mag;xy=target-length*ds;limits+=1
     direction=Vector((*ds,-math.sqrt(max(0,1-ds@ds))));rot=(q@axis).rotation_difference(direction)@q;floor=-min((rot@(v-top[k])).z for v in corn[k]);air=A[i,j,2]-length*direction.z;tp=Vector((*xy,max(floor,(1-u)*air+u*floor)))
    mat=rot.to_matrix().to_4x4();mat.translation=tp-rot@top[k];loc,qr,_=b.bone.convert_local_to_pose(mat,b.bone.matrix_local,parent_matrix=T[i],parent_matrix_local=tor.bone.matrix_local,invert=True).decompose();apply(b,loc,qr,f);targets[k]=tp.copy()
  expected.append(targets)
 for fc in bag.fcurves:
  if fc.data_path in paths:
   for kf in fc.keyframe_points:kf.interpolation='LINEAR'
 s.frame_set(F[0]);s.display.shading.color_type='OBJECT';bpy.context.preferences.filepaths.save_version=0;dest=to/(name+' - R6 L60 A50.blend');s['R6_leg_share']=.6;s['R6_arm_share']=.5;bpy.ops.wm.save_as_mainfile(filepath=str(dest));bpy.ops.wm.open_mainfile(filepath=str(dest));s=bpy.context.scene;r=bpy.data.objects['R6'];rb=r.pose.bones;ref=bpy.data.objects['R15'];dg=bpy.context.evaluated_depsgraph_get();assert ref.animation_data.action.name==meta['polished15'];err=[0.,0.,0.,0.];matrices=[];geo={};objects=sorted([o for o in s.objects if o.type=='MESH' and o.name.startswith(('R6_','R15_')) and 'rubber' not in o.name.lower()],key=lambda x:x.name);s.frame_set(F[0]);names=[o.name for o in objects];joints=[]
 for h,o in enumerate(objects):
  rig=r if o.name.startswith('R6_') else ref;bone=rig.pose.bones[o.vertex_groups[0].name];joints.append(bone);e=o.evaluated_get(dg);m=bone.matrix.inverted()@e.matrix_world;geo['v'+str(h)]=np.array([m@v.co for v in e.data.vertices],np.float32);e.data.calc_loop_triangles();geo['i'+str(h)]=np.array([list(t.vertices) for t in e.data.loop_triangles],np.int32)
 for i,f in enumerate(F):
  s.frame_set(f);err[0]=max(err[0],float(abs(np.asarray(rb['Torso'].matrix)-np.asarray(T[i])).max()));
  for k in keys:
   m=rb[k].matrix;err[1]=max(err[1],(m@top[k]-expected[i][k]).length)
   if k.endswith('Leg'):
    j=sides.index(k.split()[0]);fl=min((m@v).z for v in corn[k]);err[3]=max(err[3],-fl)
    if mask[i,j]:err[2]=max(err[2],float(np.linalg.norm(np.asarray(m@bottom[k])[:2]-anchor[i,j])));err[3]=max(err[3],abs(fl))
  if i%3==0 and i//3<sample:matrices.append(np.asarray([np.asarray(b.matrix) for b in joints],np.float32))
 assert max(err)<.001 and len(matrices)==sample,(err,len(matrices),sample);np.savez_compressed(to/'render-data.npz',names=names,transforms=matrices,stage=np.asarray(Off),**geo);audit={};file=p/'.claude/skills/keyframe-coach/scripts/audit.py';exec(compile(file.read_bytes(),str(file),'exec'),audit)
 with (to/'coach.txt').open('w',encoding='utf8') as log,contextlib.redirect_stdout(log):audit['audit']('R6',engine='roblox',loop=False,feet=keys[:2])
 (to/'qa.json').write_text(json.dumps(dict(name=name,frames=sample,baked=n,torso_error=err[0],top_error=err[1],contact_xy_error=err[2],floor_error=err[3],contact_samples=int(mask.sum()),reach_limited=limits),indent=2));print('VERIFIED',id,err,flush=True)
args=sys.argv[sys.argv.index('--')+1:];ds=sorted(x.parent for x in dual.glob('*/bake.json'));assert len(ds)==50
for d in ds:
 if args and d.name not in args:continue
 if (out/d.name/'qa.json').exists():continue
 errors=[]
 for attempt in (1,2):
  try:bake(d);break
  except Exception:errors.append(traceback.format_exc());print(errors[-1],flush=True)
 else:(out/d.name/'bake-failure.txt').write_text('\n'.join(errors))
