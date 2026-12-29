from pathlib import Path
import bpy, sys,json,math, ast, re, contextlib, numpy as np
from mathutils import Vector,Quaternion,Matrix
from bpy_extras.anim_utils import action_get_channelbag_for_slot
root=Path.cwd(); s=bpy.context.scene; src=Path(bpy.data.filepath); d=src.parent; dest=root/'out/dance-library/R6-polish'/d.name;dest.mkdir(parents=True,exist_ok=True); out=dest/(src.stem+' - R6 polish.blend');bpy.context.preferences.filepaths.save_version=0
r=bpy.data.objects['R6']; bones=r.pose.bones; S=['Left','Right']; legs=[i+' Leg' for i in S]; arms=[i+' Arm' for i in S]; names=['Torso','Head']+arms+legs; F=list(range(s.frame_start,s.frame_end+1,2)); F+=[] if F[-1]==s.frame_end else [s.frame_end]; N=len(F); X=Vector((1,0,0));Y=Vector((0,1,0));Z=Vector((0,0,1)); orig=r.animation_data.action;orig.use_fake_user=True; D=[]; signal=[];feet=[]; feetz=[]
for f in F:
 s.frame_set(f);D.append({n:bones[n].matrix.copy() for n in names+[bones['Torso'].parent.name]}); t=bones['Torso']; center=t.head.copy(); right=t.matrix.to_quaternion()@X;signal.append([sum((bones[a].tail-bones[a].head).dot(right) for a in arms)*.5, (bones[legs[0]].tail.z-bones[legs[1]].tail.z),right.x,right.y]);feet.append([list(bones[a].tail) for a in legs]); feetz.append([min((bpy.data.objects['R6_'+i+'Foot'].matrix_world@Vector(v)).z for v in bpy.data.objects['R6_'+i+'Foot'].bound_box) for i in S])
feet=np.array(feet);feetz=np.array(feetz);sig=np.array(signal);smooth=lambda v:np.convolve(np.pad(v,2,mode='edge'),[.1,.2,.4,.2,.1],'valid');swing=smooth(sig[:,0]);swing=np.tanh((swing-np.median(swing))*1.1);lift=np.tanh(smooth(sig[:,1])*2.8);flow=np.clip(-.78*swing-.70*lift,-1,1);flow=np.r_[flow[1:],flow[-1]];prev=np.r_[flow[0],flow[:-1]];isfloss='floss' in d.name;gain=.32 if isfloss else .24; plan=[i for i in range(1,N-1) if (flow[i]-flow[i-1])*(flow[i+1]-flow[i])<0 and abs(flow[i])>.3];(dest/'pose-plan.txt').write_text('Source accent frames (signed hip lead, before polish)\n'+'\n'.join(f'{F[i]}: {flow[i]:+.2f}' for i in plan));
# Anchor Floss at its original median base; for other dances inherit the captured foot path rather than pinning lifted feet.
targets=feet.copy();
if isfloss:
 for j in range(2):targets[:,j,:2]=np.median(feet[:,j,:2],axis=0)
qprev={}; newact=orig.copy();newact.name=src.stem+' | R6 weight and overlap';r.animation_data.action=newact;bag=action_get_channelbag_for_slot(newact,r.animation_data.action_slot); curves=list(bag.fcurves);paths={bones[n].path_from_id(k) for n in names for k in ('location','rotation_quaternion')};
for c in curves:
 if c.data_path in paths:bag.fcurves.remove(c)
M4=lambda q:q.to_matrix().to_4x4()
def rot(m,q):v=m.translation.copy();m=M4(q)@m;m.translation=v;return m
peaks=[]; errs=[]
for i,f in enumerate(F):
 base=D[i]; T=base['Torso']; lat=Vector((sig[i,2],sig[i,3],0));lat.normalize(); front=Z.cross(lat);v=flow[i]; yaw=math.radians(14 if isfloss else 11)*v; roll=math.radians(6)*v;Q=Quaternion(Z,yaw)@Quaternion(front,-roll);nT=rot(T,Q);nT.translation+=lat*(gain*v)+front*(.045*abs(v));G=nT@T.inverted();Dz=[]
 for j,k in enumerate(legs):
  h=(G@base[k]).translation; p=Vector(targets[i,j]); L=(Vector(feet[i,j])-base[k].translation).length; hxy=(h-p).to_2d().length;Dz.append(p.z+math.sqrt(max(.01,L*L-hxy*hxy))-h.z)
 support=np.exp(-np.clip(feetz[i]-min(feetz[i]),0,3)*12);adj=float(np.average(Dz,weights=support));nT.translation+=Z*max(-.35,min(.18,adj)); G=nT@T.inverted();poses={'Torso':nT};
 for j,k in enumerate(legs):
  m=G@base[k];h=m.translation.copy();cur=Q@(Vector(feet[i,j])-base[k].translation);goal=Vector(targets[i,j])-h;rotq=cur.rotation_difference(goal);m=rot(m,rotq);poses[k]=m; errs.append((h+(rotq@cur)-Vector(targets[i,j])).length)
 for k in arms+['Head']:
  b=base[k]; q=b.to_quaternion();prevq=D[max(i-1,0)][k].to_quaternion();nextq=D[min(i+1,N-1)][k].to_quaternion();q=q.slerp(prevq.slerp(nextq,.5),.24);q=q.slerp(prevq,.20 if k in arms else .30);fac=.30 if k=='Head' else .65;lag=Quaternion(Z,math.radians(12)*prev[i]*fac)@Quaternion(front,-roll*fac);m=M4(lag@q);m.translation=(G@b).translation;poses[k]=m
 for k in names:
  b=bones[k]; par=b.parent;pm=poses.get(par.name,base.get(par.name));mb=b.bone.convert_local_to_pose(poses[k],b.bone.matrix_local,parent_matrix=pm,parent_matrix_local=par.bone.matrix_local,invert=True); loc,q,_=mb.decompose();
  if k in qprev:q.make_compatible(qprev[k]);
  qprev[k]=q.copy();b.location=loc;b.rotation_quaternion=q;b.keyframe_insert(data_path='location',frame=f,group=k);b.keyframe_insert(data_path='rotation_quaternion',frame=f,group=k)
