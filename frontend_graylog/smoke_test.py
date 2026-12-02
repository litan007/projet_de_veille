import os, sys
# Smoke test for new Graylog UI (post-login). Login page must remain unchanged.
os.environ.setdefault("USE_SAMPLE_DATA", "true")
for k in ["GRAYLOG_BASE_URL","GRAYLOG_TOKEN","GRAYLOG_USERNAME","GRAYLOG_PASSWORD"]:
    os.environ.pop(k, None)
from app import app

def ok(cond, name):
    print(("OK" if cond else "FAIL"), name)
    return 0 if cond else 1

def main():
    app.config["TESTING"] = True
    fails = 0
    with app.test_client() as c:
        # Auth / login unchanged
        r = c.get("/login")
        fails += ok(r.status_code == 200 and b"Connexion" in r.data, "Login page")
        r = c.post("/login", data={"username":"bad","password":"bad"}, follow_redirects=False)
        fails += ok(r.status_code == 200, "Invalid login rejected")
        r = c.post("/login", data={"username":"admin","password":"demo1234"}, follow_redirects=False)
        fails += ok(r.status_code in (302,303) and r.headers.get("Location","").endswith("/"), "Login redirects to Overview")

        # Protected pages
        for p in ["/","/search","/streams","/alerts","/dashboards","/system/inputs","/system/nodes","/system/outputs"]:
            r = c.get(p)
            fails += ok(r.status_code == 200, f"GET {p}")

        # APIs
        for p in ["/api/overview","/api/search","/api/streams","/api/alerts","/api/dashboards","/api/inputs","/api/nodes","/api/outputs"]:
            r = c.get(p)
            fails += ok(r.status_code == 200 and r.is_json, f"GET {p}")

        r = c.get("/logout", follow_redirects=False)
        fails += ok(r.status_code in (302,303), "Logout")
        r = c.get("/", follow_redirects=False)
        fails += ok(r.status_code in (302,303) and "/login" in r.headers.get("Location",""), "Protected after logout")

    print(f"\nResult: {20-fails}/20 passed")
    return 1 if fails else 0

if __name__ == "__main__":
    raise SystemExit(main())
