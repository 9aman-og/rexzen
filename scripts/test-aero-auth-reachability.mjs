import test from "node:test";
import assert from "node:assert/strict";
import {authReachable, authMessage} from "../apps/aero/auth-flow.js";

const host="https://auth.example.invalid";

test("reachability probes the hosted health path without account data",async()=>{
  const delivered=await authReachable(host,async (url, options)=>{
    assert.equal(url.href,host+"/auth/v1/health");
    assert.equal(options.credentials,"omit");
    assert.equal(options.method,"GET");
    assert.equal(options.mode,"no-cors");
    return {type:"opaque"};
  });
  assert.equal(delivered,true);
});

test("DNS failure leaves OAuth navigation disconnected and gives a clear message",async()=>{
  assert.equal(await authReachable(host,async()=>{throw new TypeError("failed to fetch");}),false);
  assert.match(authMessage("backend_unreachable"),/temporarily unavailable/);
});

test("a stalled connection fails within a bounded time",async()=>{
  assert.equal(await authReachable(host,()=>new Promise(()=>{}),8),false);
});
