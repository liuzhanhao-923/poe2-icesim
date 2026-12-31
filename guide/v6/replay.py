"""V6 Solved Exile snapshot replay. Python 3.12+. No network."""
import math,heapq,random,json,statistics as st,sys,gzip,argparse
from pathlib import Path
from discharge import discharge, remaining_shocks
import csv
D={}
def run(b,seed,T=30,limit=340,start=(3,0,0),overlap=.75,move=.18,mag=0,mode=3,storm='on',resources=False,inv=1.5,press=.12,siphon=True,exposure=1,flask=400,flasks=4,remnant=None,pick=.75,shock=1,force=None,invfactor=1,refund=.25,ecap=600,threshold=240,carry=3,eff=None,echo=0,enemy=0,low=False,attack=0,extraRegen=0,ignite=.45,tms=1,manualcost=1,delay=0,tri_gain=14,tri_pre=0,locktime=1,wind=.0,liv=.0,trace=None,frozenBonus=None,frozenDur=4.8,remPower=1,triggerCost=1,refire=0,roll=0,action=.2,freezeLoss=0,drainMult=1,preload=1,regenFactor=1,speedFactor=1,extraI=0,initialMana=1,pressureGap=3,igenergy=1,after=None,until=8,repeatAt=0,glove=True,refresh=0,orb=-1,orbSec=.53,orbCost=128,ballGap=5,fireCost=1,window=None,cover=0,period=2.5,phase=-1,prob=0,swapoff=None,wallgap=2.85,disgap=1.023,baseDrain=0,moreTime=0,
        powerUnits=20, revised=True, manaPick=None, bite=None, biteSecs=9, wallFrac=1, specificWall=0, strictZen=True, rtSecs=0, conSec=12, conGain=.72, norepeatMana=False, siphonPower=True, zap=0, hitChance=1.0, noBreak=0, wallKeep=1.0, cometP=None, moreFreeze=1, noGlobalShock=False, zenTiming='before', gainFire=.0):
 # 'on' means analytic ceiling, 'off' means none, 'tap' means initially leaving and using the 2s buff,
 # 'hold' integrates its escalating drain and turns it off as soon as the pool is exhausted
 v,v0=b
 eff=eff or v['manaEff']
 if revised:
  v=v.copy()
  v['remRes']='Remnant Resonance' in v.get('remS',[])
  v['remPot']='Remnant Potency' in v.get('remS',[])
  v['manyRem']='Abundant Remnants II' in v.get('remS',[])
  if 'Cooldown Recovery II' in v.get('links',{}).get('Frost Wall',[]):
   wallgap*=v.get('wcd',2.508)/2.508
  if specificWall:wallgap=v.get('wcd',wallgap)+specificWall-1
  disgap=v.get('dcd',disgap)
 noBomb=v.get('noB',False)
 cas='Spell Cascade' in v.get('links',{}).get('Cast on Elemental Ailment',['Spell Cascade'])
 zen=[strictZen and 'Zenith II' in v.get('links',{}).get(k,[]) for k in ['Ice Nova','Frost Wall','Cast on Elemental Ailment','Frostflame']]
 focusC="Elemental Focus" in v.get('links',{}).get('Cast on Elemental Ailment',[])
 remProb=pick if manaPick is None else manaPick
 can_bite=tuple("Ice Bite II" in v.get("links",{}).get(g,[]) for g in ["Ice Nova","Frost Wall","Cast on Elemental Ailment"])
 actualBite=bool(bite and any(can_bite))
 zactive=[False]*4;zready=0;zn=0;bfExpire=0.;bfApply=0;bfTime=0.;iceRem=0;alls=0;nf=0;wf=0;cf=0;wallCount=0
 if v.get('fastBottle'):flasks=0
 if v['remLv']:
  if remnant is None:remnant={18:251,19:271,20:281}.get(v['remLv'],251)+2*v['remQ']
  remnant=remPower*remnant*(1.4 if v['remRes'] else (1.25 if v['remPot'] else 1))
 if v['invoke'] or v['coc']:
  threshold=v['skill']['V']['energy'] or threshold;ecap=v['skill']['V']['ecap'] or ecap
 if storm!='on':assert v0 is not None, 'no storm-off capture'
 if not v['storm']:storm='off'
 R,J,P,U,A,B,H,Q=[random.Random(seed+osalt) for osalt in range(0,800000,100000)]
 Z=random.Random(seed+1000000);balls=0;nextBall=0;credits=0
 S=random.Random(seed+800000);L=random.Random(seed+900000)
 q=[];serial=0
 def push(time,k,arg=0):
  nonlocal serial
  if time>T:return
  serial+=1;heapq.heappush(q,(time,serial,k,arg))
 keepR=random.Random(seed+934334);arch=[0.,0.,0.,30.]
 def earn(pay=0,kind=''):
  if t<arch[0]:return
  if v['source31']=='mana':
   arch[1]+=pay
   if arch[1]<M:return
   arch[1]=0.
  elif kind!=v['source31']:return
  arch[3]=min(arch[3],t)
  arch[2]+=min(T-t,10.)
  arch[0]=t+10
 recent=[-5];a,b,c=start;dmg=[0.]*6;aff=[0.,tri_pre,0.];palette=[force if force is not None else A.randrange(3) for _ in range(2+int(T/conSec))]
 # mana state
 M=v['pool'];mp=M*initialMana;g=v['regen']*regenFactor+extraRegen;spent=0;wanted=0;atm=0;remready=0;dry=0;manaarea=0;fnum=0;nextsip=0
 tempest=storm=='hold';drain=(baseDrain or .01*M) if tempest else 0;alive=0;time=0;tick=0;cycle=0;miss=0;recovered=0;stormtime=0
 hitSpill=0;poolBefore=0;poolCount=0;hours=0;mass=0;healthLeft=v['hp'];firstLeak=0;numleaks=0;manaFromRem=0
 def add(x,over=False):
  nonlocal mp,recovered
  orig=mp;mp=min(2*M if over else max(M,mp),mp+x);recovered+=mp-orig
 def step(t):
  nonlocal mp,time,atm,dry,manaarea,drain,tempest,alive,stormtime
  dt=t-time
  if dt<=0:return
  old=mp
  if tempest and drain>g and mp<=(drain-g)*dt:
   up=mp/(drain-g)
   alive+=up;tempest=False;drain=0
   mp=min(M,g*(dt-up))
   if old>.35*M and v['atm']:atm=time+(old-.35*M)/(old/up if up else 1)+4
   manaarea+=(old*up+mp*(dt-up))*.5
   dry+=min(up,.35*M/(old/up if up else 1))+min(.35*M/g,dt-up)
  else:
   if tempest:alive+=dt
   mp=max(0,min(max(mp,M),mp+(g-drain)*dt));manaarea+=.5*(mp+old)*dt
   if old<=.35*M and mp<=.35*M:dry+=dt
   elif old<=.35*M:dry+=dt*(.35*M-old)/(mp-old)
   elif mp<=.35*M:
    cross=dt*(old-.35*M)/(old-mp)
    dry+=dt-cross
    if v['atm']:atm=time+cross+4
  time=t
 def pay(cost):
  nonlocal mp,atm,tempest,drain,wanted,spent,fnum,nextsip,miss
  raw=cost*(eff if mp<=.35*M and resources else 1)
  if resources and mp<=.35*M and t>=nextsip and fnum<flasks and flask:
   add(flask);fnum+=1;nextsip=t+2
   raw=cost*(eff if mp<=.35*M else 1)
  wanted+=raw
  if not resources:
   spent+=raw;return True
  if mp<raw and t>=atm:
   miss+=1;return False
  orig=mp;scale=min(mp,raw);mp-=scale;spent+=scale;earn(scale)
  if mp<=.35*M<orig and v['atm']:atm=t+4
  if tempest:
   drain+=.3*scale*drainMult
   if not mp:tempest=False;drain=0
  return True
 def active():
  return storm=='on' or tempest or storm=='tap' and t<=2*tms
 wStart=phase if phase>=0 else random.Random(seed+1177777).random()
 wRand=random.Random(seed+1988888)
 windows=[wRand.random()<prob for _ in range(int(T/period)+3)]
 def data(k):
  if actualBite and t<bfExpire:return D[bite if active() else bite.replace('YK6Mb','YK6Drop')]['skill'][k]
  if window and ((t/period+wStart)%1)<cover and (not prob or windows[int(t/period+wStart)]):return D[window]["skill"][k]
  if after is not None and (t%repeatAt if repeatAt else t)>=until:return after[k]
  return (v if active() else v0)['skill'][k]
 def rem(j):
  nonlocal a,b,c
  x=[a,b,c]
  for e in ((j,P.choice([i for i in range(3) if i!=j])) if v['refraction'] else (j,)):
   if x[e]<carry:x[e]+=1
  a,b,c=x
 def sip(element):
  nonlocal iceRem
  ch=.05+.001*v['siphonQ']
  if revised and element==0 and siphonPower:ch=min(1,ch*powerUnits)
  if siphon and S.random()<ch:
   if element==0:iceRem+=1
   for _ in range(1+int(S.random()<(.35*v['manySiphon']+.10*v['bonusRem']))):
    if S.random()<pick:
     push(t+.65,'r',element)
     if v['repeat'] and S.random()<pick:push(t+3.65,'r',element)
 wall=0;pending=False;queued=False
 cold=frozen=burn=lock=shocklock=ready=power=invpower=finish=0.;shocks=[]
 n=ni=wi=ci=coa=dis=ice=use=buttons=misscoa=missv=stalls=0;vc=0;lastbuff=0;sumtri=0;weighted=0
 hold=0;icd=0;early=0;exechits=0
 def elem(z,idx,parts,fac=1,frozen_hit=None):
  nonlocal sumtri,weighted,finish,exechits,zn,zready
  extra=1
  if v['con']:
   # Solved Exile prices one third of the random buff into every element.
   # Strip it, then roll the active type for each configurable interval.
   choice=palette[int(t/conSec)]
   parts=[val*(((1+conGain) if j==choice else 1)/1.24) for j,val in enumerate(parts)]
   extra=((1+conGain) if choice==1 else 1)/1.24
  fk=['NI','W','C','D','C','B'][idx]
  fb=1+frozenBonus if frozenBonus is not None else v.get('fmul',{}).get(fk,1.187)
  on_frozen=frozen>t if frozen_hit is None else frozen_hit
  left=remaining_shocks(len(shocks),idx==3)
  mult=(1+left*(.15 if v['double'] else .20)*(1+mag))*(fb if on_frozen else 1)*exposure
  if idx<4 and zen[idx]:
   zn+=1
   zenOn=(mp>.90*M) if idx==3 or zenTiming=='hit' else zactive[idx]
   if zenOn:zready+=1
   else:mult/=1.3
  if rtSecs and t>rtSecs and idx<4 and 'Rising Tempest' in v.get('links',{}).get(['Ice Nova','Frost Wall','Cast on Elemental Ailment','Frostflame'][idx],[]):
   mult*=1.24/1.36
  if v['tri']:
   tr=1+.06*int(sum(aff)//30);sumtri+=tr-1;weighted+=1;mult*=tr
   if sum(parts)>0:
    rec=[x*L.uniform(1-roll,1+roll) for x in parts]
    key=rec.index(max(rec))
    for j in range(3):aff[j]=min(100,max(0,aff[j]+(tri_gain if j==key else -3)))
  if (low or enemy and sum(dmg)>=enemy*.65) and idx<4 and v['exec'][idx]:
   mult*=1.30;exechits+=1
  up=t-recent[0]<4
  if up:parts=[p*x for p,x in zip(parts,z['boost'])]
  val=z['h']*sum(parts)*fac*mult
  dmg[idx]+=val
  if trace is not None:trace.append([round(t,4),idx,round(val),round(mp),round(max(0,atm-t),2),int(power),int(invpower),a,b,c,left,int(on_frozen)])
  if not finish and enemy and sum(dmg)>=enemy:finish=t
  return mult*fac*extra*(z['boost'][1] if up else 1)
 def hit(k,idx,manual=True,factor=1):
  nonlocal cold,frozen,burn,power,queued,invpower,remready,coa,misscoa,ci,c
  nonlocal nf,wf,cf,bfExpire,bfTime,bfApply
  z=data(k);mult=elem(z,idx,z['parts'],factor)
  if idx==2 and focusC:return
  gain=0
  if t>=frozen:
   cold+=z['fr']*mult*U.uniform(.8,1.2)*moreFreeze
   if cold>=limit:
    cold=0;frozen=t+frozenDur;sip(0)
    if idx==0:nf+=1
    elif idx==1:wf+=1
    else:cf+=1
    if idx<3 and can_bite[idx]:
     bfApply+=1;bfTime+=min(T,t+biteSecs)-max(t,bfExpire);bfExpire=t+biteSecs
    if manual:gain+=10
  if len(shocks)<(2 if v['double'] else 1) and t>=shocklock and J.random()<z['shock']*.01*shock:
   shocks.append(t+v['shockseconds'])
   if not revised or len(shocks)==1:sip(1)
   if manual:gain+=1
  if t>=lock and (t>=burn or (not glove and manual and refresh and Z.random()<refresh)) and J.random()<min(z['ignite']*.01,(1 if k in ('C','V') else ignite)):
   if not revised or burn<=t:sip(2)
   burn=t+5.5;earn(kind='nova' if k in ('N','NI') else 'wall' if k in ('W','WI') else '-')
   if manual:gain+=igenergy
   if glove and not queued:push(max(ready,t+J.uniform(.033,.13)),'e');queued=True
  crit=H.random()<z['crit']*.01
  if v['coc'] and manual and crit:
   extra=data('V')
   invpower+=extra['ec']
   if invpower>=threshold:
    invpower=threshold*.5 if Q.random()<extra['ref']*.01 else 0
    push(t+.01,'critCast')
  if resources and v['rem'] and t>=remready and (shocks or t<burn or t<frozen) and crit:
   remready=t+2
   for rep in range(1+int(B.random()<(.35*v.get('manyRem',False)+.10*v['bonusRem']))):
    if B.random()<remProb:
     rd=t+.65+(5 if v['remRes'] else 0)
     push(rd,'mana')
     if v['repeat'] and not norepeatMana and B.random()<remProb:push(rd+3,'mana')
  if gain:charge(gain)
 def charge(gain):
   nonlocal power,invpower,coa,ci,c,misscoa
   cm=data('C');power+=gain*cm['eg']
   if v['invoke'] and t>=icd:
    invpower=min(ecap,invpower+gain*data('V')['eg']*invfactor)
   if power>=cm['energy']>0:
    power=cm['energy']/2 if J.random()<cm['ref']*.01 else 0
    zactive[2]=mp>.90*M
    if pay((data('C')['cost']+data('B')['cost'])*triggerCost):
     recent[0]=t;coa+=1;i=min(3 if cas else 1,c);c-=i if not v.get('saveinf') or keepR.random()>=v.get('savepct',.1) else 0;ci+=i
     push(t+.55,'c',i)
     if not noBomb and S.random()<pick:
      push(t+1.05,'r',2)
      if v['repeat'] and S.random()<pick:push(t+4.05,'r',2)
    else:misscoa+=1
 # start with a placed wall action and three cold infusions. Delay a complete additional cast for each missed manual action.
 push(wind,'act')
 if a>=2 and preload:
  push(3,'r');push(3.12,'r')
 if inv and v['invoke']:
  for j in range(1,int(T/inv)+1):push(j*inv,'press')
 if attack and v['share']:
  for j in range(1,int(T/pressureGap)+1):push(pressureGap*j,'att')
 while q:
  t,_,k,x=heapq.heappop(q)
  if t>T:break
  if resources:step(t)
  shocks=[i for i in shocks if i>t]
  if k=='r':rem(x)
  elif k=='mana':
   before=mp;add(remnant,True);manaFromRem+=mp-before
  elif k=='att':
   poolBefore+=mp;poolCount+=1
   old=mp;mp=max(0,mp-attack*v['share']/100)
   if old<attack*v['share']/100:
    hitSpill+=attack*v['share']/100-old;numleaks+=1
    if not firstLeak:firstLeak=t
   if tempest and mp<=0:tempest=False;drain=0
   if mp<=.35*M<old and v['atm']:atm=t+4
  elif k=='credit':
   credits+=x
   charge(x)
  elif k=='act':
   if hold>t:push(hold,'act');continue
   w=not pending and t>=wall
   if orb>=0 and t>=nextBall and not pending and not w and c>0 and pay(orbCost):
    balls+=1;nextBall=t+ballGap;c-=min(c,fireCost)
    # K full 49.4-energy equivalents per cast spread over 2 s. No direct ball damage assumed.
    # This is an exogenous sensitivity input, not a claim that every ground pulse generates energy.
    for jj in range(int(orb)):push(t+orbSec+2*(jj+.5)/orb,'credit',1.0)
    push(t+orbSec+(R.uniform(.32,1.45) if R.random()<move else 0),'act')
    continue
   dur=R.uniform(.94,1.06)/(v['rate']*speedFactor)*(wallFrac if w else 1)
   zactive[int(w)]=mp>.90*M
   if not pay(data('W' if w else 'N')['cost']*manualcost):
    stalls+=1;push(t+action,'act');continue
   if w:wall=t+wallgap;pending=True;wallCount+=1
   else:
    push(t+dur,'n')
    if pending:push(t+dur+.04,'w');pending=False
   push(t+dur+(R.uniform(.32,1.45) if R.random()<move else 0),'act')
  elif k=='n':
   n+=1;i=int(a>0);a-=i if not v.get('saveinf') or keepR.random()>=v.get('savepct',.1) else 0;ni+=i;hit('NI' if i else 'N',0)
  elif k=='w':
   i=min(3,b);b-=i if not v.get('saveinf') or keepR.random()>=v.get('savepct',.1) else 0;wi+=i
   for j in range(6):
    if P.random()<overlap*wallKeep:push(t+.027*j,'h',j//2<i)
  elif k=='h':
   hit('W',1)
   if x:hit('WI',1)
  elif k in ('c','v'):
   cascade=(k=='c' and cas) or (k=='v' and v['hasCascadeV'])
   for j in range(3 if cascade else 1):
    if not cascade or P.random()<(overlap if cometP is None else cometP):hit('C' if k=='c' else 'V',2 if k=='c' else 4,False,1+(j<x))
   if k=='c' and liv and not noBomb:hit('B',5,False,liv)
  elif k=='critCast':
   if pay(data('V')['cost']*triggerCost):
    i=min(3,c);c-=i if not v.get('saveinf') or keepR.random()>=v.get('savepct',.1) else 0;vc+=i;use+=1;push(t+.55,'v',i)
   else:missv+=1
  elif k=='press':
   if invpower<threshold:continue
   rep=int(invpower//threshold);invpower-=threshold*rep;buttons+=1;icd=t+.2
   for j in range(rep):
    if Q.random()<data('V')['ref']*.01:invpower=min(ecap,invpower+threshold*.5)
   hold=t+press
   # also delay an in-progress scheduled action by the modeled cost of a keypress
   for j,y in enumerate(q):
    if y[2]=='act':q[j]=(y[0]+press,*y[1:]);heapq.heapify(q);break
   for j in range(rep):
    if not pay(data('V')['cost']*triggerCost):missv+=1;continue
    i=min(3,c);c-=i if not v.get('saveinf') or keepR.random()>=v.get('savepct',.1) else 0;vc+=i;use+=1;push(t+.55+.1*j,'v',i)
  elif k=='e':
   queued=False
   if t>=burn:continue
   f=frozen>t;dis+=1;ice+=int(f);z=data('D')
   uses=mode if f else 0
   elem(z,3,discharge(z,bool(shocks),int(f)),frozen_hit=uses>1)
   for remaining in range(uses-2,-1,-1):
    elem(z,3,(0,z['parts'][1],0),frozen_hit=remaining>0)
   recent[0]=t
   if shocks:shocks.pop(0);shocklock=t+locktime
   if f:frozen=t;limit*=1+freezeLoss
   burn=t;lock=t+locktime;ready=t+disgap
  if finish:break
 end=finish or T
 if resources:step(end)
 return [arch[2]/T,arch[3],sum(dmg)/end,*[i/end for i in dmg],n,ni,wi,ci,coa,dis,ice,use,buttons,vc,misscoa,missv,min(stalls*action,end),spent/end,mp, manaarea/end/M if resources else 1,dry/end,fnum,alive if storm=='hold' else 0,sumtri/max(1,weighted),end,float(finish>0),exechits,numleaks,hitSpill,poolBefore/max(1,poolCount),manaFromRem/end,wanted/end,balls,credits,nf,wf,cf,bfTime/end,bfApply,iceRem,wallCount,zready/max(1,zn)]

names=['coverage31', 'first31', 'dps', 'nova', 'wall', 'comet', 'ed', 'invocation', 'bomb', 'casts', 'infused', 'wallLightning', 'cometFire', 'coa', 'disch', 'triple', 'invcasts', 'buttons', 'invfire', 'coaFail', 'invFail', 'stalled', 'spentPerSec', 'manaEnd', 'avgMana', 'lowTime', 'pots', 'drainSec', 'affinity', 'killTime', 'killed', 'executeHits', 'leaks', 'spill', 'prehit', 'remPerSec', 'wantedPerSec', 'balls', 'credits', 'nFreezes', 'wFreezes', 'otherFreezes', 'biteUptime', 'biteCount', 'iceRem', 'walls', 'zenUptime']
def estimate(job):
 k,mode,args,n=job
 v=D[k].copy();v['manaEff']=(.89 if v['omni'] else .845) if v.get('potent',False) else 1.
 v['ratio']=1.24 if v['con'] else 1.
 a=[]
 for j in range(n):
  z=run((v,D[args['swapoff']] if args.get('swapoff') else v),19600412+j,resources=True,**args)
  assert len(names)==len(z)
  a.append(z)
 table=dict(zip(names,zip(*a)))
 m={key:st.fmean(values) for key,values in table.items()}
 m['freqSpill']=st.fmean(q>0 for q in table['leaks'])
 m['dps_se']=st.stdev(table['dps'])/math.sqrt(n) if n>1 else 0
 m['kill_se']=st.stdev(table['killTime'])/math.sqrt(n) if n>1 else 0
 return dict(key=k,scene=mode,iterations=n,**{x:round(y,6)for x,y in m.items()})

cases,panels=json.loads(gzip.decompress(Path(__file__).with_name('inputs.json.gz').read_bytes()))
with Path(__file__).with_name('changes.tsv').open(encoding='utf8') as fp:
 refs={row['场景']:float(row['新秒伤']) for row in csv.DictReader(fp,delimiter='\t')}
if refs.keys()!=cases.keys():raise ValueError('Missing reference case')
for key in cases:cases[key][3]=refs[key]
def replay(task):
 name,n=task
 b,opt,count,ref,keys=cases[name]
 D.clear()
 D.update({k:panels[i] for k,i in keys.items()})
 result=estimate((b,name,opt,n or count))
 return name,result['dps'],ref

if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 ap=argparse.ArgumentParser()
 ap.add_argument('names',nargs='*',choices=None)
 ap.add_argument('--list',action='store_true')
 ap.add_argument('--all',action='store_true')
 ap.add_argument('--rounds',type=int)
 ap.add_argument('--workers',type=int,default=1)
 args=ap.parse_args()
 if args.list:
  for name,(_,_,count,dps,_) in cases.items():print(name,count,dps)
  sys.exit()
 selected=list(cases) if args.all else args.names or ['YK6Mb1/mid','YK6Con/mid','YK6Mb2/mid']
 if set(selected)-cases.keys():ap.error('Unknown case. See --list')
 if args.workers<1 or (args.rounds is not None and args.rounds<1):ap.error('Use positive integers')
 jobs=[(name,args.rounds) for name in selected]
 failed=[]
 with ProcessPoolExecutor(args.workers) as pool:
  for name,dps,ref in pool.map(replay,jobs):
   print(name,round(dps,2),'reference',round(ref,2),flush=True)
   if not args.rounds and abs(dps-ref)>.01:failed.append(name)
 if failed:sys.exit('DPS mismatch: '+str(failed))

