"""船首の飛沫。船に対する相対速度で散った水滴が風下へ飛ぶ。"""
import numpy as np
import tide


class Drops:
    def __init__(self,count):
        rng=np.random.default_rng(77281)
        where=rng.random(count)
        bow=where<.481
        wake=where>.782
        self.x=np.where(bow,rng.uniform(7.47,11.91,count),
                        np.where(wake,rng.uniform(-14.83,-11.64,count),rng.uniform(-11.74,7.51,count)))
        # 舷側と同じ速度で水を連れ回さない。舳先で船幅が広がる場所は外へ逃がす。
        x=self.x
        self.jet=np.exp(-np.square((x-9.68)/3.073))
        hand=np.where(rng.random(count)<.748,1.,-1.)
        spread=np.clip(.493+rng.normal(0.,.244,count),.214,.907)
        y=np.maximum(tide.half_beam(x)+spread,np.where(wake,1.37+.54*spread,0.))
        self.y=hand*y
        self.crest=tide.track(x,y)[0]-.12
        self.phase=rng.random(count)
        self.radius=.0029+.0184*rng.random(count)**2.32
        # 速度で滞空時間を決める。飛行中に変化する波の高さや風圧で加速させない。
        vz=(.349+3.92*rng.random(count)**1.21)*(.414+.586*self.jet+.113*wake)
        vz=np.maximum(.71,vz)
        self.period=2.*vz/9.81
        vx=tide.SPEED*(.43+.391*self.jet+.312*wake)+rng.uniform(.0,1.89,count)
        path=self.period*vx
        vy=(.292+.891*self.jet)+rng.random(count)*1.54
        # 舳先の傾斜が途中で変わるため、着水点だけでなく全行程の船幅を参照。
        for u in np.linspace(.025,1.,40):
            wide=tide.half_beam(x-u*path)
            vy=np.maximum(vy,(wide-y+.182)/(u*self.period))
        scale=np.minimum(1.,5.31/np.hypot(vx,vy))
        vx*=scale
        vy*=scale
        self.velocity=np.stack((-vx,hand*vy,vz),-1)

    def at(self,level,t):
        age=(self.phase+t/self.period)%1.
        dt=age*self.period
        launch=t-dt
        drift=self.velocity*dt[:,None]
        drift[:,2]-=4.905*dt*dt
        water=level(self.x,self.y,launch)+self.crest
        site=np.stack((self.x,self.y,water),-1)
        position=site+drift
        velocity=self.velocity.copy()
        velocity[:,2]-=9.81*dt
        # 撮影中ずっと輝く柱を作らないよう、波のひと打ちごとの水量と泡の筋に分ける。
        pressure=.815+.32*np.sin(3.27*launch+.48)+.181*np.sin(6.41*launch+.83*self.x)
        streak=.915+.279*np.sin(7.71*self.x+5.13*launch)+.157*np.sin(13.13*self.x+1.94*launch)
        fade=np.minimum(1.,np.sin(np.pi*age)*3.78)
        radius=self.radius*streak*fade*(.739+(pressure-.381)*self.jet)
        return position,velocity,radius,fade

    def vertices(self,level,t):
        xyz,velocity,radius,fade=self.at(level,t)
        unit=np.array([[1.,0,0],[-.5,.87,0],[-.5,-.87,0],[0,0,1.37],[0,0,-1.37]],'f')
        out=xyz[:,None,:]+radius[:,None,None]*unit[None,:,:]
        # ストリークの両端は露光時間の半分ずつ。天頂を越えても面の表裏を保つ。
        delta=velocity*(fade*np.copysign(.5/60.,velocity[:,2]))[:,None]
        out[:,3,:]+=delta
        out[:,4,:]-=delta
        return out
