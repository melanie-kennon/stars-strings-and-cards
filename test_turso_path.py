"""Turso-path test. Run with: python3 test_turso_path.py

Points TURSO_DATABASE_URL at a throwaway local file and runs the shop
through the real libsql client: register (with a duplicate), order,
pay page, review, admin. Never touches the live database. Skips
cleanly where libsql is not installed (for example Python 3.15).
"""
import os, sys
try:
    import libsql  # noqa: F401
except ImportError:
    print("libsql not installed here; Turso path test skipped.")
    raise SystemExit(0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
F = "/tmp/test_turso_path_stars.db"
if os.path.exists(F): os.remove(F)
os.environ["TURSO_DATABASE_URL"] = F
os.environ["TURSO_AUTH_TOKEN"] = "test-token"
os.environ["ADMIN_PASSWORD"] = "owner-test-password"
os.environ.pop("ALLOW_DEMO_LOGINS", None)
import db as dbmod, app as appmod
appmod.app.config["TESTING"] = True
c = appmod.app.test_client(); n = 0
def check(name, ok):
    global n; assert ok, name; n += 1; print("ok -", name)
check("on Turso", dbmod.using_turso())
check("home", c.get("/").status_code == 200)
r = c.post("/register", data={"name":"T","email":"T@Person.com","password":"newpass123"}, follow_redirects=True)
check("register", b"Signed up" in r.data)
r = c.post("/register", data={"name":"T2","email":"t@person.com","password":"newpass123"}, follow_redirects=True)
check("duplicate blocked on Turso", b"already signed up" in r.data)
r = c.post("/login", data={"email":"t@person.com","password":"newpass123"}, follow_redirects=True)
check("login", b"Hi, T" in r.data)
r = c.post("/order/pendulum-3", data={"name":"T","email":"t@person.com","questions_text":"Q?","word_doc":"yes"}, follow_redirects=True)
check("order+pay lastrowid, $22", r.status_code==200 and b"Total: $22" in r.data and b"qr-pay.png" in r.data)
check("my orders", b"Pendulum" in c.get("/my-orders").data)
c.post("/reviews", data={"name":"T","stars":"5","words":"Lovely"}, follow_redirects=True)
r = c.post("/login", data={"email":"admin@starsstringsandcards.com","password":"owner-test-password"}, follow_redirects=True)
check("admin from env", b"Admin" in r.data)
r = c.get("/admin"); check("admin sees order+review, no demo", b"Lovely" in r.data and b"Pendulum" in r.data)
check("status", c.post("/admin/order/1/status", data={"status":"paid"}, follow_redirects=True).status_code==200)
check("word doc", c.get("/admin/order/1/document").status_code==200)
# Re-init never wipes
with appmod.app.app_context(): appmod.init_db()
raw = libsql.connect(F)
check("raw libsql orders", raw.execute("SELECT COUNT(*) FROM orders").fetchone()[0]==1)
check("raw libsql paid", raw.execute("SELECT status FROM orders").fetchone()[0]=="paid")
check("no demo client", raw.execute("SELECT COUNT(*) FROM users WHERE email LIKE 'client@%'").fetchone()[0]==0)
raw.close()
for k in ("TURSO_DATABASE_URL","TURSO_AUTH_TOKEN","ADMIN_PASSWORD"): os.environ.pop(k,None)
check("fallback", dbmod.using_turso() is False)
os.remove(F)
print("\n%d checks passed." % n)
