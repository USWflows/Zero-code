import os, secrets
from pathlib import Path
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import httpx
load_dotenv()
app = FastAPI(title='ZERO CODE')
class Message(BaseModel):
    role: str
    content: str = Field(max_length=100000)
class Request(BaseModel):
    messages: list[Message] = Field(min_length=1,max_length=40)
    mode: str = 'Build'
@app.get('/')
def home(): return FileResponse(Path(__file__).with_name('index.html'))
@app.get('/api/status')
def status(): return {'configured': bool(os.getenv('MODEL_NAME') and os.getenv('ACCESS_TOKEN')), 'model':os.getenv('MODEL_NAME','Not configured')}
@app.post('/api/chat')
async def chat(req: Request, authorization: str = Header(default='')):
    token=os.getenv('ACCESS_TOKEN','')
    if not token or not secrets.compare_digest(authorization,'Bearer '+token): raise HTTPException(401,'Invalid access token')
    if any(m.role not in ('user','assistant') for m in req.messages): raise HTTPException(400,'Invalid role')
    model=os.getenv('MODEL_NAME')
    if not model: raise HTTPException(503,'Configure MODEL_NAME')
    modes={'Build':'Implement working code with file names and tests.','Debug':'Identify root causes and provide fixes.','Review':'Review correctness, security and performance.','Plan':'Produce a practical implementation plan.'}
    if req.mode not in modes: raise HTTPException(400,'Invalid mode')
    headers={'Authorization':'Bearer '+os.getenv('MODEL_API_KEY','')}
    payload={'model':model,'messages':[{'role':'system','content':'You are ZERO CODE, a software engineering assistant. '+modes[req.mode]+' Never claim to execute code or access repositories unless actually provided.'}]+[m.model_dump() for m in req.messages]}
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            r=await client.post(os.getenv('MODEL_BASE_URL','http://localhost:11434/v1').rstrip('/')+'/chat/completions',json=payload,headers=headers)
            r.raise_for_status(); return {'answer':r.json()['choices'][0]['message']['content']}
    except (httpx.HTTPError, KeyError, IndexError, ValueError): raise HTTPException(502,'Model provider failed. Check backend configuration and provider availability.')
