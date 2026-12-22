import sys; sys.path.insert(0,'blender/common')
import numpy as np, img
def tile(n,seed,beta,lo=2):
    r=np.random.default_rng(seed); f=np.fft.fftfreq(n)*n; k=np.hypot(*np.meshgrid(f,f)); k[0,0]=1; a=np.fft.ifft2(np.exp(2j*np.pi*r.random((n,n)))*k**-beta*(k>=lo)).real; a-=a.min(); return a/a.max()
c=tile(1024,3,1.55,2); c=(np.argsort(np.argsort(c.ravel()))/c.size).reshape(c.shape)*.65+c*.35
img.save_png('assets/textures/clouds.png',c)
h=tile(512,5,1.5,5); gx=(np.roll(h,-1,1)-np.roll(h,1,1))*9; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*9; n=np.stack([-gx,gy,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); img.save_png('assets/textures/water_normal.png',n*.5+.5); print('ok',np.abs(n[...,:2]).mean())
