import numpy as np, numba, time
@numba.njit(cache=True)
def dp(x,y,tol,keep):
    n=len(x); stack=np.empty((n,2),np.int64); sp=0
    keep[0]=True; keep[n-1]=True; stack[0,0]=0; stack[0,1]=n-1; sp=1
    while sp>0:
        sp-=1; a=stack[sp,0]; b=stack[sp,1]
        if b-a<2: continue
        dx=x[b]-x[a]; dy=y[b]-y[a]; L=dx*dx+dy*dy; best=-1.0; bi=-1
        for i in range(a+1,b):
            if L==0: d=(x[i]-x[a])**2+(y[i]-y[a])**2
            else:
                t=((x[i]-x[a])*dx+(y[i]-y[a])*dy)/L
                t=min(1.0,max(0.0,t)); px=x[a]+t*dx-x[i]; py=y[a]+t*dy-y[i]; d=px*px+py*py
            if d>best: best=d; bi=i
        if best>tol*tol:
            keep[bi]=True; stack[sp,0]=a; stack[sp,1]=bi; sp+=1; stack[sp,0]=bi; stack[sp,1]=b; sp+=1
lines=np.load('lines.npy',allow_pickle=True)
t=time.time();out=[];P=0
for c,q in lines:
    lat=q[0,1]/1e5; x=q[:,0]*np.cos(np.radians(lat)); y=q[:,1].astype(np.float64)
    k=np.zeros(len(q),np.bool_); dp(x.astype(np.float64),y,1.5,k); s=q[k]; out.append((c,s)); P+=len(s)
print('pts',P,time.time()-t)
np.save('lines_s.npy',np.array(out,dtype=object),allow_pickle=True)
