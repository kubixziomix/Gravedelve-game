"""A separate save for each New Game. The original character stays in slot one."""
from pathlib import Path
import json,os
from datetime import datetime
from dk_core import State

class Saves:
    def __init__(self,folder):
        self.folder=folder
        self.slot=1
        self.rows=[]
        self.page=0
        if folder:
            self.pointer=folder/'Aktywny.txt'
            try:
                slot=int(self.pointer.read_text(encoding='ascii'))
                if 1<=slot<=999999 and self.path(slot).is_file():self.slot=slot
            except (OSError,ValueError):pass
    def path(self,slot):
        if not self.folder:return None
        return self.folder/('Pielgrzym.json' if slot==1 else f'Pielgrzym-{slot:04d}.json')
    def start(self):
        try:return State(self.path(self.slot))
        except (ValueError,TypeError,KeyError,IndexError,OSError):
            self.slot=self.next_slot()
            return State(self.path(self.slot))
    def select(self,slot):
        if self.folder:
            tmp=self.pointer.with_suffix('.tmp')
            tmp.write_text(str(slot),encoding='ascii')
            os.replace(tmp,self.pointer)
        self.slot=slot
    def next_slot(self):
        i=1
        if self.folder:
            while self.path(i).exists():i+=1
        return i
    def fresh(self,previous):
        slot=self.next_slot()
        fresh=State(self.path(slot))
        for key in ('volume','foot_volume','fov','sprint_toggle','compass'):
            setattr(fresh,key,getattr(previous,key))
        fresh.save()
        self.select(slot)
        return fresh
    def scan(self):
        self.rows=[];self.page=0
        if not self.folder:return
        for path in self.folder.glob('Pielgrzym*.json'):
            try:
                slot=1 if path.stem=='Pielgrzym' else int(path.stem.removeprefix('Pielgrzym-'))
                if slot<=0 or path!=self.path(slot):continue
                data=json.loads(path.read_text(encoding='utf-8'))
                when=path.stat().st_mtime
                row=(slot,int(data['level']),int(data['stage']),int(data['gold']),datetime.fromtimestamp(when).strftime('%d.%m.%Y   %H:%M'),when)
                self.rows.append(row)
            except (OSError,TypeError,KeyError,ValueError):continue
        self.rows.sort(key=lambda r:r[-1],reverse=True)
    @property
    def pages(self):return max(1,(len(self.rows)+4)//5)
    @property
    def visible(self):return self.rows[self.page*5:self.page*5+5]
    def switch(self,slot):
        path=self.path(slot)
        if not path or not path.is_file():raise FileNotFoundError
        state=State(path)
        self.select(slot)
        return state
