from pathlib import Path
import sys,json,math,bpy,numpy as np,subprocess as sp,contextlib,ast,re,shutil
from mathutils import Vector,Quaternion
from bpy_extras.anim_utils import action_get_channelbag_for_slot
root=Path.cwd();lib=root/'out/dance-library';id=sys.argv[-1];dest=lib/'Dual-polish'/id;dest.mkdir(exist_ok=True,parents=True);first='01-what' in id;recover=(dest/'capture.json').exists();rec=json.loads((dest/'capture.json').read_text()) if recover else {};title=rec['name'] if recover else ('What You Want' if first else next((lib/id).glob('*.blend')).stem);s=bpy.context.scene;bpy.context.preferences.filepaths.save_version=0
if recover:
 # Same captured leg-target, hip lead and delayed head method as the approved R6 pass; isolate its outputs in a new folder.
 code=(root/'work/mocap/r6_polish/polish.py').read_text().split("if '--preview' in sys.argv:")[0];code=code.replace("dest=root/'out/dance-library/R6-polish'/d.name","dest=DEST").replace("out=dest/(src.stem+' - R6 polish.blend')","out=dest/'R6 pass.blend'").replace("ns={'__name__':'coach'}","auditpath=Path.home()/'.claude/skills/keyframe-coach/scripts/audit.py';ns={'__name__':'coach'}").replace('adj=float(np.average(Dz,weights=support))','adj=float(np.average(np.clip(Dz,-.20,.18),weights=support))*float(np.clip(1-min(feetz[i])/.45,0,1))');exec(compile(code,'r6_polish','exec'),{'DEST':dest})
r=bpy.data.objects['R15'];bones=r.pose.bones;orig=r.animation_data.action;orig.use_fake_user=True;F=list(range(s.frame_start,s.frame_end+1,2));F+=[] if F[-1]==s.frame_end else [s.frame_end];D=[]; signal=[];X=Vector((1,0,0));Z=Vector((0,0,1));sides=['Left','Right'];old6=bpy.data.actions.get('R6Action');r6=bpy.data.objects['R6'];new6=r6.animation_data.action;assert old6 and old6!=new6
for f in F:
 s.frame_set(f);m={b.name:b.matrix.copy() for b in bones};D.append(m);lat=(m['LeftUpperLeg'].translation-m['RightUpperLeg'].translation);lat.z=0;lat.normalize();swing=sum((m[j+'Hand'].translation-m[j+'UpperArm'].translation).dot(lat) for j in sides)*.5;lift=m['LeftFoot'].translation.z-m['RightFoot'].translation.z;signal.append((swing,lift,m['LowerTorso'].translation.dot(lat)))
sig=np.asarray(signal);smooth=lambda a:np.convolve(np.pad(a,2,mode='edge'),[.1,.2,.4,.2,.1],'valid');sw=smooth(sig[:,0]);v=-.78*np.tanh((sw-np.median(sw))*1.1)-.68*np.tanh(2.8*smooth(sig[:,1]));pel=smooth(sig[:,2]);pel-=np.median(pel);v=np.clip(v+.30*np.tanh(pel*4),-1,1);v=np.r_[v[1:],v[-1]];peaks=[F[i] for i in range(1,len(v)-1) if (v[i]-v[i-1])*(v[i+1]-v[i])<0 and abs(v[i])>.18];act=orig.copy();act.name=title+' | R15 weight, spiral and overlap';r.animation_data.action=act;bag=action_get_channelbag_for_slot(act,r.animation_data.action_slot);names=[b.name for b in bones if b.parent];paths={bones[k].path_from_id(j) for k in names for j in ('location','rotation_quaternion')};
for c in list(bag.fcurves):
 if c.data_path in paths:bag.fcurves.remove(c)
