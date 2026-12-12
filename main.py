from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
from assistant import chat
from hardware import execute, COMMANDS, WSL
app=FastAPI(title='HardwareIQ')
class Turn(BaseModel):
    role: Literal['user','assistant']
    content: str=Field(max_length=4000)
class Question(BaseModel):
    question: str=Field(min_length=1,max_length=2000)
    history: list[Turn]=Field(default_factory=list,max_length=8)
@app.middleware('http')
async def local_only(request:Request,call_next):
    from fastapi.responses import JSONResponse
    if request.headers.get('host','').split(':')[0] not in ('localhost','127.0.0.1') or request.headers.get('origin','') not in ('','http://localhost:8000','http://127.0.0.1:8000'):
        return JSONResponse({'detail':'Local origin only'},status_code=403)
    return await call_next(request)
@app.post('/api/chat')
def ask(q:Question):
    try: return chat(q.question,[t.model_dump() for t in q.history])
    except Exception: raise HTTPException(503,'Local AI unavailable or returned invalid data. Check Ollama and model installation.')
@app.get('/api/report')
def report(): return {'wsl':WSL,'results':[execute(n,{}) for n in COMMANDS]}
app.mount('/',StaticFiles(directory=Path(__file__).parent/'frontend',html=True),name='frontend')
