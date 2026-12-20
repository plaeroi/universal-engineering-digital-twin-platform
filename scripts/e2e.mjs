import {chromium} from '../frontend/node_modules/playwright/index.mjs';
import {writeFile,mkdir} from 'node:fs/promises';
import {performance} from 'node:perf_hooks';
import {fileURLToPath} from 'node:url';

const base=process.env.UEDTP_UI_URL??'http://127.0.0.1:5173';
const browser=await chromium.launch({headless:true});
const page=await browser.newPage({viewport:{width:1440,height:1080}});
page.setDefaultTimeout(10000);
const errors=[];
page.on('pageerror',error=>errors.push(error.message));
const steps=[];
const chartTimings=[];
async function step(name,fn){const start=performance.now();await fn();steps.push({name,milliseconds:performance.now()-start});}
const name=`Browser acceptance ${Date.now()}`;
try{
 await step('Load real frontend and API',async()=>{await page.goto(base);await page.locator('.connection').filter({hasText:'API connected'}).waitFor();});
 await step('Create persisted thermal twin',async()=>{
  await page.getByRole('button',{name:'Twin Registry',exact:false}).click();
  await page.getByLabel('Asset name',{exact:true}).fill(name);
  await page.getByRole('combobox',{name:/Mathematical model/}).selectOption('thermal');
  await page.getByRole('button',{name:'Create twin',exact:true}).click();
  await page.getByRole('heading',{name:'Twin Workspace',exact:true}).waitFor();
  await page.getByRole('status').filter({hasText:'Twin created'}).waitFor();
 });
 await step('Ingest seeded synthetic observations and estimate',async()=>{
  await page.getByRole('button',{name:'Observations',exact:false}).first().click();
  await page.getByRole('button',{name:'Generate synthetic batch',exact:true}).click();
  await page.getByRole('status').filter({hasText:'30 observations submitted'}).waitFor();
  await page.getByRole('button',{name:'Estimate pending observations',exact:true}).click();
  await page.getByRole('status').filter({hasText:'Estimation complete'}).waitFor();
 });
 await step('Forecast and render uncertainty chart',async()=>{
  await page.getByRole('button',{name:'Predictions',exact:false}).click();
  await page.getByRole('button',{name:'Generate forecast',exact:false}).click();
  await page.getByRole('status').filter({hasText:'forecast points generated'}).waitFor();
  await page.getByRole('heading',{name:'Forecast points',exact:true}).waitFor();
  await page.locator('.recharts-surface').first().waitFor();
 });
 await step('Inspect actual residual diagnostics',async()=>{
  await page.getByRole('button',{name:'Diagnostics',exact:false}).click();
  await page.getByText('INNOVATION RMSE',{exact:true}).waitFor();
  const diagnostic=JSON.parse(await page.locator('pre').innerText());
  if(diagnostic.count!==30||!(diagnostic.rmse>0))throw Error('Expected 30 nonzero real innovations');
 });
 await step('Replay, step and reload persisted state',async()=>{
  await page.getByRole('button',{name:'Historical Replay',exact:false}).click();
  await page.getByRole('button',{name:'Verify deterministic replay',exact:true}).click();
  await page.getByText('Replay matched persisted state history.',{exact:true}).waitFor();
  await page.getByRole('button',{name:'Step backward',exact:true}).click();
  if(await page.getByLabel('History timeline').inputValue()!=='29')throw Error('Replay step did not inspect stored state');
  await page.getByRole('button',{name:'Play replay',exact:true}).click();
  await page.getByRole('button',{name:'Pause replay',exact:true}).click();
  await page.reload();await page.locator('.connection').filter({hasText:'API connected'}).waitFor();
  await page.getByRole('button',{name:'Twin Registry',exact:false}).click();
  await page.getByText(name,{exact:true}).waitFor();
 });
 await step('Render responsive actual workspace',async()=>{
  await page.getByRole('button',{name:`Open ${name}`,exact:true}).click();
  await page.getByRole('heading',{name:'Twin Workspace',exact:true}).waitFor();
  await page.locator('.recharts-surface').first().waitFor();
  await mkdir(new URL('../docs/screenshots/',import.meta.url),{recursive:true});
  await page.screenshot({path:fileURLToPath(new URL('../docs/screenshots/workspace.png',import.meta.url)),fullPage:true});
  await page.setViewportSize({width:390,height:844});
  await page.getByRole('heading',{name:'Twin Workspace',exact:true}).waitFor();
  const layout=await page.evaluate(()=>({width:innerWidth,content:document.documentElement.scrollWidth}));
  if(layout.content>layout.width+2)throw Error(`Mobile page overflows ${JSON.stringify(layout)}`);
 });
 await step('Measure persisted chart mount and two animation frames',async()=>{
  await page.setViewportSize({width:1440,height:1080});
  for(let index=0;index<7;index++){
   await page.getByRole('button',{name:'Diagnostics',exact:false}).click();
   const started=performance.now();
   await page.getByRole('button',{name:'Twin Workspace',exact:false}).click();
   await page.locator('.recharts-surface').first().waitFor();
   await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
   chartTimings.push(performance.now()-started);
  }
 });
 if(errors.length)throw Error(`Browser errors: ${errors.join('; ')}`);
 const result={status:'PASS',base,steps,browserErrors:errors,chart_navigation_render_ms:{samples:chartTimings,median:[...chartTimings].sort((a,b)=>a-b)[3],interpretation:'31 persisted states; navigation, chart mount, two frames and browser automation overhead; not an isolated renderer microbenchmark'}};
 await writeFile(new URL('../docs/e2e-results.json',import.meta.url),JSON.stringify(result,null,2)+'\n');
 console.log(JSON.stringify(result,null,2));
}catch(error){console.error('Completed steps:',JSON.stringify(steps));console.error('Browser errors:',JSON.stringify(errors));console.error((await page.locator('body').innerText()).slice(0,8000));throw error;}finally{await browser.close();}
