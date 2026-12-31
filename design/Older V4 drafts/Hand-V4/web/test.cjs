const {chromium}=require('playwright-core'),fs=require('fs'),{pathToFileURL}=require('url');
(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-unsafe-swiftshader','--disable-background-networking']});
 try{const p=await b.newPage({viewport:{width:1340,height:910}});p.on('pageerror',e=>console.error(e));p.on('console',m=>{if(m.type()=='error')console.log(m.text().slice(0,300))});
 await p.goto(pathToFileURL(process.cwd()+'/Hand-calculator.html').href);let wait=()=>p.waitForFunction(()=>document.body.dataset.ready==='yes',null,{timeout:30000});await wait();
 const measure=async(name)=>{await wait(); const flag=await p.locator('#flag').innerText();if((name==='legacy')!==flag.includes('Surface contact'))throw Error(name+flag);if(name==='index'&&(await p.locator('#gap').innerText()!=='0.12 mm'||await p.locator('#opp').innerText()!=='0.0°'))throw Error('Index regression');console.log(name,await p.locator('#flag,#gap,#base,#opp,#result,#status').allTextContents());if(['index','gauge','can','legacy','mobile'].includes(name))await p.screenshot({path:'results/'+name+'.png'})};
 await measure('index');for(const k of ['open','middle','can','gauge','legacy','index']){let t=Date.now();await p.click('[data-pose='+k+']');await measure(k);console.log(Date.now()-t)}
 await p.click('#stop');await p.waitForFunction(()=>!document.querySelector('#stop').disabled,null,{timeout:90000});await measure('stop');if(!(await p.locator('#status').innerText()).includes('30.4'))throw Error('Contact search changed')
 await p.click('#normals');await p.click('#isolate');await p.click('#focus');await p.setViewportSize({width:400,height:870});await p.waitForTimeout(500);await measure('mobile')
 } finally{await b.close()}
})()
