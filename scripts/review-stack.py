#!/usr/bin/env python3
"""Owned review project derived from existing Compose; no shared dev migration."""
import argparse
import copy
import hashlib
import fcntl
import importlib.util
import ipaddress
import json
import os
import re
import secrets
import shutil
import socket
import stat
import subprocess
from datetime import datetime, timezone
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("stack",Path(__file__).with_name("dev-stack.py"))
S = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(S)
BASE = S.ROOT.parent/"review"
PROJECT = "fincopilot-review"
ORIGIN = "https://fincopilot.rootnode.cv"
NETWORK = ipaddress.ip_network("172.30.109.0/28")


def private_write(path, content):
    if path.is_symlink():
        raise S.StackError("Refused symbolic private configuration")
    fd=os.open(path,os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"w") as stream:
        stream.write(content)
    path.chmod(0o600)


def values():
    path=BASE/"review.env"
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or stat.S_IMODE(info.st_mode)!=0o600:
        raise S.StackError("Unsafe review environment file")
    v=dict(line.split("=",1) for line in path.read_text().splitlines())
    if (set(v)!=S.KEYS or v.get("APP_ENV")!="review" or v.get("DATA_MODE")!="synthetic"
        or v.get("FINCOPILOT_HOSTNAME")!=socket.gethostname()
        or not re.fullmatch("[a-f0-9]{32}",v.get("FINCOPILOT_INSTANCE_ID",""))
        or any(not re.fullmatch("[a-f0-9]{64}",v.get(k,"")) for k in S.PASSWORDS)):
        raise S.StackError("Review identity/profile guard mismatch")
    if len({v[k] for k in S.PASSWORDS})!=len(S.PASSWORDS):
        raise S.StackError("Review secrets must be independent")
    return v


def compose(*args, v=None, stdin=None, timeout=120):
    return S.docker("compose","--project-name",PROJECT,"--project-directory",str(S.ROOT),
        "--env-file",str(BASE/"review.env"),"-f",str(BASE/"compose.private.json"),*args,
        values=v or values(),stdin=stdin,timeout=timeout)


def ownership(v):
    for kind in ["container","volume","network"]:
        command = ("ps","-aq","--filter","label=com.docker.compose.project="+PROJECT) if kind=="container" else (
            kind,"ls","-q","--filter","label=com.docker.compose.project="+PROJECT)
        ids=S.docker(*command,values=v).split()
        if ids:
            objects=json.loads(S.docker(*( ("inspect",*ids) if kind=="container" else (kind,"inspect",*ids)),values=v))
            for obj in objects:
                labels=(obj.get("Config",{}).get("Labels") if kind=="container" else obj.get("Labels")) or {}
                if labels.get("cv.fincopilot.instance")!=v["FINCOPILOT_INSTANCE_ID"] or labels.get("cv.fincopilot.data-mode")!="synthetic":
                    raise S.StackError("Foreign review resources; refusing operation")
    # Fixed names cannot be silently adopted even if missing a Compose label.
    for name in [PROJECT+"_postgres-data",PROJECT+"_redis-data"]:
        all_names=S.docker("volume","ls","--format","{{.Name}}",values=v).split()
        if name in all_names:
            item=json.loads(S.docker("volume","inspect",name,values=v))[0]
            if (item.get("Labels") or {}).get("cv.fincopilot.instance")!=v["FINCOPILOT_INSTANCE_ID"]:
                raise S.StackError("Foreign named review volume")


