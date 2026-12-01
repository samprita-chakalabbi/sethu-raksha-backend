"""End-to-end API smoke test. Start the backend first, then: python smoke_test.py"""
import requests, json
B="http://localhost:8000/api"
def j(r): 
    try: return r.json()
    except Exception: return r.text
r=requests.post(B+"/auth/login",json={"email":"admin@setu-raksha.demo","password":"Admin@123"}); print("login",r.status_code)
H={"Authorization":"Bearer "+r.json()["access_token"]}
print("bad login",requests.post(B+"/auth/login",json={"email":"x@y.z","password":"no"}).status_code, "noauth",requests.get(B+"/transactions").status_code)
print("me",j(requests.get(B+"/auth/me",headers=H)))
s=j(requests.get(B+"/dashboard/stats",headers=H)); print("stats",{k:s[k] for k in ["total_transactions","safe_transactions","suspicious_transactions","critical_alerts","amount_under_review","detection_rate"]}, s["detection"])
a=j(requests.get(B+"/dashboard/activity",headers=H)); print("activity",len(a["recent_suspicious"]),len(a["timeline"]),len(a["feed"]))
t=j(requests.get(B+"/transactions?sort_by=risk_score&page_size=3",headers=H)); print("txns",t["total"],[ (x["txn_id"],x["risk_score"]) for x in t["items"]])
d=requests.get(B+"/transactions/"+t["items"][0]["txn_id"],headers=H); print("detail",d.status_code,len(j(d)["explanation"]["factors"]))
print("404",requests.get(B+"/transactions/NOPE",headers=H).status_code)
acc=j(requests.get(B+"/fraud/accounts?limit=3",headers=H))["items"]; print("accounts",acc[0]["account_id"])
body={"sender_id":acc[0]["account_id"],"receiver_id":acc[1]["account_id"],"amount":4000,"location":acc[0]["home_city"],"device_id":acc[0]["known_devices"][0],"sim_status":"NORMAL"}
r=j(requests.post(B+"/fraud/analyze",headers=H,json={**body,"persist":False})); print("genuine",r["risk_score"],r["category"],r["action"])
r=j(requests.post(B+"/fraud/analyze",headers=H,json={**body,"amount":90000,"device_id":"DEV-X","sim_status":"RECENT_SWAP","pin_reset_recent":True,"new_payee":True,"persist":False})); print("attack",r["risk_score"],r["rule_score"],r["ml_score"],r["category"],r["action"])
print("bad input",requests.post(B+"/fraud/analyze",headers=H,json={**body,"amount":-5}).json())
print("unknown acct",requests.post(B+"/fraud/analyze",headers=H,json={**body,"sender_id":"AC-ZZZZZZ"}).status_code)
r=j(requests.post(B+"/simulation/sim-swap",headers=H)); print("SIM",r["risk_score"],r["category"],r["action"],r["alert_id"],r["case_id"],len(r["steps"]))
r=j(requests.post(B+"/simulation/mule-network",headers=H)); print("MULE",r.get("network_id"),r.get("risk_score"),r.get("alert_id"),r.get("case_id"),len(r["steps"]))
g=j(requests.get(B+"/network/graph",headers=H)); print("graph",len(g["nodes"]),len(g["edges"]),g["stats"],len(g["networks"]))
g2=j(requests.get(B+"/network/graph?include_genuine=true",headers=H)); print("graph+genuine",len(g2["nodes"]))
print("acct detail",requests.get(B+"/network/accounts/"+g["nodes"][0]["id"],headers=H).status_code)
c=j(requests.get(B+"/cases",headers=H)); print("cases",c["total"],c["counts"])
cid=c["items"][0]["case_id"]
print("note",requests.post(B+f"/cases/{cid}/notes",headers=H,json={"text":"Contacted customer"}).status_code)
print("close w/o decision",requests.put(B+f"/cases/{cid}",headers=H,json={"status":"Closed"}).status_code if not c["items"][0]["decision"] else "has decision")
print("update",requests.put(B+f"/cases/{cid}",headers=H,json={"status":"Under Review","decision":"Needs more information"}).json()["status"])
print("open case",requests.post(B+"/cases",headers=H,json={"transaction_id":t["items"][0]["txn_id"]}).status_code)
print("alerts",j(requests.get(B+"/fraud/alerts?limit=2",headers=H))["total"])
an=j(requests.get(B+"/analytics/overview",headers=H)); print("analytics",an["fraud_trends"],an["top_reasons"][:3],an["mule_stats"])
print("riskdist",j(requests.get(B+"/analytics/risk-distribution",headers=H))["categories"])
an=requests.post(B+"/auth/login",json={"email":"analyst@setu-raksha.demo","password":"Analyst@123"}).json()["access_token"]
print("analyst reset",requests.post(B+"/simulation/reset",headers={"Authorization":"Bearer "+an}).status_code)
print("reset",j(requests.post(B+"/simulation/reset",headers=H)))
s=j(requests.get(B+"/dashboard/stats",headers=H)); print("after reset total",s["total_transactions"])
print("audit",len(j(requests.get(B+"/audit-logs",headers=H))["items"]))
