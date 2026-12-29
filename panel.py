"""LOGO 360 — seçili firma ve dönemler için bilgisayara özel, salt okunur rapor ekranı."""
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import secrets
import re
from urllib.parse import urlsplit,parse_qs
import webbrowser

from documents import documents, detail
from lot_audit import Audit


def serve(fetch,firm,period,beg,finish,extra=(),pairs=()):
    root=Path(__file__).resolve().parent
    style=(root/"index.html").read_text("utf8").split("<style>",1)[1].split("</style>",1)[0]
    path="/"+secrets.token_urlsafe(28)+"/"
    home=f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>LOGO 360 · Yerel panel</title><style>{style}</style><link rel="stylesheet" href="audit.css"></head>
    <body><main><header><small>LOGO 360 · v1.7.0</small><h1>Fişler ve hesaplar</h1>
    <p>Yerel SQL bağlantısı · Yalnız okuma</p></header>
    <section data-local-audit></section>
    <section id="docs" data-live="1" data-api="{path}api"></section>
    <footer>Bu paneli kapatmak için komut penceresinde Ctrl+C tuşlarına basın.</footer>
    </main><script src="xlsx.js"></script><script src="audit.js"></script><script src="documents.js"></script></body></html>"""
    assets={name:(root/name).read_bytes() for name in ("xlsx.js","documents.js")}
    assets.update({name:(root/"docs"/name).read_bytes() for name in ("audit.js","audit.css")})
    period_info=[dict(firm=firm,period=period,name="Yerel bağlantı",beg=beg,finish=finish),*extra]
    for r in period_info:
        scope=(r["firm"],r["period"])
        r["peers"]=[k for pair in pairs if scope in pair for k in pair if k!=scope]
    allowed={f'{r["firm"]}/{r["period"]}':(r["firm"],r["period"]) for r in period_info}

    audit=Audit(fetch,period_info)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def send(self,value,code=200,content="application/json; charset=utf-8"):
            data=value if isinstance(value,bytes) else json.dumps(value,allow_nan=False).encode()
            self.send_response(code)
            self.send_header("Content-Type",content)
            self.send_header("Content-Length",str(len(data)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Security-Policy",
                "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            url=urlsplit(self.path)
            if self.headers.get("Host")!=host or not url.path.startswith(path):
                return self.send({},404)
            key=url.path[len(path):]
            if not key:
                return self.send(home.encode(),content="text/html; charset=utf-8")
            if key=="audit":
                return self.send(audit.read(parse_qs(url.query).get("stamp",[""])[0]))
            if key=="audit.css":
                return self.send(assets[key],content="text/css; charset=utf-8")
            if key in assets:
                return self.send(assets[key],content="text/javascript; charset=utf-8")
            if key=="api":
                return self.send(period_info)
            prefix,sep,parts=key.partition("/")
            parts=parts.split("/")
            scope="/".join(parts[:2])
            if prefix!="api" or not sep or scope not in allowed:
                return self.send({},404)
            firm,period=allowed[scope]
            parts=parts[2:]
            q=parse_qs(url.query)
            def arg(k,default=""):
                return q.get(k,[default])[0]
            try:
                first,last=arg("first"),arg("last")
                date.fromisoformat(first)
                date.fromisoformat(last)
                if len(parts)==1:
                    result=documents(fetch,firm,period,parts[0],first,last,int(arg("page","1")),
                        arg("search").strip(),arg("status"),arg("field","no"),summary=True,wh=int(arg("wh","-1")))
                elif len(parts)==3 and parts[1]=="detail":
                    result=detail(fetch,firm,period,parts[0],int(parts[2]),first,last,int(arg("movement","1")),
                                  int(arg("wh","-1")),int(arg("lot","0")),periods=period_info)
                else:
                    return self.send({},404)
                self.send(result)
            except (ConnectionError,BrokenPipeError):
                return
            except ValueError as exc:
                self.send({"detail":str(exc)},400)
            except Exception:
                self.send({"detail":"Sorgu tamamlanamadı. ODBC, okuma izinleri ve tablo sürümünü kontrol edin."},503)

    class LocalServer(HTTPServer):
        def get_request(self):
            conn,addr=super().get_request()
            conn.settimeout(5)
            return conn,addr

    with LocalServer(("127.0.0.1",0),Handler) as server:
        host="127.0.0.1:"+str(server.server_port)
        url="http://"+host+path
        print("LOGO 360 · Yerel adresi paylaşmayın. Durdurmak için Ctrl+C.",flush=True)
        print(url,flush=True)
        webbrowser.open(url)
        audit.start()
        try:
            server.serve_forever()
        finally:
            audit.stop.set()


def main():
    import pyodbc
    from devir import number
    dsn=input("Salt okunur Windows ODBC DSN adı: ").strip()
    if not dsn or any(x in dsn for x in ";{}\r\n"):
        raise ValueError("DSN adını kontrol edin.")
    firm=number("Firma no: ",999)
    period=number("Dönem no: ",99)

    def fetch(sql,params):
        if (not sql.lstrip().upper().startswith(("SELECT ", "WITH SUMS AS (", "WITH LEDGER AS ("))
                or re.search(r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|INTO)\b",sql,re.I)):
            raise ValueError("Sadece okuma sorguları çalıştırılabilir.")
        cn=pyodbc.connect(f"DSN={dsn};Trusted_Connection=yes;ApplicationIntent=ReadOnly;",
                          autocommit=True,readonly=True,timeout=15)
        try:
            cn.timeout=90
            cur=cn.cursor()
            cur.execute(sql,params)
            cols=[c[0] for c in cur.description]
            return [dict(zip(cols,row)) for row in cur]
        finally:
            cn.close()

    row=fetch("""SELECT CONVERT(varchar(10),BEGDATE,23) beg,CONVERT(varchar(10),ENDDATE,23) finish
                 FROM L_CAPIPERIOD WHERE FIRMNR=? AND NR=?""",(firm,period))
    if not row:
        raise ValueError("Firma ve dönem eşleşmedi.")
    choice=input("Ek firma/dönem (1/2,2/1 · devir çifti 1/1>2/1 · tümü * · yalnız ilk dönem için Enter): ").strip()
    extra=[]
    pairs=[]
    if choice:
        catalog=fetch("""SELECT FIRMNR firm,NR period,CONVERT(varchar(10),BEGDATE,23) beg,
                         CONVERT(varchar(10),ENDDATE,23) finish FROM L_CAPIPERIOD
                         WHERE FIRMNR BETWEEN 1 AND 999 AND NR BETWEEN 1 AND 99 ORDER BY FIRMNR,NR""",())
        available={(r["firm"],r["period"]):r for r in catalog}
        if choice=="*":
            keys=set(available)
        else:
            keys=set()
            for part in choice.split(","):
                if not re.fullmatch(r"[0-9]{1,3}/[0-9]{1,2}(>[0-9]{1,3}/[0-9]{1,2})?",part.strip()):
                    raise ValueError("Ek firma/dönem biçimini kontrol edin.")
                pair=[tuple(map(int,v.split("/"))) for v in part.strip().split(">")]
                keys.update(pair)
                if len(pair)==2:
                    pairs.append(pair)
            if not keys.issubset(available):
                raise ValueError("Ek firma/dönem bulunamadı.")
        extra=[dict(available[k],name="Yerel bağlantı") for k in sorted(keys-{(firm,period)})]
    serve(fetch,firm,period,row[0]["beg"],row[0]["finish"],extra,pairs)


if __name__=="__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except ImportError:
        raise SystemExit("Önce python -m pip install pyodbc çalıştırın.")
    except ValueError as exc:
        raise SystemExit(str(exc))
    except Exception:
        raise SystemExit("Yerel panel açılamadı. DSN ve bağlantı izinlerini kontrol edin.")
