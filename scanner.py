import csv,json,time,urllib.request,os
RPCS=["https://arbitrum-one-rpc.publicnode.com","https://arbitrum.llamarpc.com","https://1rpc.io/arb","https://arb1.arbitrum.io/rpc"]
USDC="af88d065e77c8cc2239327c5edb3a432268e5831"
WETH="82af49447d8a07e3bd95bd0d56f35241523fbab1"
Q="0x61fFE014bA17989E743c5F6cB21bF9697530B21e"
S="0x1b02da8cb0d097eb8d57a175b88c7d8b47997506"
def rpc(method,params):
    errors=[]
    for url in RPCS:
        try:
            req=urllib.request.Request(url,json.dumps(dict(jsonrpc="2.0",id=1,method=method,params=params)).encode(),{"Content-Type":"application/json","User-Agent":"flash-research/1.0"})
            with urllib.request.urlopen(req,timeout=8) as r: data=json.load(r)
            if "error" in data: raise RuntimeError(data["error"])
            return data["result"]
        except Exception as e: errors.append(str(e))
    raise RuntimeError("; ".join(errors))
def word(x): return (hex(x)[2:] if isinstance(x,int) else x).zfill(64)
def call(to,data,block): return rpc("eth_call",[{"to":to,"data":"0x"+data},block])[2:]
def uni(a,b,n,fee,block):
    return int(call(Q,"c6a5026a"+"".join(map(word,[a,b,n,fee,0])),block)[:64],16)
def sushi(a,b,n,block):
    r=call(S,"d06ca61f"+"".join(map(word,[n,64,2,a,b])),block)
    return int(r[192:256],16)
def scan(w):
    block=rpc("eth_blockNumber",[])
    for n in [1000,10000,100000]:
        for fee in [500,3000]:
            for route in ["uni-sushi","sushi-uni"]:
                try:
                    a=n*10**6
                    out=sushi(WETH,USDC,uni(USDC,WETH,a,fee,block),block) if route=="uni-sushi" else uni(WETH,USDC,sushi(USDC,WETH,a,block),fee,block)
                    w.writerow([time.time(),int(block,16),n,fee,route,out/1e6,(out-a)/1e6-n*.0005,"QUOTE_ONLY"])
                except Exception as e: w.writerow([time.time(),int(block,16),n,fee,route,"","","ERROR "+str(e)])
if __name__=="__main__":
    with open("quotes.csv","w",newline="") as f:
        w=csv.writer(f); w.writerow(["unix_time","block","loan_usdc","uni_fee","route","returned_usdc","after_assumed_loan_fee_before_gas","status"])
        end=time.monotonic()+int(os.getenv("SCAN_SECONDS","60"))
        while time.monotonic()<end:
            try: scan(w)
            except Exception as e: w.writerow([time.time(),"","","","","","","RPC_ERROR "+str(e)])
            f.flush(); time.sleep(15)

    with open("quotes.csv") as f:
        if not any(r["status"]=="QUOTE_ONLY" for r in csv.DictReader(f)):
            raise SystemExit("No valid market quotes; scan failed")
