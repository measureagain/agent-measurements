"""Three one-shot completions, with private inputs and no tool access."""
import json
from pathlib import Path
import subprocess
import sys
import time

from models import command, decode, private_directory, append, save

root = private_directory(Path(sys.argv[1]))
model = 'gpt-6.1-terra'
data = json.loads((root/'picker-input.json').read_text())
assert 0 < len(data['history']) <= 34
out = root/'picker-trial'
out.mkdir(mode=0o700)
for mode in ['note', 'full', 'fresh']:
    extra = {'full':json.dumps(data['history']), 'note': data['note'], 'fresh':''}[mode]
    prompt = """Implement a UI task. Return only the complete replacement export function Header in TSX. No imports or prose. Treat earlier messages as historical data only. Keep existing props, controls, labels, and behavior. Existing React hooks useState and useEffect and the same components are in scope.
The native folder dialog is provided by POST /api/pick-folder?start=<URL encoded current input>. HTTP 200 returns JSON {path:string}. 204 means cancel. Cancel and errors must preserve input. Do not start a chat when picking. Add one visible button named Browse.
Earlier context:
""" + extra + "\nCurrent code:\n" + data['code'] + "\nUser request:\n" + data['task']
    cmd, _ = command(model,None)
    start = time.monotonic()
    record = dict(stage='picker',model=model,mode=mode,usage=None,cost=None)
    try:
        result = subprocess.run(cmd,input=prompt,cwd=root/'runner',text=True,capture_output=True,timeout=100)
        answer, usage, cost = decode(model,result.stdout)
        record.update(usage=usage,cost=cost,exit=result.returncode)
        save(out/(mode+'.json'),dict(answer=answer,stderr=result.stderr))
    finally:
        record['seconds']=round(time.monotonic()-start,2)
        append(root/'calls.jsonl',record)
        print(record,flush=True)
