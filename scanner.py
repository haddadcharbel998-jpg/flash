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
TOKENS={"WETH":WETH,"WBTC":"2f2a2543b76a4166549f7aab2e75bef0aefc5b0f","USDT":"fd086bc7cd5c481dcc9c85ebe478a1c0b69fcbb9"}
C="0xc873fEcbd354f5A56E00E710B90EF4201db2448d"
def camelot(a,b,n,block):
    r=call(C,"d06ca61f"+"".join(map(word,[n,64,2,a,b])),block)
    return int(r[192:256],16)
def scan(w):
    block=rpc("eth_blockNumber",[])
    venues={"uni100":lambda a,b,n:uni(a,b,n,100,block),"uni500":lambda a,b,n:uni(a,b,n,500,block),"uni3000":lambda a,b,n:uni(a,b,n,3000,block),"sushi":lambda a,b,n:sushi(a,b,n,block),"camelot":lambda a,b,n:camelot(a,b,n,block)}
    for symbol,token in TOKENS.items():
        for n in [100,500,1000,5000,10000,50000,100000]:
            a=n*10**6
            for buy,bq in venues.items():
                try: mid=bq(USDC,token,a)
                except Exception as e:
                    w.writerow([int(block,16),symbol,n,buy,"","","","BUY_ERROR "+str(e)]);continue
                for sell,sq in venues.items():
                    if buy==sell: continue
                    try:
                        out=sq(token,USDC,mid)
                        w.writerow([int(block,16),symbol,n,buy,sell,out/1e6,(out-a)/1e6-n*.0005,"QUOTE_ONLY"])
                    except Exception as e: w.writerow([int(block,16),symbol,n,buy,sell,"","","SELL_ERROR "+str(e)])
if __name__=="__main__":
    with open("quotes.csv","w",newline="") as f:
        w=csv.writer(f);w.writerow(["block","token","loan_usdc","buy","sell","returned_usdc","after_assumed_loan_fee_before_gas","status"]);scan(w)
    with open("quotes.csv") as f:
        rows=[r for r in csv.DictReader(f) if r["status"]=="QUOTE_ONLY"]
    print("VALID",len(rows),"POSITIVE",sum(float(r["after_assumed_loan_fee_before_gas"])>0 for r in rows))
    if not rows: raise SystemExit("No valid quotes")
