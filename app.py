#!/usr/bin/env python3
"""Kairo Quant — Public Demo for Render."""
from __future__ import annotations
import json,os,sys,time,statistics
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from urllib.request import Request,urlopen
from flask import Flask,Response,jsonify,request

app=Flask(__name__)
FAPI="https://fapi.binance.com"
_C:dict[str,dict]={}
_ON:dict[str,float]={}
DD=Path(__file__).resolve().parent

def _f(v,d=0.0):
    try:return float(v)
    except:return d
def _fe(u):
    try:
        with urlopen(Request(u,headers={"User-Agent":"kq/1.0"}),timeout=8) as r:return json.loads(r.read().decode())
    except:return None
def _ca(k,fn,t=30):
    n=time.time();e=_C.get(k)
    if e and(n-e["t"])<t:return e["d"]
    d=fn();_C[k]={"t":n,"d":d};return d
def _ema(v,p):
    if not v:return[]
    a=2/(p+1);r=[v[0]]
    for x in v[1:]:r.append(x*a+r[-1]*(1-a))
    return r

def get_market():
    r=[]
    try:
        tk=_fe(f"{FAPI}/fapi/v1/ticker/24hr")
        if not tk:return{"coins":r}
        tm={t["symbol"]:t for t in tk if isinstance(t,dict)}
        for s in["BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT","DOGEUSDT"]:
            t=tm.get(s,{});r.append({"symbol":s,"price":_f(t.get("lastPrice")),"change_pct":_f(t.get("priceChangePercent"))})
    except:pass
    return{"coins":r,"ts":datetime.now(timezone.utc).isoformat()}

def scan_e1s():
    tk=_fe(f"{FAPI}/fapi/v1/ticker/24hr")
    if not tk:return[]
    us=sorted([t for t in tk if str(t.get("symbol","")).endswith("USDT") and _f(t.get("quoteVolume"))>10e6],key=lambda x:_f(x.get("quoteVolume")),reverse=True)[:25]
    cd=[]
    for t in us:
        sym=t["symbol"]
        try:
            kl=_fe(f"{FAPI}/fapi/v1/klines?symbol={sym}&interval=5m&limit=150")
            if not kl:continue
            rw=[k for k in kl if isinstance(k,list) and len(k)>=6]
            c=[_f(k[4]) for k in rw];h=[_f(k[2]) for k in rw];l=[_f(k[3]) for k in rw];v=[_f(k[5]) for k in rw]
            if len(c)<60:continue
            p=c[-1];sc=[];ws={"5m":5,"15m":15,"30m":30,"1h":60}
            for _,w in ws.items():
                if len(c)<=w:continue
                rt=(p-c[-(w+1)])/c[-(w+1)] if c[-(w+1)] else 0
                ef=_ema(c[-max(w*2,8):],max(3,w//3))[-1];es=_ema(c[-max(w*3,12):],max(5,w//2))[-1]
                sl=1 if ef>es else(-1 if ef<es else 0)
                vn=statistics.fmean(v[-max(5,min(w,len(v))):]);va=statistics.fmean(v[-max(20,min(w*2,len(v))):])
                sc.append(rt*100+0.5*sl+((vn/va if va else 1)-1)*0.8)
            bi=statistics.fmean(sc) if sc else 0;be=sum(1 for x in sc if x<-0.2)
            if bi>=-0.35 or be<3:continue
            adx_v=0.0
            if len(c)>=16:
                pd2,md2,tr2=[],[],[]
                for i in range(1,len(c)):
                    u2,d2=h[i]-h[i-1],l[i-1]-l[i]
                    pd2.append(u2 if u2>d2 and u2>0 else 0);md2.append(d2 if d2>u2 and d2>0 else 0)
                    tr2.append(max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1])))
                at=_ema(tr2,14);pm=_ema(pd2,14);mm=_ema(md2,14);dx=[]
                for t2,p2,m2 in zip(at,pm,mm):
                    if t2<=0:dx.append(0);continue
                    pi,mi=100*p2/t2,100*m2/t2;dn=pi+mi;dx.append(0 if dn<=0 else 100*abs(pi-mi)/dn)
                ad=_ema(dx,14);adx_v=ad[-1] if ad else 0
            if adx_v<25:continue
            l20=c[-20:];rh=max(l20);rl=min(l20);mn=statistics.fmean(l20);sd=statistics.pstdev(l20) if len(l20)>1 else 0
            z=(p-mn)/sd if sd else 0;bs=abs(bi)*8+max(0,-z)*1.2
            if adx_v>35:bs+=1.5
            ef2=_ema(c[-30:],8)[-1];st="REVIEW_NOW" if p<rl*1.001 else("READY" if p<ef2 else "WATCH")
            rp=(max(l20)-min(l20))/mn if mn else 0;sb=min(max(rp*0.22,0.0075),0.024)
            stop=max(rh,_ema(c[-60:],21)[-1])*(1+sb);risk=abs(stop-p);tp1=p-risk*0.85;tp2=p-risk*1.6
            rr=(p-tp2)/risk if risk>0 else 0
            if rr<1:continue
            chg=_f(t.get("priceChangePercent"))
            cd.append({"symbol":sym,"side":"SHORT","state":st,"score":round(bs,1),"price":p,"stop":round(stop,6),"stop_pct":round((stop-p)/p*100,2),"tp1":round(tp1,6),"rr":round(rr,1),"adx":round(adx_v,0),"atr_pct":round(0,2),"rsi":round(_f(0),0),"macd":"bearish","change_pct":round(chg,2),"vol_m":round(_f(t.get("quoteVolume"))/1e6,0)})
        except:continue
    return sorted(cd,key=lambda c:({"REVIEW_NOW":0,"READY":1,"WATCH":2}.get(c["state"],9),-c["score"]))[:10]

