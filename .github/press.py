"""Archive-only photo selection. No network dependency during publication."""
from pathlib import Path
from collections import defaultdict
import json,re,hashlib,html
import portfolio
here=Path(__file__).parent
catalog=json.loads((here/'press.json').read_bytes())
overrides=json.loads((here/'press_notes.json').read_bytes())
by_team=defaultdict(list)
for ident,item in catalog.items():
    by_team[item['sport'],item['team']].append(ident)
def prepare():
    patterns=defaultdict(list)
    for (sport,team),ids in by_team.items():
        short=catalog[ids[0]]['short']
        names={team,short}
        if sport in ('NCAAB','NCAAF'):
            names.add(team.split(' ')[0] if team.startswith(('Duke ','UConn ','Kansas ','Indiana ')) else team.rsplit(' ',1)[0])
            if team.startswith('North Carolina '):names.add('North Carolina')
            if team.startswith('Alabama '):names.add('Alabama')
        if team=='Athletics':names.update(["A's","Aâ€™s"])
        if team=='AtlÃ©tico Madrid':names.add('Atletico')
        if team=='Newcastle United':names.add('Newcastle')
        if team=='Paris Saint-Germain':names.add('PSG')
        patterns[sport].append((team,re.compile(r"(?<!\w)(?:"+'|'.join(map(re.escape,names))+r")(?!\w)",re.I)))
    return patterns
patterns=prepare()
def validate(root):
    for ident,r in catalog.items():
        if not portfolio.cleared(r) or not re.fullmatch('/arena/press/'+ident+r'\.(webp|jpg)',r['src']):
            raise ValueError('Invalid press asset '+ident)
        if hashlib.sha256((root/r['src'][1:]).read_bytes()).hexdigest()!=r['sha256']:
            raise ValueError('Changed press asset '+ident)
class Desk:
    def __init__(self):
        self.used=defaultdict(list)
        self.pairs=set()
        self.pos=0
    def pick(self,key,title,sport,summary,date):
        self.pos+=1
        seed=int(hashlib.sha256(key.encode()).hexdigest()[:8],16)
        def mentions(text):
            hits=[]
            for team,pattern in patterns.get(sport,[]):
                m=pattern.search(text)
                if m and re.match(r' (?:State|Tech|Southern|A&M)\b',text[m.end():]):continue
                if m and (m[0][0].isupper() or m[0][0].isdigit()):hits.append((m.start(),team))
            return [team for _,team in sorted(hits)]
        teams=mentions(title)
        if not teams and sport not in ('Soccer','NCAAF','NCAAB') and 'Game slate' not in title:
            teams=mentions(summary[:125])
        options=[]
        for team in teams[:2]:
            choices=[h for h in by_team[sport,team] if len(self.used[h])<5 and (not self.used[h] or self.pos-self.used[h][-1]>17)]
            if not choices:continue
            choices.sort(key=lambda h:(len(self.used[h]),(int(h[:8],16)^seed)))
            options.append(choices[0])
        if not options:return ''
        options.sort(key=lambda h:len(self.used[h]))
        h=options[0]
        if len(options)==2 and (self.pos==1 or self.used[h] or catalog[h]['ratio']<1 or seed%4==0) and tuple(sorted(options)) not in self.pairs:
            layout='duel'
            options.sort(key=lambda a:teams.index(catalog[a]['team']))
            self.pairs.add(tuple(sorted(options)))
        else:
            options=[h]
            layout=('bleed','east','west','caption','east')[len(self.used[h])] if catalog[h]['ratio']>=1.25 else ('west','east','caption','west','east')[len(self.used[h])]
        parts=[]
        for ident in options:
            self.used[ident].append(self.pos)
            r=catalog[ident]
            credit=html.escape(portfolio.credit(r))
            parts.append(f'<img class="bl-photo" loading="lazy" decoding="async" alt="" width="760" height="400" src="{r["src"]}" title="{credit}">')
        names=' / '.join(catalog[a]['short'] for a in options)
        stamp=html.escape(date)
        if layout in ('west','east') and len(teams)>1:
            names=' / '.join(catalog[by_team[sport,t][0]]['short'] for t in teams[:2])
        tint=['#075182','#66283e','#00665e','#3d347c','#853321'][seed%5]
        return (f'<span class="bl-art" data-story="{key}" data-sport="{sport}" data-photo="{layout}" style="--ink:{tint}">'
                +''.join(parts)+f'<em aria-hidden="true"><i>{sport} &nbsp; {stamp}</i>{html.escape(names)}</em></span>')
