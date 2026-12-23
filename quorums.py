"""Independent, finite checks of the public seven-member safety table.
Reads only a list of mathematical records. No Lean program is executed.
Run from the checkout root with unmodified Python, assertions enabled.
"""
import itertools,re,collections
from typing import NamedTuple
from pathlib import Path
ROOT=Path('submission/ConsensusCandidate/Specs')
N=range(7)
NODES=frozenset(N)
OTH=NODES-{0,3}
FAULTS=list(itertools.combinations(N,2))
class Rule(NamedTuple):
    own:int
    mark:bool
    aux:int
    switch:bool
    vec:tuple
    tag:tuple
    def show(self):
        return ('*' if self.own<0 else str(self.own))+('+' if self.mark else ' ')+('-' if not self.aux else str(self.aux))+('!' if self.switch else ' ')+' '+','.join(self.vec)
    def sub(self,i,a,b):
        if self.vec[i]!=a:return self
        return self._replace(vec=self.vec[:i]+(b,)+self.vec[i+1:])
def read(p=ROOT/'StrictBase.lean'):
    table=[]
    for line in p.read_text().splitlines():
        m=re.fullmatch(r'\s*⟨\.(o\d|any), (true|false), \.(a\d|none), (true|false), (.*?), \[(.*?)\]⟩[\],]*',line)
        if not m:continue
        pat=tuple(x.strip()[1:] for x in m[5].split(','))
        tag=tuple(map(int,m[6].split(',')))
        assert len(pat)==7
        table.append(Rule(-1 if m[1]=='any' else int(m[1][1]),m[2]=='true',0 if m[3]=='none' else int(m[3][1]),m[4]=='true',pat,tag))
    return table
def excl(a,b):
    if a=='B' or b=='B':return False
    if a in ('M','S') or b in ('M','S'):
        return a=='M' and b=='M' or not (a in ('M','S') and b in ('M','S'))
    if a.startswith('R') or b.startswith('R'):return a!=b
    return a==b=='U'
def support(a,b):
    wi={i for i,(x,y) in enumerate(zip(a.vec,b.vec)) if excl(x,y)}
    if a.mark and b.mark:wi.add(0)
    if a.aux and a.aux==b.aux:wi.add(a.aux)
    return wi
def ok(a,b):
    c=support(a,b)
    return a.own in c or b.own in c or len(c)>=3
def bad_pairs(table):
    return [(i,j) for i,a in enumerate(table) for j,b in enumerate(table[i:],i) if not ok(a,b)]
def fault(e,missing):
    if e.own in missing:return True
    h=NODES-set(missing)
    v=e.vec
    adv=0 in h and any(v[i]=='M' for i in h)
    s=adv and 3 in h and v[3]=='S'
    pos={i for i in h if v[i] in ('M','U')}
    back={i for i in h if v[i] in ('M','U') or v[i].startswith('R')}
    if not(pos or e.aux in h and e.aux or s):return False
    return len(back)+int(s)+sum(v[i]=='T' for i in h)>=3 or (len(back&OTH)>=2 and any(v[i]=='N' for i in h&OTH))
def check(e):
    v=e.vec
    return (v[0] in ('B','M') and all(v[i]!='S' for i in OTH)
        and (not e.aux or v[e.aux].startswith('R'))
        and ({i for i in N if v[i]=='T'}==({e.own} if e.switch else set()))
        and (not e.switch or 1<=e.own<=6) and len(e.tag)==5 and tuple(sorted(set(e.tag)&NODES))==e.tag
        and (not e.mark or v[0]=='M' or v.count('M')>=3 or e.own>=0 and v[e.own]=='M')
        and all(fault(e,f) for f in FAULTS))
def inspect(tab):
    print('rules',len(tab),'distinct',len(set(tab)),'invalid entries',[i for i,e in enumerate(tab) if not check(e)][:12])
    clash=bad_pairs(tab)
    print('upper triangle',len(tab)*(len(tab)+1)//2,'conflicts',len(clash))
    return clash
def matches(p,v):
    return p=='B' or p==v or p=='S' and v in ('M','X') or p in ('T','N') and v in ('N','U')
def hit(e,i,v,aux=0,owns=True):
    return e.own in (-1,i) and (e.switch or owns) and (not e.aux or e.aux==aux) and all(matches(p,u) for p,u in zip(e.vec,v))
if __name__=='__main__':
    tab=read()
    assert not inspect(tab) and len(tab)==420 and all(map(check,tab))
    print('Last column',collections.Counter(e.vec[6] for e in tab))
    for x,y in itertools.combinations(['R01','R12','R02','R03','R04','R05'],2):
        paired=[e.sub(6,y,x) for e in tab]
        assert all(map(check,paired))
        failures=bad_pairs(paired)
        print('Report fusion',x,y,'conflicts',len(failures))
        assert failures
    merged=[e.sub(6,'R12','R01') for e in tab]
    clash=inspect(merged)
    assert len(clash)==110
    print('Merged rows',sum(a!=b for a,b in zip(tab,merged)))
    print('Families',collections.Counter((tab[i].own,tab[j].own) for i,j in clash))
    for i,j in clash[:10]:print(i,tab[i].show(),j,tab[j].show(),'remaining conflict columns',support(merged[i],merged[j]))
