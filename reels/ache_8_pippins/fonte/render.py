import subprocess
from compose import frame
DUR, FPS = 7, 30
O = '/mnt/user-data/outputs/Reel_Ache_8_Pippins_Praia.mp4'
p = subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-',
    '-f','lavfi','-i','anullsrc=r=44100:cl=stereo','-shortest',
    '-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',O], stdin=subprocess.PIPE)
for i in range(DUR*FPS):
    p.stdin.write(frame(i/FPS).tobytes())
p.stdin.close(); p.wait(); print('ok', p.returncode)
