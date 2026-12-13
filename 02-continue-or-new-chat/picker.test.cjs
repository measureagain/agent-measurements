// Run reviewed completions in an offline Firefox page. No real filesystem picker.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {createRequire} = require('node:module');
const local = createRequire(path.resolve('package.json'));
const {firefox} = local('playwright');
async function bundle(answer) {
  const {rolldown} = await import(local.resolve('rolldown'));
  const entry = path.resolve('virtual-picker.tsx');
  const code = `
    import React, {useState,useEffect} from 'react';
    import {createRoot} from 'react-dom/client';
    const Button='button',NativeSelect='select',NativeSelectOption='option',providerName=p=>p;
    ${answer.replace(/^\s*```\w*\s*|\s*```\s*$/g,'')}
    window.created=[];
    createRoot(document.querySelector('main')).render(<Header defaultCwd="/initial" session={null}
      providers={['first','second']} onNew={(...args)=>window.created.push(args)}/>);
  `;
  const build = await rolldown({input:entry,transform:{define:{'process.env.NODE_ENV':'"production"'}},
    plugins:[{name:'fixture',resolveId(id){if(id===entry)return entry},load(id){if(id===entry)return code}}]});
  try {return (await build.generate({format:'iife',name:'fixture'})).output[0].code} finally {await build.close()}
}
async function test(browser,mode) {
  const {answer}=JSON.parse(fs.readFileSync(path.join(process.argv[2],'picker-trial',mode+'.json'),'utf8'));
  const script=await bundle(answer);
  const page=await browser.newPage();
  page.setDefaultTimeout(3000);
  try {
    await page.route('**/*',r=>r.fulfill({contentType:'text/html',body:'<main></main>'}));
    await page.goto('https://fixture.invalid/');
    await page.evaluate(()=>{
      window.calls=[];
      window.fetch=async(url,init)=>{
        const u=new URL(url,location.href);
        calls.push([u.pathname,init.method,u.searchParams.get('start')]);
        if(window.statusCode===0) throw Error('offline');
        return new Response(statusCode===204?null:JSON.stringify({path:'/chosen'}),{status:statusCode});
      };
    });
    await page.addScriptTag({content:script});
    const field=page.getByLabel('Folder',{exact:true});
    await field.waitFor();
    assert.equal(await field.inputValue(),'/initial');
    await page.getByLabel('Provider').selectOption('second');
    const typed='/a & b/#test';
    await field.fill(typed);
    for(const status of [204,500,0,200]){
      await page.evaluate(v=>window.statusCode=v,status);
      await page.getByRole('button',{name:'Browse'}).click();
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))));
      assert.deepEqual(await page.evaluate(()=>calls.at(-1)),['/api/pick-folder','POST',typed]);
      assert.equal(await field.inputValue(),status===200?'/chosen':typed);
      assert.deepEqual(await page.evaluate(()=>created),[]);
    }
    assert.equal(await page.evaluate(()=>calls.length),4);
    await page.getByRole('button',{name:'New chat'}).click();
    assert.deepEqual(await page.evaluate(()=>created),[['/chosen','second']]);
    console.log(mode,'pass');
  } finally {await page.close()}
}
(async()=>{
  const browser=await firefox.launch();
  try {
    for(const mode of ['note','full','fresh']) {
      try {await test(browser,mode)} catch(e){console.error(mode,e.message.slice(0,240));process.exitCode=1}
    }
  } finally {await browser.close()}
})();
