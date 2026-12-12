"""Classify earlier ten-user controls independently of the four stock incidents."""
import json
from itertools import combinations
import audit as a

def build(inventory):
    rows = [s for s in inventory['stages'] if s['run'].endswith(('random-028','kernel-capture')) or '/confirm-' in s['run']]
    def arm(s):
        name = s['run'].split('/')[1]
        if name.startswith('opt'):
            return 'resident BF16 dense'
        if name in ('graph','recurrent','selective','finalplain'):
            return name+' (T intervention)'
        return 'stock'
    pairs=[]
    for x,y in combinations(rows,2):
        if x['input_signature']!=y['input_signature']:
            continue
        deadline=x['deadline_s']==y['deadline_s']
        shape=None if None in (x['batch_signature'],y['batch_signature']) else x['batch_signature']==y['batch_signature']
        pairs.append(dict(a=x['run'],b=y['run'],same_ordered_inputs_and_limits=True,same_serving_arm=arm(x)==arm(y),
                          same_deadline=deadline,identical_ordered_member_and_token_shapes=shape,
                          relation='matched replay' if arm(x)==arm(y) and deadline and shape is True else 'related workload'))
    deep=[]
    for arm_name in ('edgebase','randomprof','optcheck'):
        folder=a.S/'results'/arm_name/'kernel-capture'
        db=a.Trace(a.S/'traces'/arm_name/'profiling.sqlite')
        run=a.stage(folder,db)
        for cap in run['L4']:
            batch=next(b for b in run['L3']['batches'] if b['step']==cap['step'])
            members=sorted([m[0],m[2],m[3],m[4]] for m in batch['members'])
            if not any(m[1] for m in members):
                continue
            deep.append(dict(run=run['run'],source=db.path,stage_source=run['source'],step=batch['step'],member_shape=members,
                             batch_event=batch['event'],cuda_event=batch['cuda_event'],capture_event=cap['event_id'],
                             device_kernel_count=len(cap['kernels']),kernel_sum_us=cap['sum_us'],kernel_union_us=cap['union_us']))
    return dict(status='offline context only',sources='archive-audit.json',stages=[dict(run=s['run'],arm=arm(s),input_signature=s['input_signature'],
                deadline_s=s['deadline_s'],scheduled=s['L3_scheduled'],batches=s['L3_batches'],captured_steps=s['L4_verified']) for s in rows],comparisons=pairs,
                related_diagnostic_prefills=deep,exact_modified_random_028='unavailable',notes=['S random-028, confirm seeds and kernel-capture have distinct tags. Kernel-capture is related to random-028 by length and concurrency only.',
                'S optcheck and edgebase have kernel-capture traces. T confirm-00 through confirm-04 use a 90 s deadline and a different intervention series. A null batch comparison means a plain arm lacks scheduler evidence.'])
