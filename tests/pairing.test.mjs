import test from "node:test";
import assert from "node:assert/strict";
import {repoName,setupLinks,composeConnection,pairingError} from "../docs/pairing.mjs";
import {parse,HTTPError} from "../docs/git-progress.mjs";
test("valid owner and repository, safe prefilled GitHub forms",()=>{
 assert.equal(repoName(" Akiko "),"Akiko/nihongo-progress");
 const links=setupLinks("Akiko");
 const create=new URL(links.create),token=new URL(links.token);
 assert.equal(create.origin,"https://github.com");
 assert.equal(create.pathname,"/new");
 assert.equal(create.searchParams.get("name"),"nihongo-progress");
 assert.equal(token.searchParams.get("target_name"),"Akiko");
 assert.equal(token.searchParams.get("contents"),"write");
 assert.equal(token.searchParams.get("expires_in"),"90");
 assert.equal([...token.searchParams.values()].some(x=>x.includes("github_pat_")),false);
});
test("one token field creates legacy-compatible connection",()=>{
 const value=composeConnection("Akiko","nihongo-progress"," github_pat_example ");
 assert.deepEqual(parse(value),{repo:"Akiko/nihongo-progress",token:"github_pat_example"});
 assert.equal(composeConnection("akiko","nihongo-progress","github_pat_new",value),"akiko/nihongo-progress:github_pat_new");
 assert.throws(()=>composeConnection("Other","nihongo-progress","github_pat_new",value),/autre dépôt/);
});
test("invalid and injection-like repository and token inputs refused",()=>{
 for(const user of ["","@name","https://github.com/user","a/b","a?token=x","-a"])assert.throws(()=>repoName(user));
 for(const repo of ["","a/b","..","x?foo=x"])assert.throws(()=>repoName("Akiko",repo));
 for(const token of ["","Akiko/nihongo-progress:github_pat_x","bad token","secret"])assert.throws(()=>composeConnection("Akiko","nihongo-progress",token));
});
test("useful errors do not expose credential values",()=>{
 assert.match(pairingError(new HTTPError(404)),/Dépôt introuvable/);
 assert.match(pairingError(new HTTPError(401)),/expiré/);
 assert.match(pairingError(new HTTPError(403)),/Read and write/);
});
