import json, time, requests
s=requests.Session(); out={}
for cat in (48,161):
    arts=[]; page=1
    while True:
        for k in range(5):
            try:
                d=s.get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query",
                        params={"type":1,"catalogId":cat,"pageNo":page,"pageSize":50},timeout=30).json(); break
            except Exception: time.sleep(3)
        cs=(d.get("data") or {}).get("catalogs") or []
        a=cs[0]["articles"] if cs else []
        if not a: break
        arts+= [{"t":x["releaseDate"],"title":x["title"],"code":x.get("code")} for x in a]
        page+=1; time.sleep(0.4)
    out[cat]=arts; print(cat,len(arts),flush=True)
json.dump(out,open('/tmp/claude-0/ann/articles.json','w'),ensure_ascii=False)
