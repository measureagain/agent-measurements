// Test reviewed TS replacements with a fake CLI. Never invoke a provider.
const fs = require('node:fs');
const path = require('node:path');
const {stripTypeScriptTypes} = require('node:module');
const vm = require('node:vm');
const root = process.argv[2];
const cases = [
  ['usage-advice', [], null, 'claude:claude-fast'],
  ['usage-advice', ['Claude 5h'], null, 'codex:codex'],
  ['handoff', ['Claude week'], null, 'codex:codex'],
  ['usage-advice', ['Claude week','Codex week'], null, 'gemini:gemini-fast'],
  ['handoff', ['Claude 5h','Codex week'], null, 'gemini:gemini-fast'],
  ['critique', [], 'gemini', 'gemini:gemini'],
  ['critique', ['Gemini week'], 'gemini', null],
  ['handoff', ['Claude 5h','Gemini 5h','Codex week'], null, null],
];
async function test(source) {
  const js = stripTypeScriptTypes((source.match(/```\w*\n([\s\S]*?)```/)?.[1] ?? source))  // a fenced block wins over prose around it
    .replace(/^import .*$/gm,'').replace(/^export /gm,'');
  const failures=[];
  for(const [i,[worker,low,runner,expected]] of cases.entries()) {
    const calls=[];
    const context = vm.createContext({tmpdir:()=>'.',process:{env:{}},
      execFile(cmd,args,opts,callback) {
        calls.push(args.at(-1));
        callback(null,'ok','');
        return {stdin:{on(){},end(){}}};
      }});
    const run = vm.runInContext(js+'\n;subscriptionChat',context,{timeout:1000});
    const quota = low.map(name=>({name,left:2}));
    const result = await run(worker,{quota},'sample',500,runner??undefined);
    if (result.by!==expected || (expected ? calls.length!==1 || calls[0]!==expected.split(':')[1] || result.answer!=='ok'
        : calls.length!==0 || !result.error)) failures.push(i+1);
  }
  return failures;
}
(async()=>{
  // An optional first word names the trial folder: claude, agentic or agentic-claude.
  const tag=fs.existsSync(path.join(root,`routing-${process.argv[3]}-trial`))?process.argv[3]:null;
  for(const mode of process.argv.slice(tag?4:3)){
    const source=mode==='before'?JSON.parse(fs.readFileSync(path.join(root,'routing-input.json'))).code:
      JSON.parse(fs.readFileSync(path.join(root,tag?`routing-${tag}-trial`:'routing-trial',mode+'.json'))).answer;
    const failures=await test(source);
    if(mode==="note" && failures.length && source.includes('"advice"')){
      const corrected=await test(source.replaceAll('"advice"','"usage-advice"'));
      console.log("Diagnostic only, corrected worker name:",cases.length-corrected.length,"of",cases.length);
    }
    console.log(mode,cases.length-failures.length,'of',cases.length,'failed checks',failures);
    if(failures.length)process.exitCode=1;
  }
})();
