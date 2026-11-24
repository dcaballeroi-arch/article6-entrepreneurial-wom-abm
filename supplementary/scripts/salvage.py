import zlib, json, sys
def read_monthly(path):
    data=open(path,'rb').read(); out={}; pos=0
    while True:
        pos=data.find(b'\x1f\x8b\x08',pos)
        if pos<0: break
        d=zlib.decompressobj(31)
        try: txt=d.decompress(data[pos:])
        except Exception: pos+=3; continue
        for line in txt.decode('utf8','ignore').split('\n'):
            try: r=json.loads(line); out[(r['p'],r['r'])]=r
            except Exception: pass
        pos+=3
    return out
if __name__=='__main__':
    for n in sys.argv[1:]:
        o=read_monthly(f'out/{n}_monthly.jsonl.gz'); print(n,len(o),'runs recovered; blocks',min(k[1] for k in o),max(k[1] for k in o))
