"""Make fixed chat prompts of calibrated token lengths using the deployed tokenizer."""
import argparse, hashlib, json, random
from pathlib import Path
from transformers import AutoTokenizer
p=argparse.ArgumentParser()
p.add_argument("out",type=Path)
args=p.parse_args()
tok=AutoTokenizer.from_pretrained("/home/admin2/raon-vllm/Raon-1-mini",local_files_only=True,trust_remote_code=True)
vocab="apple island orange cloud lamp paper train steel water cable road wood stone tree light berry peach plum violet olive green bronze lilac boat coast piano drum bell pond fern frog grass grain pearl".split()
def make(seed, target):
    rng=random.Random(seed)
    # First user tokens differ, including across repeated stages.
    prefix=' '.join(rng.choices(vocab,k=5))+' '+hashlib.sha256(str(seed).encode()).hexdigest()[:16]+'. List the following words in order, separated by spaces. Keep listing until stopped. Words:'
    words=rng.choices(vocab,k=target+10)
    def render(n):
        msg=prefix+' '+' '.join(words[:n])
        ids=tok.apply_chat_template([{"role":"user","content":msg}],add_generation_prompt=True,enable_thinking=False,tokenize=True)
        return msg,len(ids["input_ids"] if hasattr(ids,'keys') else ids)
    n=target-55
    for _ in range(6):
        msg,count=render(n)
        if abs(count-target)<=1: break
        n+=target-count
    return dict(text=msg,expected_tokens=count,seed=seed)
with args.out.open('w') as f:
    for index in range(2600):
        obj=make(884121+index,2048 if index>=2300 else 256)
        f.write(json.dumps(obj)+'\n')