@app.after_request
def cors(r):r.headers["Access-Control-Allow-Origin"]="*";return r

@app.route("/api/market")
def api_m():return jsonify(_ca("m",get_market,15))
@app.route("/api/scanner/e1s")
def api_e1s():return jsonify({"candidates":_ca("e1s",scan_e1s,60),"strategy":"E1-S"})
@app.route("/api/online/heartbeat",methods=["POST"])
def api_hb():
    n=time.time()
    for k in[k for k,v in _ON.items() if n-v>90]:del _ON[k]
    s=str((request.get_json(silent=True)or{}).get("sid",request.remote_addr or"a"))[:64];_ON[s]=n
    return jsonify({"online":len(_ON)})
@app.route("/api/online/count")
def api_oc():
    n=time.time()
    for k in[k for k,v in _ON.items() if n-v>90]:del _ON[k]
    return jsonify({"online":len(_ON)})
@app.route("/api/ai/pulse")
def api_pulse():
    mk=_ca("m",get_market,15);coins=mk.get("coins",[]) if isinstance(mk,dict) else[]
    btc=next((c for c in coins if c.get("symbol")=="BTCUSDT"),{});eth=next((c for c in coins if c.get("symbol")=="ETHUSDT"),{})
    bc,ec=_f(btc.get("change_pct")),_f(eth.get("change_pct"))
    if bc>2 and ec>2:rg,rc,re,bi,co="STRONG BULL","#10b981","🟢","LONG",min(95,70+abs(bc)*3)
    elif bc<-2 and ec<-2:rg,rc,re,bi,co="STRONG BEAR","#ef4444","🔴","SHORT",min(95,70+abs(bc)*3)
    elif bc>0.5:rg,rc,re,bi,co="MILD BULL","#06b6d4","🔵","LONG LEAN",55+abs(bc)*5
    elif bc<-0.5:rg,rc,re,bi,co="MILD BEAR","#f59e0b","🟡","SHORT LEAN",55+abs(bc)*5
    else:rg,rc,re,bi,co="CHOPPY","#6b7280","⚪","NEUTRAL",35
    return jsonify({"regime":rg,"regime_color":rc,"regime_emoji":re,"bias":bi,"confidence":round(co,1),"btc":{"price":_f(btc.get("price")),"change":bc},"eth":{"price":_f(eth.get("price")),"change":ec},"timestamp":datetime.now(timezone.utc).strftime("%H:%M:%S UTC")})
@app.route("/api/health")
def api_h():return jsonify({"status":"ok","product":"Kairo Quant","online":len(_ON)})
@app.route("/")
def idx():
    hp=DD/"index.html"
    if hp.exists():return Response(hp.read_text("utf-8"),content_type="text/html; charset=utf-8")
    return Response("<h1>Kairo Quant — AI Trading Intelligence</h1><p><a href='/pulse'>AI Pulse</a></p>",content_type="text/html")
@app.route("/pulse")
def pulse():
    hp=DD/"pulse.html"
    if hp.exists():return Response(hp.read_text("utf-8"),content_type="text/html; charset=utf-8")
    return Response("<h1>AI Pulse</h1>",content_type="text/html")
@app.route("/manifest.json")
def mf():return Response(json.dumps({"name":"Kairo Quant","short_name":"KQ","start_url":"/","display":"standalone","background_color":"#050810","theme_color":"#10b981"}),content_type="application/json")

if __name__=="__main__":
    port=int(os.environ.get("PORT",5580))
    app.run(host="0.0.0.0",port=port)