for c in bag.fcurves:
 if c.data_path in paths:
  for p in c.keyframe_points:p.interpolation='BEZIER';p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'
s.frame_set(F[0]);bpy.ops.wm.save_as_mainfile(filepath=str(out));auditpath=Path.home()/'.claude/skills/keyframe-coach/scripts/audit.py';ns={'__name__':'coach'};exec(compile(auditpath.read_bytes(),str(auditpath),'exec'),ns); 
with (dest/'audit.txt').open('w') as log,contextlib.redirect_stdout(log):ns['audit']('R6',engine='roblox',loop=False,feet=legs)
print('AUDIT',(dest/'audit.txt').read_text()[:1900]);print('SAVED',out,'target residual',np.percentile(errs,[50,95,100]));(dest/'NOTES.md').write_text(f'# {src.stem} | Blender R6 pass\n\nSource: {src.name}. R15 unchanged. Original R6 action retained: {orig.name}.\n\nFrame range {F[0]}–{F[-1]} at {s.render.fps} fps. Added lateral hip travel up to {gain*max(abs(flow)):.2f} studs and torso turn up to {max(abs(flow))*(14 if isfloss else 11):.1f} degrees. Head follows later than chest; arm sweep timings inherited from capture. Rigid limbs, no scale keys. '+('Median planted foot targets.' if isfloss else 'Preserved captured leg endpoints, including lifts.')+f' Leg-end error vs targets: median {np.median(errs):.3f}, max {max(errs):.3f} studs. See audit.txt for floor checks.\n',encoding='utf8')
if '--preview' in sys.argv:
 import subprocess as sp
 old=d/'comparison.mp4'; log=(d/'render.log').read_text(errors='replace');bounds=[ast.literal_eval(a) for a in re.findall(r'BOUNDS R(?:15|6) (\[.*?\]) 15',log)];b=bounds[-1];height=max(max(bb[2][1]-bb[2][0],(bb[0][1]-bb[0][0])*1.5) for bb in bounds)*1.10;s.render.engine='BLENDER_WORKBENCH';s.display.render_aa='FXAA';sh=s.display.shading;sh.light='STUDIO';sh.color_type='OBJECT';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='WORLD';sh.background_type='WORLD';s.world.color=(.024,.034,.055);s.view_settings.view_transform='Standard';s.render.resolution_x,s.render.resolution_y=320,480;s.render.resolution_percentage=100;s.render.film_transparent=False;s.render.image_settings.file_format='PNG';cam=bpy.data.cameras.new('AB camera');o=bpy.data.objects.new('AB camera',cam);s.collection.objects.link(o);s.camera=o;cam.type='ORTHO';cam.ortho_scale=height;aim=Vector([(a+b)/2 for a,b in b]);direction=Vector((0,-1,.045)).normalized();o.location=aim+direction*3*height;o.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();
 for ob in s.objects:
  if ob.type=='MESH':ob.hide_render=not ob.name.startswith('R6_');ob.color=(*((.76,.78,.79) if 'Head' in ob.name else (.90,.43,.15)),1)
 frames=dest/'preview';frames.mkdir(exist_ok=True)
 for idx,f in enumerate(range(F[0],F[-1]+1,3)):
  s.frame_set(f);s.render.filepath=str(frames/f'{idx:04}.png');bpy.ops.render.render(write_still=True)
 def ff(*a):sp.run(['ffmpeg','-y','-loglevel','error',*map(str,a)],check=True)
 font="fontfile='C\\:/Windows/Fonts/arialbd.ttf'";graph="[0:v]split[a][b];[a]crop=320:480:0:70[src];[b]crop=320:480:640:70[old];[src][old][1:v]hstack=3,pad=960:550:0:70:color=0x121b29,"+','.join(f"drawtext={font}:text='{txt}':x={x}:y={y}:fontsize={sz}:fontcolor=white" for txt,x,y,sz in [(src.stem.upper(),16,6,24),('SOURCE',16,44,16),('ORIGINAL R6',336,44,16),('POLISHED R6',656,44,16)])+'[v]';mov=dest/'comparison.mp4';ff('-i',old,'-framerate','20','-i',frames/'%04d.png','-filter_complex',graph,'-map','[v]','-map','0:a?','-shortest','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-c:a','copy',mov);ff('-i',mov,'-vf','fps=12,scale=600:-2,split[a][b];[a]palettegen[p];[b][p]paletteuse','-loop','0',dest/'comparison.gif');ff('-i',mov,'-vf',f'fps={4/((F[-1]+2)/60)},scale=512:-2,tile=2x2','-frames:v','1',dest/'poses.jpg');side=Vector((1,-.12,.06)).normalized();o.location=aim+side*3*height;o.rotation_euler=(-side).to_track_quat('-Z','Y').to_euler();
 for j,f in enumerate(np.linspace(F[0],F[-1],4,dtype=int)):
  s.frame_set(int(f));s.render.filepath=str(frames/f'side{j}.png');bpy.ops.render.render(write_still=True)
 ff('-i',frames/'side%d.png','-vf','scale=200:300,tile=4x1','-frames:v','1',dest/'side.jpg');import shutil;shutil.rmtree(frames);print('PREVIEW READY',mov)
