"""右手の小指から筆圧を受け、薬指を遅らせて開く。"""
from candidate import RIG,revise,ease,radians
def balance(sc):
    bones=sc.objects[RIG].pose.bones
    for finger,delay in [('Pinky',0.),('Ring',3.)]:
        for j in range(3):
            key='R_'+finger+str(j+1)
            def move(t,q):
                u=ease(t,247.,267.)*(1.-ease(t,308.,320.))
                if not u:return
                a=ease(t,275.+delay+j*.45,288.+delay+j*.45)
                if finger=='Pinky':
                    change=(1.-a)*[1.9,4.8,6.6][j]+a*[.0,-.24,-.69][j]
                else:
                    change=(1.-a)*[1.15,3.2,2.3][j]+a*[.22,-3.1,-4.2][j]
                r=q.to_euler('XYZ')
                r.x+=radians(change*u)
                return r.to_quaternion()
            revise(bones[key],key,move)
