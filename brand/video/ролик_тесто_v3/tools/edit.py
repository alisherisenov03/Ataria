import subprocess, sys
V='/tmp/claude-0/-home-user-Ataria/751230b7-2519-5b6e-b33c-7e8867f4a2d3/scratchpad/v/'
MUS='/home/user/Ataria/brand/video/ролик_6в1/звук/музыка_пиано.mp3'
OUT=sys.argv[1]
# (clip, in, out, speed)  speed>1 = faster
EDL=[('v01',0.6,2.0,1.0),('v02',1.5,2.7,1.0),('v03',1.6,2.6,1.0),('v04',0.1,1.0,1.0),
     ('v05',0.6,3.8,2.0),('v07t',1.3,3.0,1.0),('v08t',1.0,3.35,1.3),
     ('v09',0.7,2.1,1.0),('v10',0.7,2.5,1.6),('v11',0.4,2.1,1.3),('v12',0.6,2.15,1.2),
     ('v13',0.6,2.85,1.5),('v14',0.9,2.0,1.0),('v15',0.6,2.7,1.3),('v16',0.7,1.9,1.0),
     ('v17',0.4,1.7,1.3),('v17',2.3,3.7,1.4),('v18',0.7,1.8,1.0),('v19',1.0,4.0,1.0)]
GRADE="eq=contrast=1.06:saturation=1.05:gamma=0.98,colorbalance=rs=.02:gs=-.01:bs=-.02:rh=.01,unsharp=5:5:0.4,vignette=PI/6"
ins=[];f=[];tot=0
for i,(c,a,b,s) in enumerate(EDL):
    ins+=['-i',V+c+'.mp4']; d=(b-a)/s; tot+=d
    f.append(f"[{i}:v]trim={a}:{b},setpts=(PTS-STARTPTS)/{s},fps=30,scale=720:1280:flags=lanczos,setsar=1,{GRADE},format=yuv420p[v{i}]")
n=len(EDL)
f.append(''.join(f'[v{i}]' for i in range(n))+f'concat=n={n}:v=1:a=0,fade=t=in:st=0:d=0.4,fade=t=out:st={tot-0.6:.2f}:d=0.6[v]')
ins+=['-i',MUS]
f.append(f"[{n}:a]atrim=0:{tot:.2f},afade=t=in:d=0.3,afade=t=out:st={tot-1.5:.2f}:d=1.5,loudnorm=I=-14:TP=-1.5[a]")
cmd=['ffmpeg','-v','error','-y',*ins,'-filter_complex',';'.join(f),'-map','[v]','-map','[a]','-c:v','libx264','-crf','17','-preset','slow','-c:a','aac','-b:a','192k','-movflags','+faststart',OUT]
subprocess.run(cmd,check=True); print('total',round(tot,2))
