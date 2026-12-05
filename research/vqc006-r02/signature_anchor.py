"""Conditional retained-anchor fix for prior stateful toy. Both DBs local.
No independent operator. Joint rollback must remain an explicit failure.
"""
import sys,pathlib,tempfile,json,sqlite3,random
from contextlib import closing
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'vqc006-r01'))
from merkle_lamport import Tree, init_db, reserve, copydb, verify, attack_reused

def current(path,root):
    with closing(sqlite3.connect(path)) as c:
        row=c.execute('SELECT next FROM state WHERE root=?',(root,)).fetchone()
        if row is None:raise ValueError('missing state')
        return row[0]
def sign_anchored(tree,local,anchor,context,message,interrupt=False):
    # Serialize on the local DB, then compare and reserve on retained anchor.
    # Crash between commits burns a leaf and fails closed (manual recovery needed).
    with closing(sqlite3.connect(local)) as c,c:
        c.execute('BEGIN IMMEDIATE')
        row=c.execute('SELECT next FROM state WHERE root=?',(tree.root,)).fetchone()
        if row is None or row[0]!=current(anchor,tree.root):raise ValueError('anchor mismatch')
        i=reserve(anchor,tree.root,tree.height)
        if i!=row[0]:raise ValueError('anchor race')
        if interrupt:raise RuntimeError('anchor committed, local rolled back')
        c.execute('UPDATE state SET next=? WHERE root=?',(i+1,tree.root))
    return tree.sign_leaf(i,context,message)
def rejects(fn):
    try:fn();return False
    except (ValueError,RuntimeError):return True
def experiment():
    rng=random.Random(202612050605);ctx=b'local synthetic';rows=[]
    for case in ('local_restore','anchor_restore','both_restore','interrupted'):
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp);t=Tree(rng.randbytes(32),2,8);local,anchor=d/'local.db',d/'anchor.db';ls,as_=d/'local.snap',d/'anchor.snap'
            for p in (local,anchor):init_db(p,t.root)
            copydb(local,ls);copydb(anchor,as_)
            if case=='interrupted':
                stopped=rejects(lambda:sign_anchored(t,local,anchor,ctx,b'm1',True));again=rejects(lambda:sign_anchored(t,local,anchor,ctx,b'm2'))
                rows.append({'case':case,'first_stopped':stopped,'second_rejected':again,'local_index':current(local,t.root),'anchor_index':current(anchor,t.root)});continue
            a=sign_anchored(t,local,anchor,ctx,b'm1');assert verify(t.root,t.height,t.bits,ctx,b'm1',a)
            if case in ('local_restore','both_restore'):copydb(ls,local)
            if case in ('anchor_restore','both_restore'):copydb(as_,anchor)
            if case=='both_restore':
                b=sign_anchored(t,local,anchor,ctx,b'm2');rows.append({'case':case,'same_leaf':a[:4]==b[:4],'valid':verify(t.root,t.height,t.bits,ctx,b'm2',b),'forgery':attack_reused(t.root,t.height,t.bits,ctx,b'm1',a,b'm2',b)})
            else:rows.append({'case':case,'second_rejected':rejects(lambda:sign_anchored(t,local,anchor,ctx,b'm2'))})
    return rows
if __name__=='__main__':print(json.dumps(experiment(),sort_keys=True,indent=2))
