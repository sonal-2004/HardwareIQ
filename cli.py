from assistant import chat
import json
history=[]
while True:
    try: q=input('You: ').strip()
    except (EOFError,KeyboardInterrupt): break
    if q.lower() in ('exit','quit'): break
    if not q: continue
    try:
        r=chat(q,history); print(r['answer']); print(json.dumps(r['evidence'],indent=2)); history=(history+[{'role':'user','content':q},{'role':'assistant','content':r['answer']}])[-8:]
    except Exception: print('Local AI unavailable. Check Ollama.')
