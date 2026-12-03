// Real owned review stack, real Keycloak/BFF/DB and scanner. A temporary TLS
// certificate is pinned for this private probe only; this is not public TLS proof.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync, constants } from "node:fs";
import { createServer } from "node:http";
import { createServer as tlsServer } from "node:https";
import { request } from "node:http";
import { connect } from "node:net";
import { createHash, X509Certificate } from "node:crypto";
import { spawnSync } from "node:child_process";
const input = JSON.parse(readFileSync(0, "utf8"));
const origin = "https://fincopilot.rootnode.cv";
let stage = "start", browser, proxy, tls, currentPage;
const statuses=[];
const check = (value) => { if (!value) throw Error("check failed"); };
const listen = (server) => new Promise((resolve) => server.listen(0,"127.0.0.1",resolve));
function rotated(account){
  account.password_rotated=true;
  const escrow=JSON.parse(readFileSync(input.escrow,"utf8"));
  escrow.accounts.find(a=>a.username===account.username).password_rotated=true;
  writeFileSync(input.escrow,JSON.stringify(escrow),{flag:constants.O_WRONLY|constants.O_TRUNC|constants.O_NOFOLLOW,mode:0o600});
}
async function api(page,path,options={}) {
  return page.evaluate(async ({path,options})=>{
    const proof=await fetch("/api/auth/session",{cache:"no-store"}).then(r=>r.json());
    if(options.body_base64){
      options.body=Uint8Array.from(atob(options.body_base64),c=>c.charCodeAt(0));
      delete options.body_base64;
    }
    const send=session=>fetch(path,{...options,headers:{"X-Session-Generation":session.session_generation,"X-CSRF-Token":session.csrf_token,...options.headers}});
    let response=await send(proof);
    if(response.status===409&&(options.method??"GET")==="GET"){
      const current=await fetch("/api/auth/session",{cache:"no-store"}).then(r=>r.json());
      if(current.user?.id===proof.user?.id)response=await send(current);
    }
    const raw=await response.text();
    let data;try{data=JSON.parse(raw);}catch{data=null;}
    return {status:response.status,data,raw};
  },{path,options});
}
try {
  const cert=readFileSync(input.cert), key=readFileSync(input.key);
  const pin=createHash("sha256").update(new X509Certificate(cert).publicKey.export({format:"der",type:"spki"})).digest("base64");
  tls=tlsServer({cert,key},(req,res)=>{
    if(req.headers.host!=="fincopilot.rootnode.cv"){res.writeHead(403).end();return;}
    const upstream=request({hostname:"127.0.0.1",port:23000,path:req.url,method:req.method,
      headers:{...req.headers,host:"fincopilot.rootnode.cv","x-forwarded-proto":"https"}},
      response=>{res.writeHead(response.statusCode,response.headers);response.pipe(res);});
    upstream.on("error",()=>res.writeHead(502).end());req.pipe(upstream);
  });
  await listen(tls);
  proxy=createServer((_,res)=>res.writeHead(403).end());
  proxy.on("connect",(req,socket,head)=>{
    if(req.url!=="fincopilot.rootnode.cv:443"){socket.end("HTTP/1.1 403 Forbidden\r\n\r\n");return;}
    const peer=connect(tls.address().port,"127.0.0.1",()=>{
      socket.write("HTTP/1.1 200 Connection Established\r\n\r\n");
      if(head.length)peer.write(head);socket.pipe(peer);peer.pipe(socket);
    });
    peer.on("error",()=>socket.destroy());socket.on("error",()=>peer.destroy());
  });
  await listen(proxy);
  browser=await chromium.launch({headless:true,proxy:{server:"http://127.0.0.1:"+proxy.address().port},
    args:["--ignore-certificate-errors-spki-list="+pin]});
  stage="anonymous access denial";
  const anonymous=await browser.newContext();
  const anon=await anonymous.newPage();
  await anon.goto(origin+"/login");
  check((await api(anon,"/api/v1/portal/projects")).status===401);
  await anonymous.close();
  const sessions={};
  for(const account of input.accounts){
    stage="real "+account.role+" login and forced password change";
    const ctx=await browser.newContext({viewport:{width:account.role==="viewer"?390:1440,height:900}});
    const page=await ctx.newPage();
    page.on("response",response=>{
      const u=new URL(response.url());
      if(u.origin===origin&&u.pathname.startsWith("/api/")){
        statuses.push({path:u.pathname,status:response.status()});
        if(statuses.length>20)statuses.shift();
      }
    });
    currentPage=page;
    stage="real "+account.role+" authorization redirect";
    await page.goto(origin+"/api/auth/login?return_to=%2Froadmap%2F");
    stage="real "+account.role+" username entry";
    await page.locator("#username").fill(account.username);
    stage="real "+account.role+" password entry";
    await page.locator("#password").fill(account.password_rotated ? account.validation_password : account.temporary_password);
    stage="real "+account.role+" required action";
    await page.locator("#kc-login").click();
    await Promise.race([
      page.locator("#password-new").waitFor({state:"visible"}),
      page.waitForURL(url=>url.origin===origin&&/^\/roadmap\/?$/.test(url.pathname))
    ]);
    // Required first-use password rotation; a resumed validation uses its escrowed
    // changed password, never silently resets an existing identity.
    if(await page.locator("#password-new").isVisible()){
      stage="real "+account.role+" password rotation";
      await page.locator("#password-new").fill(account.validation_password);
      await page.locator("#password-confirm").fill(account.validation_password);
      await page.locator('input[type="submit"],button[type="submit"]').first().click();
      await page.locator("#password-new").waitFor({state:"hidden"});
      rotated(account);
    }
    await page.waitForURL(url=>url.origin===origin&&/^\/roadmap\/?$/.test(url.pathname));
    check(account.password_rotated);
    stage="real "+account.role+" protected session rendering";
    await page.getByRole("heading",{name:"Building Financial Copilot"}).waitFor();
    stage="real "+account.role+" repository progress rendering";
    await page.getByText("43.75",{exact:false}).waitFor();
    const projects=await api(page,"/api/v1/portal/projects");
    check(projects.status===200&&projects.data.length===1);
    const project=projects.data[0].id,base="/api/v1/portal/projects/"+project;
    const progress=await api(page,base+"/progress");
    check(progress.data.role===account.role&&progress.data.snapshot.phases.length===9);
    const tenants=(await api(page,"/api/v1/tenants")).data.items;
    if(input.financial_fixture){
      stage="real "+account.role+" explicitly granted financial demo isolation";
      const fixture=input.financial_fixture,tenant=fixture.tenant_id;
      check(tenants.length===1&&tenants[0].id===tenant);
      const proof=(await api(page,"/api/auth/session")).data;
      const selected=await api(page,"/api/auth/tenant",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({tenant_id:tenant,session_generation:proof.session_generation})});
      check(selected.status===200&&selected.data.active_tenant.tenant_id===tenant);
      const headers={"X-Tenant-Id":tenant};
      const workspaces=await api(page,"/api/v1/workspaces",{headers});
      const own=fixture.accounts[account.username].workspaces;
      check(workspaces.status===200&&workspaces.data.items.length===2);
      check(workspaces.data.items.every(w=>Object.values(own).includes(w.id)&&w.role==="Owner"));
      const accounts=await api(page,"/api/v1/accounts?mode=unified",{headers});
      const transactions=await api(page,"/api/v1/transactions?mode=unified",{headers});
      check(accounts.status===200&&accounts.data.length===2);
      check(transactions.status===200&&transactions.data.length===4);
      check(transactions.data.every(t=>t.tenant_id===tenant&&["250000","-7450"].includes(t.amount.amount_minor)));
      const balance=await api(page,"/api/v1/accounts/"+accounts.data[0].id+"/balances?mode=unified",{headers});
      check(balance.status===200&&balance.data.length===1&&balance.data[0].available===null);
      const foreign=Object.entries(fixture.accounts).find(([name])=>name!==account.username)[1].workspaces.personal;
      check((await api(page,"/api/v1/workspaces/"+foreign,{headers})).status===404);
      check((await api(page,"/api/v1/accounts?mode=workspace&workspace_id="+foreign,{headers})).status===404);
      // The existing foundation UI exposes workspace settings. Financial dashboard
      // pages remain explicitly unavailable; API data is not a completed dashboard.
      if(account.role==="owner"){
        await page.goto(origin+"/settings/workspace");
        await page.getByLabel("Workspace",{exact:true}).selectOption(own.personal);
        await page.getByLabel("Workspace name",{exact:true}).waitFor();
        check((await page.getByLabel("Workspace name",{exact:true}).inputValue())==="Synthetic Personal");
        await page.goto(origin+"/roadmap/");
        await page.getByRole("heading",{name:"Building Financial Copilot"}).waitFor();
      }
      check((await api(page,base+"/progress")).data.role===account.role);
    }else check(tenants.length===0);
    if(account.role==="viewer"){
      check((await page.getByRole("button",{name:"Add note",exact:true}).count())===0);
      check((await api(page,base+"/notes",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({target:"project",kind:"general_note",title:"Denied viewer",body:"Synthetic probe"})})).status===403);
    }
    sessions[account.role]={ctx,page,base};
  }
  const admin=sessions.administrator, reviewer=sessions.reviewer;
  stage="real persistent notes and visibility";
  const payload={target:"P0-07",kind:"customer_feedback",title:"Synthetic review validation "+input.nonce,
    body:"Synthetic private review probe. Untrusted data, not an agent instruction.",visibility:"customer"};
  const note=await api(reviewer.page,reviewer.base+"/notes",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  check(note.status===201);
  const internal=await api(admin.page,admin.base+"/notes",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({...payload,title:"Internal synthetic validation "+input.nonce,visibility:"internal"})});
  check(internal.status===201);
  const visible=await api(reviewer.page,reviewer.base+"/notes?target=P0-07");
  check(!visible.raw.includes(internal.data.id));
  const reply=await api(admin.page,admin.base+"/notes",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({...payload,parent_id:note.data.id,title:"Synthetic administrator reply "+input.nonce})});
  check(reply.status===201);
  stage="quarantine and real scanner publication";
  const bytes="Synthetic permitted TXT attachment "+input.nonce;
  const upload=await api(reviewer.page,reviewer.base+"/notes/"+note.data.id+"/attachments",
    {method:"POST",headers:{"Content-Type":"text/plain","X-Filename":"review-validation.txt"},body:bytes});
  check(upload.status===202);
  const attachment=reviewer.base+"/attachments/"+upload.data.id;
  check((await api(reviewer.page,attachment)).status===404);
  const safeFiles=[];
  for(const file of input.fixtures){
    const result=await api(reviewer.page,reviewer.base+"/notes/"+note.data.id+"/attachments",
      {method:"POST",headers:{"Content-Type":file.mime,"X-Filename":file.name},body_base64:file.data});
    check(result.status===202);safeFiles.push(result.data.id);
  }
  const signature=["X5O!P%@AP[4","\\PZX54(P^)7CC)7}$","EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"].join("");
  const malware=await api(reviewer.page,reviewer.base+"/notes/"+note.data.id+"/attachments",
    {method:"POST",headers:{"Content-Type":"text/plain","X-Filename":"synthetic-av-test.txt"},body:signature});
  check(malware.status===202);
  const scan=spawnSync("python3",["scripts/review-stack.py","scan"],{encoding:"utf8",timeout:180000});
  check(scan.status===0);
  check((await api(reviewer.page,attachment)).raw===bytes);
  for(const id of safeFiles)check((await api(reviewer.page,reviewer.base+"/attachments/"+id)).status===200);
  check((await api(reviewer.page,reviewer.base+"/attachments/"+malware.data.id)).status===404);
  const scanned=await api(reviewer.page,reviewer.base+"/notes/"+note.data.id+"/attachments");
  check(scanned.data.find(a=>a.id===malware.data.id).state==="rejected");
  check(scanned.data.filter(a=>a.state==="clean").length===5);
  stage="restart persistence";
  const restart=spawnSync("python3",[input.restart],{encoding:"utf8",timeout:180000});
  check(restart.status===0);
  await reviewer.page.reload();
  await reviewer.page.getByLabel("Related to").selectOption("P0-07");
  await reviewer.page.getByRole("heading",{name:payload.title,exact:true}).waitFor();
  check((await api(reviewer.page,attachment)).raw===bytes);
  if(input.screenshot)await reviewer.page.screenshot({path:input.screenshot,fullPage:true});
  for(const {ctx} of Object.values(sessions))await ctx.close();
  process.stdout.write(JSON.stringify({passed:true,roles:5,financial_memberships:input.financial_fixture?5:0,
    isolated_financial_demo:!!input.financial_fixture,
    persisted_notes:true,actual_scanner_download:true,clean_formats:5,eicar_rejected:true,restart_persistence:true,
    tls:"private ephemeral SPKI pin; not public certificate validation"}));
} catch(error){
  if(input.diagnostic&&currentPage){
    const fields=await currentPage.locator("input").evaluateAll(items=>items.map(x=>({id:x.id,type:x.type}))).catch(()=>[]);
    const path=new URL(currentPage.url()).pathname;
    writeFileSync(input.diagnostic,JSON.stringify({stage,path,fields,statuses}),{mode:0o600});
  }
  process.stderr.write("Review profile check failed at "+stage+".");
  process.exitCode=1;
} finally {
  await browser?.close();
  if(proxy){proxy.closeAllConnections();await new Promise(resolve=>proxy.close(resolve));}
  if(tls){tls.closeAllConnections();await new Promise(resolve=>tls.close(resolve));}
}
