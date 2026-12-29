"""噴射口の暗い周縁と細い高温流、拡散する粒子の速度差を別々に描く。"""
def distribution(s,d,r2,texture):
    pos=s.calc('MAXIMUM',0.,d)
    throat=s.range(d,-1.316,.123,.49,1.)
    def profile(width,energy,decay):
        area=s.mul(width,width)
        axial=s.calc('EXPONENT',s.mul(-decay,pos))
        radial=s.calc('EXPONENT',s.mul(-1.,s.calc('DIVIDE',r2,area)))
        return s.mul(radial,s.calc('DIVIDE',s.mul(energy,axial),area))
    # ベル内では壁近くの気体を暗くし、喉を見込める方向の明るさは保つ。
    shade=s.range(r2,.029,.196,1.,.022)
    opening=s.range(d,-.28,.89,0.,1.)
    aperture=s.add(shade,s.mul(opening,s.add(1.,s.mul(-1.,shade))))
    # 発光は中心の狭い流束と速度分散の大きい散乱層。遠方での希薄化は保つ。
    core=s.add(s.mul(.207,throat),s.mul(pos,.047))
    diffuse=s.add(s.mul(.442,throat),s.mul(pos,.247))
    wall=s.add(s.mul(.89,throat),s.mul(pos,.346))
    # 比較的早く光らなくなる高温成分は喉寄り。金属の反射に重ね過ぎない。
    hot=profile(s.add(s.mul(.241,throat),s.mul(.157,pos)),.137,2.57)
    inner=s.mul(profile(core,.139,.327),texture)
    coast=s.mul(profile(diffuse,.058,.446),texture)
    edge=s.mul(profile(wall,.034,.535),texture)
    return s.mul(aperture,hot),s.mul(aperture,s.add(inner,coast)),s.mul(aperture,edge)

def attach(kernel):
    kernel.distribution=distribution
