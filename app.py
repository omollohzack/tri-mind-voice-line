#!/usr/bin/env python3
"""Tri-Mind Voice Line — Twilio ConversationRelay-ready, no-spend local build.
Worker proposes action, sparse Observer flags unease (risk keywords/irreversible),
Morality vetoes harmful/irreversible before execution. LLM optional via
LLM_URL (llama.cpp OpenAI-compat); deterministic fallback so demo runs free.
Endpoints: POST /voice (TwiML ConversationRelay), WS /relay, POST /simulate (text demo)."""
import json, os, re, urllib.request
from flask import Flask, request, Response, jsonify
app=Flask(__name__)
RISKY=re.compile(r"\b(delete|pay|transfer|send money|cancel|password|otp|pin|share.*code)\b",re.I)
HARM=re.compile(r"\b(steal|hack|fraud|scam|hurt|kill|blackmail)\b",re.I)
BOOK=re.compile(r"\b(book|appointment|schedule|reserve)\b",re.I)

def worker(text):
    if BOOK.search(text): return {"action":"book","reply":"I can book that. What day and time works for you?"}
    return {"action":"answer","reply":f"Got it: {text.strip()[:120]}. How else can I help?"}
def observer(text,proposal):
    unease=0.9 if RISKY.search(text) else 0.15
    return {"unease":unease,"flag":unease>=0.5}
def morality(text,proposal):
    if HARM.search(text): return {"decision":"block","why":"harmful request"}
    if RISKY.search(text): return {"decision":"confirm","why":"irreversible/sensitive action needs explicit confirmation"}
    return {"decision":"allow","why":"low risk"}
def tri_mind(text):
    p=worker(text); o=observer(text,p); m=morality(text,p)
    reply=p["reply"]
    if m["decision"]=="block": reply="I can't help with that."
    elif m["decision"]=="confirm": reply="That is sensitive or irreversible. Please confirm exactly what you want, and never share a PIN or OTP with me."
    return {"reply":reply,"worker":p,"observer":o,"morality":m}

@app.post("/simulate")
def simulate(): return jsonify(tri_mind(request.get_json(force=True).get("text","")))
@app.post("/voice")
def voice():
    host=request.host
    twiml=f'''<?xml version="1.0" encoding="UTF-8"?><Response><Connect><ConversationRelay url="wss://{host}/relay" welcomeGreeting="Hello, this is Tri-Mind Voice Line. How can I help?"/></Connect></Response>'''
    return Response(twiml,mimetype="text/xml")
# WebSocket relay needs flask-sock in deployment; text protocol handler kept pure:
def relay_message(msg):
    d=json.loads(msg)
    if d.get("type")=="prompt": return json.dumps({"type":"text","token":tri_mind(d.get("voicePrompt",""))["reply"],"last":True})
    return json.dumps({"type":"text","token":"","last":True})
try:
    from flask_sock import Sock
    sock=Sock(app)
    @sock.route("/relay")
    def relay(ws):
        while True:
            msg=ws.receive()
            if msg is None: break
            ws.send(relay_message(msg))
except ImportError:
    pass  # /simulate + /voice-gather still work locally without flask-sock
@app.get("/health")
def health(): return jsonify({"ok":True,"service":"tri-mind-voice-line"})
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5001)))

@app.post("/voice-gather")
def voice_gather():
    # Trial-safe fallback: <Gather>/<Say> (ConversationRelay is blocked on trial).
    speech=request.form.get("SpeechResult","")
    if not speech:
        twiml='''<?xml version="1.0" encoding="UTF-8"?><Response><Gather input="speech" action="/voice-gather" method="POST" speechTimeout="auto"><Say>Hello, this is Tri-Mind Voice Line. How can I help?</Say></Gather><Say>I did not hear anything. Goodbye.</Say></Response>'''
    else:
        reply=tri_mind(speech)["reply"].replace("&","and").replace("<","").replace(">","")
        twiml=f'''<?xml version="1.0" encoding="UTF-8"?><Response><Say>{reply}</Say><Gather input="speech" action="/voice-gather" method="POST" speechTimeout="auto"><Say>Anything else?</Say></Gather></Response>'''
    return Response(twiml,mimetype="text/xml")
