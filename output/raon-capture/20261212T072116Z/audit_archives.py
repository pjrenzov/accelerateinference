"""Build the stage-level inventory before reserving the GPU."""
import json
import hashlib
import audit as a


def inventory(roots):
    stages = []
    checks = {}
    for root in roots:
        for arm in sorted((root / 'results').iterdir()):
            snapshot = root / 'traces' / arm.name / 'profiling.sqlite'
            db = None
            plans = [p for p in a.history(arm) if p.parent.name.startswith(
                ('recovery-', 'confirm-', 'width-97-', 'width-193-')) or p.parent.name in
                ('random-021', 'random-022', 'random-028', 'kernel-capture', 'endpoint-256-by-256')]
            if snapshot.exists() and plans:
                db = a.Trace(snapshot)
                checks[db.path] = dict(**db.check, sha256=a.sha(snapshot))
            for file in plans:
                stage = a.stage(file.parent, db)
                l3 = stage['L3']
                plan = a.read(file.parent/'plan.json')
                shapes = [[sorted([m[0],m[2],m[3]] for m in b['members'])] for b in (l3 or {}).get('batches',[])]
                stages.append(dict(run=stage['run'],source=stage['source'],role=stage['role'],deadline_s=stage['deadline_s'],
                    input_signature=hashlib.sha256(json.dumps([[x['index'],x['sha256'],x['target'],x['max_tokens']] for x in plan]).encode()).hexdigest(),
                    batch_signature=hashlib.sha256(json.dumps(shapes).encode()).hexdigest() if shapes else None,
                    case=('users-256' if file.parent.name=='endpoint-256-by-256' else 'users-97' if file.parent.name.startswith('width-97-') else
                          'users-193' if file.parent.name.startswith('width-193-') else 'users-124 or recovery context' if file.parent.name.startswith(('random-021','random-022','recovery-')) else 'ten-user context'),
                    arm=arm.name,stage=file.parent.name,**stage['L1'],L2_samples=len(stage['L2']),L3_scheduled=sum(r.get('scheduled',False) for r in stage['requests']) if db else None,
                    L3_batches=len(shapes) if db else None,L4_verified=len(stage['L4']),snapshot=db.path if db else None))
    return dict(stages=stages,snapshots=checks)

if __name__=='__main__':
    a.put(a.D/'archive-audit.json',inventory([a.S,a.T]))
