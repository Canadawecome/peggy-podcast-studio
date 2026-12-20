"""Verify 4K profile selection and bitstream passthrough offline with FFmpeg."""
import sys,subprocess as sp,json, tempfile
from pathlib import Path as P
from unittest.mock import patch
sys.path.insert(0,str(P(__file__).resolve().parents[1]))
import download as dl
def process(*args):
 return sp.check_output([str(s) for s in args])
def make(p,v):
 spec=['-f','lavfi','-i','testsrc2=s='+v+':r=4:d=1','-pix_fmt','yuv420p','-c:v','libx264','-preset','ultrafast','-threads','2','-g','8'] if v else ['-f','lavfi','-i','sine=frequency=330:sample_rate=48000:duration=1','-c:a','aac']
 process('ffmpeg','-nostdin','-v','error',*spec,'-movflags','+frag_keyframe+empty_moov+default_base_moof',p)
 src=p.read_bytes()
 i=src.index(b'moof')-4
 return src[:i],src[i:]
def elementary(p):
 return process('ffmpeg','-nostdin','-v','error','-i',p,'-map','0:v:0','-c:v','copy','-bsf:v','h264_mp4toannexb','-f','h264','-')
with tempfile.TemporaryDirectory(prefix='demo4k_') as td:
 root=P(td); dst=root/'out.mp4'; blobs={}
 for x,v in [('hd','1920x1080'),('uhd','3840x2160'),('aac',None)]:
  a,b=make(root/(x+'.mp4'),v)
  blobs['offline/'+x+'/init.mp4']=a;blobs['offline/'+x+'/0.mp4']=b
 m=dict(initialization_template='{{profile_id}}/init.{{file_type}}',segment_template='{{profile_id}}/{{segment_timestamp}}.{{file_type}}',base_urls=['offline/'])
 c=dict(profiles=[dict(id='hd',video_codec='avc1',video_height=1080,video_width=1920,video_bitrate=6000000,file_type='mp4'),dict(id='uhd',video_codec='avc1',video_height=2160,video_width=3840,video_bitrate=4500000,file_type='mp4'),dict(id='aac',audio_codec='mp4a',audio_bitrate=192000,file_type='mp4')],end_time_millis=1000,segment_length=1)
 with patch.object(dl,'episode_info',return_value=('offline','Quality check',m,c)),patch.object(dl,'fetch',side_effect=blobs.__getitem__) as f,patch.object(sys,'argv',['download.py','offline','-o',str(dst),'--no-subs','-j','1']):
  dl.main()
  print('Selection', [call.args[0] for call in f.call_args_list])
 s=json.loads(process('ffprobe','-v','error','-show_entries','stream=codec_name,width,height,nb_frames','-of','json',dst))['streams']
 print('Synthetic input only, output:',s)
 assert s[0]['width']==3840 and s[0]['height']==2160
 assert elementary(dst)==elementary(root/'uhd.mp4')
 print('H.264 stream identical to original 4K input, no upscaling or reencoding')