def prepare(allow_existing=False):
    if BASE.is_symlink():
        raise S.StackError("Unsafe review directory")
    BASE.mkdir(mode=0o700,exist_ok=True)
    if not (BASE/"review.env").exists():
        v={"APP_ENV":"review","DATA_MODE":"synthetic","FINCOPILOT_HOSTNAME":socket.gethostname(),
           "FINCOPILOT_INSTANCE_ID":secrets.token_hex(16),**{k:secrets.token_hex(32) for k in S.PASSWORDS}}
        private_write(BASE/"review.env","".join(k+"="+x+"\n" for k,x in v.items()))
    v=values()
    ownership(v)
    current_images={}
    if allow_existing:
        current=json.loads((BASE/"compose.private.json").read_text())
        current_images={name:service["image"] for name,service in current["services"].items()}
    if not allow_existing and (BASE/"compose.private.json").exists() and (
            S.docker("ps","-aq","--filter","label=com.docker.compose.project="+PROJECT,values=v).strip()
            or S.docker("volume","ls","-q","--filter","label=com.docker.compose.project="+PROJECT,values=v).strip()):
        raise S.StackError("Existing review state requires the deployment/recovery workflow, not initial preparation")
    networks=S.docker("network","ls","-q",values=v).split()
    owned_devices=set()
    for net in json.loads(S.docker("network","inspect",*networks,values=v)) if networks else []:
        if net.get("Name")==PROJECT+"_private":
            owned_devices.add((net.get("Options") or {}).get("com.docker.network.bridge.name","br-"+net["Id"][:12]))
            continue
        for address in net.get("IPAM",{}).get("Config",[]) or []:
            subnet=address.get("Subnet","")
            if subnet and ipaddress.ip_network(subnet).version==4 and ipaddress.ip_network(subnet).overlaps(NETWORK):
                raise S.StackError("Review network overlaps an existing network")
    routes=json.loads(subprocess.check_output(["ip","-j","-4","route","show"],text=True))
    for route in routes:
        destination=route.get("dst","default")
        if allow_existing and destination==str(NETWORK) and route.get("dev") in owned_devices:
            continue
        if destination!="default" and ipaddress.ip_network(destination,strict=False).overlaps(NETWORK):
            raise S.StackError("Review network overlaps a host route")
    source=json.loads(S.docker("compose","--project-name",PROJECT,"--project-directory",str(S.ROOT),
       "--env-file",str(BASE/"review.env"),"-f",str(S.ROOT/"compose.yaml"),"--profile","tools","config","--format","json",values=v))
    config=copy.deepcopy(source)
    config["services"]={k:x for k,x in config["services"].items() if k!="rabbitmq"}
    config["volumes"].pop("rabbitmq-data",None)
    labels={"cv.fincopilot.instance":v["FINCOPILOT_INSTANCE_ID"],"cv.fincopilot.data-mode":"synthetic",
            "cv.fincopilot.environment":"review"}
    for network in config["networks"].values():
        network["labels"]=labels
    config["networks"]["private"]["ipam"]={"config":[{"subnet":str(NETWORK),"ip_range":"172.30.109.8/29"}]}
    for name, service in config["services"].items():
        service["labels"].update(labels)
        service.pop("build",None)
        if name in {"api","migrate"}:
            service["image"]="fincopilot-api-review:candidate"
            key="FINCOPILOT_MIGRATION_DATABASE_URL" if name=="migrate" else "FINCOPILOT_DATABASE_URL"
            service["environment"][key]=service["environment"][key].replace("/fincopilot_demo","/fincopilot_review")
        if name=="web":
            service["image"]="fincopilot-web-review:candidate"
    init=(S.ROOT/"infrastructure/compose/postgres-init.sh").read_text()
    init=init.replace("fincopilot_demo","fincopilot_review").replace("'development'","'review'").replace("'fincopilot-dev'","'fincopilot-review'")
    private_write(BASE/"postgres-init.sh",init)
    (BASE/"postgres-init.sh").chmod(0o644)
    pg=config["services"]["postgres"]
    pg["healthcheck"]["test"]=[part.replace("fincopilot_demo","fincopilot_review").replace("development","review") for part in pg["healthcheck"]["test"]]
    for mount in pg["volumes"]:
        if mount.get("type")=="bind" and mount.get("source","").endswith("postgres-init.sh"):
            mount["source"]=str(BASE/"postgres-init.sh")
    api=config["services"]["api"]
    api["healthcheck"]["test"]=[part.replace("/health","/ready") for part in api["healthcheck"]["test"]]
    api["environment"].update({"FINCOPILOT_APP_ORIGIN":ORIGIN,
        "FINCOPILOT_OIDC_ISSUER":ORIGIN+"/identity/realms/fincopilot-review",
        "FINCOPILOT_CORS_ORIGINS":json.dumps([ORIGIN]),
        "FINCOPILOT_PORTAL_ROOT":"/progress","FINCOPILOT_PORTAL_STORAGE":"/blobs"})
    api["volumes"]=[{"type":"bind","source":str(BASE/"progress"),"target":"/progress","read_only":True},
                    {"type":"bind","source":str(BASE/"blobs"),"target":"/blobs"}]
    (BASE/"progress").mkdir(mode=0o755,exist_ok=True)
    # Operator prepares owned bind storage explicitly; never chmod/chown unrelated data.
    if not (BASE/"blobs").exists():
        subprocess.run(["sudo","-n","install","-d","-m","0700","-o","10001","-g","10001",str(BASE/"blobs")],check=True)
    kc=config["services"]["keycloak"]
    kc["environment"].update({"KC_HOSTNAME":ORIGIN+"/identity","KC_HTTP_RELATIVE_PATH":"/identity",
        "KC_PROXY_HEADERS":"xforwarded","KC_PROXY_TRUSTED_ADDRESSES":"172.30.109.2",
        "KC_HTTP_MANAGEMENT_RELATIVE_PATH":"/",
        "KC_BOOTSTRAP_ADMIN_USERNAME":"fc-review-admin"})
    realm={"realm":"fincopilot-review","enabled":True,"displayName":"Financial Copilot · NONPRODUCTION",
       "sslRequired":"external","registrationAllowed":False,"resetPasswordAllowed":False,
       "bruteForceProtected":True,"rememberMe":False,"accessTokenLifespan":300,
       "clients":[{"clientId":"fincopilot-bff","enabled":True,"publicClient":False,
         "secret":v["OIDC_CLIENT_SECRET"],"standardFlowEnabled":True,"directAccessGrantsEnabled":False,
         "implicitFlowEnabled":False,"serviceAccountsEnabled":False,"fullScopeAllowed":False,
         "redirectUris":[ORIGIN+"/api/auth/callback"],"webOrigins":[],
         "defaultClientScopes":["web-origins","acr","basic","email"],
         "attributes":{"pkce.code.challenge.method":"S256","post.logout.redirect.uris":ORIGIN+"/login"},
         "protocolMappers":[{"name":"api-audience","protocol":"openid-connect",
             "protocolMapper":"oidc-audience-mapper","config":{"included.client.audience":"fincopilot-api",
               "id.token.claim":"false","access.token.claim":"true"}}]},
         {"clientId":"fincopilot-api","enabled":True,"bearerOnly":True,"publicClient":False,
          "standardFlowEnabled":False,"directAccessGrantsEnabled":False}]}
    private_write(BASE/"realm.private.json",json.dumps(realm))
    for mount in kc["volumes"]:
        if mount.get("source","").endswith("fincopilot-dev-realm.json"):
            mount["source"]=str(BASE/"realm.private.json")
            mount["target"]="/opt/keycloak/data/import/fincopilot-review.json"
    scanner=copy.deepcopy(config["services"]["migrate"])
    scanner["command"]=["python","-m","fincopilot_api.portal_scan_worker","--storage","/blobs","--scanner-socket","/scanner/clamd.sock"]
    scanner["volumes"]=[{"type":"bind","source":str(BASE/"blobs"),"target":"/blobs","read_only":True},
                        {"type":"bind","source":"/var/lib/fincopilot-review-scanner/run","target":"/scanner","read_only":True}]
    config["services"]["portal-scan"]=scanner
    gateway=config["services"]["oidc-gateway"]
    gateway["ports"]=[{"target":8082,"published":"23000","host_ip":"127.0.0.1","protocol":"tcp"}]
    gateway["networks"]["private"]={"ipv4_address":"172.30.109.2"}
    private_write(BASE/"Caddyfile",'''{
 admin off
 auto_https off
 persist_config off
}
http://:8082 {
 route {
  @oidc path /identity/realms/fincopilot-review/.well-known/openid-configuration /identity/realms/fincopilot-review/protocol/openid-connect/* /identity/realms/fincopilot-review/login-actions/* /identity/resources/*
  handle @oidc {
   reverse_proxy keycloak:8080 {
    header_up Host fincopilot.rootnode.cv
    header_up X-Forwarded-Host fincopilot.rootnode.cv
    header_up X-Forwarded-Proto https
   }
  }
  handle /identity/* {
   respond 404
  }
  handle {
   reverse_proxy web:3000 {
    header_up Host fincopilot.rootnode.cv
    header_up X-Forwarded-Proto https
   }
  }
 }
}
''')
    for mount in gateway["volumes"]:
        if mount.get("source","").endswith("Caddyfile"):
            mount["source"]=str(BASE/"Caddyfile")
    gateway["healthcheck"]={"test":["CMD","wget","-q","-O","/dev/null","http://127.0.0.1:8082/login"],
        "interval":"10s","timeout":"5s","retries":20}
    for name,image in current_images.items():
        if name not in config["services"]:
            raise S.StackError("Existing review service scope differs from the approved renderer")
        config["services"][name]["image"]=image
    private_write(BASE/"compose.private.json",json.dumps(config))
    compose("config","--quiet",v=v)
    return {"prepared":True,"public_listener":False,"shared_development_changed":False}


