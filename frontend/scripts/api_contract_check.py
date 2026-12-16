"""Runs the exact request bodies the KobIQ frontend sends against a LOCAL backend (EMAIL_BACKEND=console)
and prints each status. Not a unit test: it needs the backend, Postgres and Redis running.
  KOBIQ_API=http://localhost:8000/api/v1 KOBIQ_API_LOG=/path/to/backend.log python scripts/api_contract_check.py
Expected on a stock local setup: Bank start and payment initiate return 503 (Mono / Novac not configured);
the twin refresh job stays PENDING unless a worker is running."""
import httpx, json, re, uuid, time, sys
import os
B=os.environ.get("KOBIQ_API","http://localhost:8000/api/v1"); c=httpx.Client(base_url=B,timeout=20)
def show(label, r, keys=None):
    try: d=r.json()
    except Exception: d=r.text[:120]
    if isinstance(d,dict) and keys: d={k:d.get(k) for k in keys}
    print(f"{r.status_code:>3} {label:44} {json.dumps(d,default=str)[:230]}")
    return r
email=f"t{uuid.uuid4().hex[:8]}@example.com"; pw="Str0ng!Passw0rd#1"
show("register",c.post("/auth/register",json={"email":email,"password":pw,"first_name":"Ada","last_name":"Eze","phone_number":"+2348012345678"}))
r=show("login (unverified?)",c.post("/auth/login",json={"email":email,"password":pw}),["detail","access_token"])
if r.status_code!=200:
    log=open(os.environ.get('KOBIQ_API_LOG','/tmp/api.log')).read()
    m=re.findall(r'verify-email#token=([\w\-\.]+)',log); print("verification token found:",bool(m))
    if m: show("verify-email",c.post("/auth/verify-email",json={"token":m[-1],"password":pw}))
    r=show("login",c.post("/auth/login",json={"email":email,"password":pw}),["detail"])
tok=r.json(); H={"Authorization":"Bearer "+tok["access_token"]}
g=lambda p,**k: c.get(p,headers=H,**k); p=lambda p,j=None,h=None: c.post(p,json=j,headers={**H,**(h or {})})
show("GET /users/me",g("/users/me"),["first_name","institution","study_level","financial_aim","onboarding_completed"])
show("GET /finance/balance (empty)",g("/finance/balance"))
show("PUT balance",p("/finance/balance",{"amount":"50000","verification_status":"USER_REPORTED"}))
show("GET /finance/balance",g("/finance/balance"))
rec=show("POST record",p("/finance/records",{"kind":"expense","name":"Rent","category":"housing","amount":"20000","frequency":"monthly","start_date":"2026-12-01","verification_status":"USER_REPORTED"}))
rid=rec.json().get("id")
show("POST record income",p("/finance/records",{"kind":"income","name":"Allowance","category":"allowance","amount":"60000","frequency":"monthly","start_date":"2026-12-01","verification_status":"USER_REPORTED"}),["id","detail"])
if rid:
    show("confirm record",p(f"/finance/records/{rid}/confirm"),["id","detail"])
    show("PATCH record",c.patch(f"/finance/records/{rid}",json={"amount":"21000"},headers=H),["amount","detail"])
show("PUT preferences",c.put("/finance/preferences",json={"minimum_buffer":"5000","declared_none":["income"]},headers=H),["minimum_buffer","declared_none","detail"])
show("GET summary",g("/finance/summary"),["month","summary"])
show("GET upcoming",g("/finance/upcoming"),["items"])
show("affordability",p("/finance/affordability",{"amount":"15000"}))
show("guardian assess",p("/intelligence/guardian/assess",{"amount":"15000"}))
show("GET twin",g("/intelligence/twin"),["generated_at","uncertainty","data_quality"])
j=show("POST twin refresh",p("/intelligence/twin/refresh"))
jid=j.json().get("job_id")
for i in range(6):
    time.sleep(1.5); jr=g(f"/intelligence/twin/refresh/{jid}"); print("   job status:",jr.json().get("status"), jr.json().get("error"))
    if jr.json().get("status") not in ("PENDING","QUEUED","RUNNING"): break
show("GET forecast",g("/intelligence/twin/forecast?horizon_months=3"),["series_kind","predictions","uncertainty","missing_information"])
show("GET twin history",g("/intelligence/twin/history?limit=5"),["items","total"])
show("GET guardian assessments",g("/intelligence/guardian/assessments?limit=10"))
show("simulation run",p("/intelligence/simulation/run",{"name":"x","horizon_days":30,"changes":[{"type":"one_off_expense","name":"x","amount":"5000","date":"2026-12-20"}]}),["name","baseline","comparison","assumptions"])
show("simulations list",g("/intelligence/simulations?limit=5"),["items","total"])
pl=show("create plan",p("/savings/plans",{"name":"Laptop","target_amount":"100000","target_date":"2027-06-30","planned_amount":"10000","cadence":"monthly"}))
pid=pl.json().get("id")
if pid:
    show("contribute",p(f"/savings/plans/{pid}/contributions",{"amount":"5000"},{"Idempotency-Key":str(uuid.uuid4())}),["id","amount","detail"])
    for v in ("pause","resume","complete"): show(f"plan {v}",p(f"/savings/plans/{pid}/{v}"),["status","detail"])
show("list plans",g("/savings/plans"),["items","total"])
show("opportunities",g("/opportunities?q="),["items","total"])
show("recommendations",g("/opportunities/recommendations"),["items","total"])
show("activity",g("/activity"),["items","total"])
show("bank list",g("/bank-connections"))
show("bank start",p("/bank-connections/start",{"consent_accepted":True,"consent_version":"v1"}))
show("payments list",g("/payments"),["items","total"])
o=show("payment create (frontend body)",p("/payments",{"amount":"1500","description":"Hostel fee","order_type":"general"},{"Idempotency-Key":str(uuid.uuid4())}))
oid=o.json().get("id")
if oid: show("payment initiate",p(f"/payments/{oid}/initiate"))
show("refresh token",c.post("/auth/refresh",json={"refresh_token":tok["refresh_token"]}),["token_type","detail"])
show("logout-all",p("/auth/logout-all"))
show("me after logout-all",g("/users/me"),["detail"])