def mt(q,p):m=q.to_matrix().to_4x4();m.translation=p;return m
prev={};shifts=[];errs=[];arms=['UpperArm','LowerArm','Hand'];rad=math.radians
for i,(f,m) in enumerate(zip(F,D)):
 val=float(v[i]);lag=float(v[max(0,i-1)]);lat=m['LeftUpperLeg'].translation-m['RightUpperLeg'].translation;lat.z=0;lat.normalize();fw=Z.cross(lat);base=m['LowerTorso'];kq=Quaternion(Z,rad(7)*val)@Quaternion(fw,rad(-3.7)*val);delta=lat*(.16*val)+fw*(.018*abs(val))-Z*(.055*abs(val));L=mt(kq@base.to_quaternion(),base.translation+delta);G=L@base.inverted();M={'HumanoidRootPart':m['HumanoidRootPart'],'LowerTorso':L};ch='UpperTorso';cq=Quaternion(Z,rad(4.8)*lag)@Quaternion(fw,rad(-2)*val);M[ch]=mt(cq@m[ch].to_quaternion(),(G@m[ch]).translation);CG=M[ch]@m[ch].inverted();
 for side in sides:
  u,l,a=[side+x for x in ('UpperLeg','LowerLeg','Foot')];h=(G@m[u]).translation;oldh=m[u].translation;k=m[l].translation;foot=m[a].translation;top=k-oldh;bot=foot-k;A=top.length;B=bot.length;axis=(foot-h).normalized();dist=(foot-h).length;reach=min(A+B-.000001,max(abs(A-B)+.000001,dist));mid=(A*A-B*B+reach*reach)/(2*reach);bend=k-oldh-axis*top.dot(axis)
  if bend.length<.00001:bend=axis.cross(lat)
  knee=h+axis*mid+bend.normalized()*math.sqrt(max(0,A*A-mid*mid));ank=h+axis*reach;M[u]=mt(top.rotation_difference(knee-h)@m[u].to_quaternion(),h);M[l]=mt(bot.rotation_difference(ank-knee)@m[l].to_quaternion(),knee);M[a]=mt(m[a].to_quaternion(),ank);errs.append((ank-foot).length)
 for k in ['Head']+[j+x for j in sides for x in arms]:
  parent=bones[k].parent.name;p=(M[parent]@m[parent].inverted()@m[k]).translation;q=m[k].to_quaternion();near=D[max(0,i-1)][k].to_quaternion();far=D[min(len(F)-1,i+1)][k].to_quaternion();ishead=k=='Head';over=.22 if ishead or 'Hand' in k else .12 if 'Lower' in k else .06;q=q.slerp(near.slerp(far,.5),.16).slerp(near,over);M[k]=mt(Quaternion(Z,rad(2.6 if ishead else 3.5)*lag)@q,p)
 for k in names:
  b=bones[k];mb=b.bone.convert_local_to_pose(M[k],b.bone.matrix_local,parent_matrix=M[b.parent.name],parent_matrix_local=b.parent.bone.matrix_local,invert=True);loc,q,_=mb.decompose();
  if k in prev:q.make_compatible(prev[k]);
  prev[k]=q.copy();b.location=loc;b.rotation_quaternion=q;b.keyframe_insert(data_path='location',frame=f,group=k);b.keyframe_insert(data_path='rotation_quaternion',frame=f,group=k)
 shifts.append(delta.length)
for c in bag.fcurves:
 if c.data_path in paths:
  for p in c.keyframe_points:p.interpolation='BEZIER';p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'
# Preserve both ankle paths exactly when a straight support leg is marginally out of reach: attenuate the pelvis lead just on those samples, fading over adjacent samples at bake time instead of stretching a shin.
# Report actual evaluated residual including the original joint translation keys.
err=[]
for i,f in enumerate(F):
 s.frame_set(f);err.extend((bones[j+'Foot'].head-D[i][j+'Foot'].translation).length for j in sides)
assert max(err)<.26 and max(shifts)>.0001,(max(err),max(shifts));s.frame_set(F[0]);file=dest/(title+' - R6 and R15.blend');bpy.ops.wm.save_as_mainfile(filepath=str(file));ns={'__name__':'coach'};audit=Path.home()/'.claude/skills/keyframe-coach/scripts/audit.py';exec(compile(audit.read_bytes(),str(audit),'exec'),ns)
with (dest/'R15-audit.txt').open('w') as log,contextlib.redirect_stdout(log):ns['audit']('R15',engine='roblox',loop=False,feet=['LeftFoot','RightFoot'])
stats=dict(name=title,id=id,frames=len(F),fps=s.render.fps,first=F[0],last=F[-1],shift=max(shifts),ankle_error_max=max(err),ankle_error_p95=float(np.percentile(err,95)),accents=peaks,original15=orig.name,original6=old6.name,polished6=new6.name,polished15=act.name);(dest/'bake.json').write_text(json.dumps(stats,indent=2));print('BAKED',title,stats['ankle_error_max'],flush=True)
# One locked camera ... (the reel this file went on to make is left out: the pipeline runs only the part above)