def accepted_release(path, candidate=False):
    if path.is_symlink() or path.stat().st_uid!=os.getuid() or path.stat().st_mode&0o077:
        raise S.StackError("Release approval must be a private operator record")
    r=json.loads(path.read_text())
    if (r.get("work_item")!="INFRA-REVIEW-01" or r.get("decision")!=("candidate_for_review" if candidate else "accepted")
        or (not candidate and (not isinstance(r.get("reviewer"),str) or not r["reviewer"].strip()))
        or not re.fullmatch("[a-f0-9]{40}",r.get("source_commit",""))
        or not re.fullmatch("[a-f0-9]{64}",r.get("source_content_digest",""))
        or not re.fullmatch("[A-Za-z0-9._-]{1,100}",r.get("release_id",""))):
        raise S.StackError("Missing independent source-bound release approval")
    if candidate:
        if r.get("scope") != "loopback_only":
            raise S.StackError("Unaccepted candidates are restricted to private loopback")
        baseline=json.loads((S.ROOT/"docs/architecture/FINANCIAL_BASELINE_FILES.json").read_text())
        if baseline["accepted_manifest_digest"]!="ae5f1a0b7efd10014c37079e4282d3ece1e5cf9cce8a5a6b19f4dde6d9cb849b":
            raise S.StackError("Financial baseline acceptance reference changed")
        for name,digest in baseline["source_files"].items():
            if hashlib.sha256((S.ROOT/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=digest:
                raise S.StackError("Financial baseline changed; independent review required")
    for name in ["api_image","web_image"]:
        if not re.fullmatch("sha256:[a-f0-9]{64}",r.get(name,"")):
            raise S.StackError("Review release requires immutable image IDs")
    return r


def schema_checkpoint(v):
    value=compose("exec","-T","postgres","psql","-U","fincopilot_admin","-d","fincopilot_review",
        "-XAtqc","SELECT version_num FROM app.alembic_version",v=v).strip()
    if not re.fullmatch("[A-Za-z0-9_]{1,64}",value):
        raise S.StackError("Unexpected review schema checkpoint")
    return value


def migration_sources():
    folder=S.ROOT/"apps/api/src/fincopilot_api/migrations/versions"
    return {str(p.relative_to(S.ROOT)):hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
            for p in sorted(folder.glob("*.py")) if not p.name.startswith("__")}


def verify_migration_history(v, checkpoint):
    path=BASE/"migration-history.private.json"
    if path.is_symlink() or path.stat().st_uid!=os.getuid() or path.stat().st_mode&0o077:
        raise S.StackError("Protected applied-migration history is required")
    history=json.loads(path.read_text())
    current=migration_sources()
    if (history.get("instance_id")!=v["FINCOPILOT_INSTANCE_ID"] or history.get("applied_head")!=checkpoint
            or any(current.get(name)!=digest for name,digest in history["migrations"].items())):
        raise S.StackError("Applied migrations changed or history requires reconciliation")


def maintenance_receipt(path, release, v):
    if path is None or path.is_symlink() or path.stat().st_uid!=os.getuid() or path.stat().st_mode&0o077:
        raise S.StackError("A fresh protected ingress-maintenance receipt is required")
    record=json.loads(path.read_text())
    observed=datetime.fromisoformat(record["observed_at"])
    age=(datetime.now(timezone.utc)-observed).total_seconds()
    if (record.get("source_commit")!=release["source_commit"]
            or record.get("instance_id")!=v["FINCOPILOT_INSTANCE_ID"]
            or record.get("host")!="fincopilot.rootnode.cv"
            or record.get("state")!="maintenance" or record.get("http_status")!=503
            or not 0<=age<=300):
        raise S.StackError("Ingress maintenance has not been freshly verified")


def deploy(approval, candidate=False, maintenance=None):
    v=values()
    ownership(v)
    r=accepted_release(approval,candidate)
    if not candidate:
        maintenance_receipt(maintenance,r,v)
    # Never build or select arbitrary HEAD during promotion.
    document=json.loads((BASE/"progress/progress.json").read_text())
    if document.get("source_state")!="committed":
        raise S.StackError("Deployments require a verified committed source export")
    if document["source_commit"]!=r["source_commit"] or document["source_content_digest"]!=r["source_content_digest"]:
        raise S.StackError("Approved source does not match the validated progress export")
    if shutil.disk_usage(BASE).free<4_000_000_000:
        raise S.StackError("Review disk reserve not met; no automatic pruning/resizing")
    previous=(BASE/"compose.private.json").read_bytes()
    cfg=json.loads(previous)
    old_images={n:cfg["services"][n]["image"] for n in ["api","web"]}
    previous_files={}
    for name in ["Caddyfile","realm.private.json","postgres-init.sh"]:
        path=BASE/name
        if path.is_symlink():
            raise S.StackError("Unsafe previous review configuration")
        previous_files[name]=(path.read_text(),stat.S_IMODE(path.stat().st_mode))
    deployment_file=BASE/"progress/deployment.json"
    previous_deployment=deployment_file.read_text() if deployment_file.exists() else None
    source_spec=importlib.util.spec_from_file_location("review_source",Path(__file__).with_name("review-source.py"))
    source=importlib.util.module_from_spec(source_spec);source_spec.loader.exec_module(source)
    if source.verified_source_digest(S.ROOT,r["source_commit"])!=r["source_content_digest"]:
        raise S.StackError("Selected full source digest differs; regenerate the committed projection")
    if candidate and any(port.get("host_ip")!="127.0.0.1" for port in cfg["services"]["oidc-gateway"]["ports"]):
        raise S.StackError("Private candidate cannot publish a LAN/WAN origin")
    for n,image in [("api",r["api_image"]),("migrate",r["api_image"]),("portal-scan",r["api_image"]),("web",r["web_image"])]:
        inspected=json.loads(S.docker("image","inspect",image,values=v))[0]
        kind="web" if n=="web" else "api"
        if (inspected.get("Config",{}).get("Labels") or {}).get("cv.fincopilot.review-source")!=source.image_fingerprint(S.ROOT,kind):
            raise S.StackError("Image production source fingerprint differs")
        cfg["services"][n]["image"]=image
    existing=compose("ps","-aq",v=v).split()
    persistent=S.docker("volume","ls","-q","--filter","label=com.docker.compose.project="+PROJECT,values=v).split()
    if persistent and not existing:
        raise S.StackError("Persistent review data without service containers: recover the source-bound previous configuration before deployment; no blind adoption")
    previous_checkpoint=schema_checkpoint(v) if existing else None
    if existing:
        verify_migration_history(v,previous_checkpoint)
    if existing:
        spec=importlib.util.spec_from_file_location("review_backup",Path(__file__).with_name("review-backup.py"))
        backup=importlib.util.module_from_spec(spec);spec.loader.exec_module(backup)
        backup.backup_review(keep_quiesced=True)
    # Existing services are quiesced by the proven recovery barrier before the
    # cold-start headroom check; do not count their old memory twice.
    memory={x.split(":")[0]:int(x.split()[1]) for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")}
    if memory["MemAvailable"]<2_700_000:
        if existing:
            compose("up","-d","--wait","--wait-timeout","180","keycloak","api","web",v=v,timeout=210)
        raise S.StackError("Insufficient review memory; use the approved sequential operating window")
    try:
        # Render current profile changes inside the rollback boundary, retaining
        # credentials, project, storage, previous images and the recovery set.
        if existing:
            prepare(allow_existing=True)
            cfg=json.loads((BASE/"compose.private.json").read_text())
            for n,image in [("api",r["api_image"]),("migrate",r["api_image"]),("portal-scan",r["api_image"]),("web",r["web_image"])]:
                cfg["services"][n]["image"]=image
        private_write(BASE/"compose.private.json",json.dumps(cfg))
        private_write(BASE/"previous-compose.private.json",previous.decode())
        compose("up","-d","--wait","--wait-timeout","240","postgres","redis","keycloak",v=v,timeout=300)
        compose("run","--rm","migrate",v=v,timeout=120)
        private_write(BASE/"migration-history.private.json",json.dumps({
            "instance_id":v["FINCOPILOT_INSTANCE_ID"],"applied_head":schema_checkpoint(v),
            "migrations":migration_sources(),"source_commit":r["source_commit"]}))
        compose("up","-d","--wait","--wait-timeout","240","api","web","oidc-gateway",v=v,timeout=300)
        ownership(v)
        # Deploy metadata is not published as successful until explicit authenticated smoke acceptance.
        private_write(BASE/"candidate-release.private.json",json.dumps({**r,"candidate_started_at":datetime.now(timezone.utc).isoformat()}))
        private_write(BASE/"progress/deployment.json",json.dumps({"release_id":r["release_id"],"source_commit":r["source_commit"],"started_at":datetime.now(timezone.utc).isoformat(),"status":"candidate"}))
        (BASE/"progress/deployment.json").chmod(0o644)
    except Exception:
        restored=False
        # An unchanged backend contract, or independently reviewed explicit
        # compatibility, permits binary/config rollback on the same schema.
        compatible=(old_images["api"]==r["api_image"]
                    or (not candidate and r.get("rollback_compatible") is True))
        if existing and compatible:
            try:
                if schema_checkpoint(v)==previous_checkpoint:
                    private_write(BASE/"compose.private.json",previous.decode())
                    for name,(content,mode) in previous_files.items():
                        private_write(BASE/name,content);(BASE/name).chmod(mode)
                    compose("up","-d","--wait","--wait-timeout","180","postgres","redis","keycloak","api","web","oidc-gateway",v=v,timeout=210)
                    ownership(v)
                    if previous_deployment is not None:
                        private_write(deployment_file,previous_deployment);deployment_file.chmod(0o644)
                    restored=True
            except Exception:
                pass
        # Changed/unknown schemas remain a consistent-restore or forward-repair
        # gate; never run previous binaries over an unverified migration.
        private_write(BASE/"deployment-failed.private.json",json.dumps({
            "failed_at":datetime.now(timezone.utc).isoformat(),"previous_runtime_restored":restored,
            "previous_schema":previous_checkpoint,"ingress":"loopback_only" if candidate else "maintenance_receipt_verified",
            "action":"previous compatible runtime restored" if restored else "approved forward repair or consistent restore required"}))
        raise
    return {"candidate_started":True,"public_ingress":False,"release_metadata_published":False}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["prepare","status","resume-dependencies","deploy","candidate","backup","scan"])
    parser.add_argument("--approval",type=Path)
    parser.add_argument("--descriptor",type=Path)
    parser.add_argument("--maintenance",type=Path)
    args=parser.parse_args()
    try:
        if BASE.is_symlink():raise S.StackError("Unsafe review directory")
        BASE.mkdir(mode=0o700,exist_ok=True)
        if BASE.stat().st_uid!=os.getuid() or BASE.stat().st_mode&0o077:raise S.StackError("Unsafe review directory permissions")
        with (BASE/"operation.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            if args.action=="prepare": result=prepare()
            elif args.action=="resume-dependencies":
                v=values();ownership(v)
                compose("up","-d","--wait","--wait-timeout","180","postgres","redis","keycloak",v=v,timeout=210)
                result={"dependencies_resumed":True,"schema":schema_checkpoint(v),"migrations_applied":False,"application_promoted":False}
            elif args.action=="status":
                ownership(values())
                result={"prepared":True,"project":PROJECT,"public_exposure_managed_separately":True}
            elif args.action=="backup":
                spec=importlib.util.spec_from_file_location("review_backup",Path(__file__).with_name("review-backup.py"))
                backup=importlib.util.module_from_spec(spec);spec.loader.exec_module(backup)
                result=backup.backup_review()
            elif args.action=="scan":
                ownership(values())
                result={"output":compose("run","--rm","portal-scan",timeout=480).strip()}
            else:
                descriptor=args.descriptor if args.action=="candidate" else args.approval
                if descriptor is None:raise S.StackError("Source-bound release descriptor required")
                result=deploy(descriptor,candidate=args.action=="candidate",maintenance=args.maintenance)
        print(json.dumps(result))
    except BlockingIOError:
        raise SystemExit("Another review operation owns the lock; wait for it to finish.") from None
    except Exception:
        raise SystemExit("Review operation refused/failed; configuration and credentials suppressed.") from None
