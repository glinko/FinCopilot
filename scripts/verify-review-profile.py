#!/usr/bin/env python3
"""Private real review-profile browser/attachment/restart probe; no credentials in logs."""
import fcntl
import argparse
import importlib.util
import json
import os
from pathlib import Path
import secrets
import subprocess
import tempfile

spec=importlib.util.spec_from_file_location("review_stack",Path(__file__).with_name("review-stack.py"))
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)


def main(financial_demo=False):
    v=R.values();R.ownership(v)
    escrow=R.BASE/"reviewer-accounts.private.json"
    if escrow.is_symlink() or escrow.stat().st_uid!=os.getuid() or escrow.stat().st_mode&0o077:
        raise ValueError("Unsafe review enrollment escrow")
    payload=json.loads(escrow.read_text())
    if financial_demo:
        fixture=R.BASE/"synthetic-financial-demo.private.json"
        if fixture.is_symlink() or fixture.stat().st_mode&0o077:
            raise ValueError("Unsafe explicit financial demo fixture")
        payload["financial_fixture"]=json.loads(fixture.read_text())
    for a in payload["accounts"]:
        if "validation_password" not in a:
            a["validation_password"]=secrets.token_urlsafe(32)
    R.private_write(escrow,json.dumps(payload))
    fixture_code='''import io,json,base64
from PIL import Image
from pypdf import PdfWriter
items=[]
for fmt,mime in [("PNG","image/png"),("JPEG","image/jpeg"),("WEBP","image/webp")]:
 b=io.BytesIO();Image.new("RGB",(2,2),"white").save(b,format=fmt)
 items.append({"mime":mime,"name":"synthetic."+fmt.lower(),"data":base64.b64encode(b.getvalue()).decode()})
b=io.BytesIO();w=PdfWriter();w.add_blank_page(72,72);w.write(b)
items.append({"mime":"application/pdf","name":"synthetic.pdf","data":base64.b64encode(b.getvalue()).decode()})
print(json.dumps(items))
'''
    fixtures=json.loads(R.compose("exec","-T","api","python","-c",fixture_code,v=v))
    with tempfile.TemporaryDirectory(prefix="review-probe-",dir=R.BASE) as folder:
        private=Path(folder)
        cert,key=private/"probe.crt",private/"probe.key"
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1",
            "-subj","/CN=fincopilot.rootnode.cv","-addext","subjectAltName=DNS:fincopilot.rootnode.cv",
            "-keyout",str(key),"-out",str(cert)],check=True,capture_output=True)
        key.chmod(0o600);cert.chmod(0o600)
        restart=private/"restart.py"
        restart.write_text('''import importlib.util,fcntl
from pathlib import Path
spec=importlib.util.spec_from_file_location("r",Path("/srv/fincopilot/source/scripts/review-stack.py"))
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
with (R.BASE/"operation.lock").open("a") as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 v=R.values();R.ownership(v)
 R.compose("restart","--timeout","20",v=v,timeout=90)
 R.compose("up","-d","--wait","--wait-timeout","180","postgres","redis","keycloak","api","web","oidc-gateway",v=v,timeout=210)
print("Restarted only owned review services; volumes preserved")
''')
        restart.chmod(0o600)
        result=subprocess.run(["node","apps/web/tests/review-profile.mjs"],cwd=R.S.ROOT,input=json.dumps({
            **payload,"fixtures":fixtures,"escrow":str(escrow),"cert":str(cert),"key":str(key),"restart":str(restart),
            "nonce":secrets.token_hex(8),"screenshot":str(R.BASE/"roadmap-desktop.private.png"),
            "diagnostic":str(R.BASE/"profile-stage.private.json")}),
            text=True,capture_output=True,timeout=600)
        if result.returncode:
            # Stage is a fixed literal plus a role from the reviewed five-role list.
            import re
            stage=re.search(r"Review profile check failed at [a-zA-Z0-9 /-]{1,160}\.",result.stderr)
            raise ValueError(stage.group(0) if stage else "Review browser check failed; private diagnostics suppressed")
        print(result.stdout)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--financial-demo",action="store_true")
    args=parser.parse_args()
    try:
        with (R.S.ROOT.parent/"deployment-records/backend-verification.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            main(args.financial_demo)
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except Exception:
        raise SystemExit("Private review verification failed; credentials and diagnostics suppressed.") from None
