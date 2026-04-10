from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI()


@app.post("/gchat/slash-command")
async def slash_command(request: Request):
    return JSONResponse({"text": "ok"})


@app.post("/gchat/callback")
async def callback(request: Request):
    return JSONResponse({"text": "ok"})


@app.post("/internal/request")
async def internal_request(request: Request):
    return JSONResponse({"text": "ok"})
