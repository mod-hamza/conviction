import {chromium} from 'playwright'
import assert from 'node:assert/strict'
const browser=await chromium.launch({executablePath:process.env.PW_BIN||undefined,args:['--enable-unsafe-swiftshader']})
try{
 const page=await browser.newPage({viewport:{width:1366,height:768},reducedMotion:'reduce'})
 page.on('pageerror',e=>console.error(e))
 await page.goto('http://127.0.0.1:'+(process.env.PORT||3210))
 await page.locator('canvas[style*="opacity: 1"]').waitFor()
 const btn=name=>page.getByRole('button',{name,exact:true}).click()
 await btn('Start narrated tour')
 const clip=page.locator('audio')
 await page.waitForTimeout(1200)
 console.log('audio',await clip.evaluate(v=>[v.currentTime,v.paused,v.readyState,v.error?.message]))
 await page.waitForFunction(()=>document.querySelector('audio').currentTime>0.15,null,{timeout:7000})
 await btn('Pause tour')
 await btn('Resume tour')
 for(const [when,hash] of [[7,'signals'],[14,'signals'],[24,'trade'],[30,'risk'],[42,'results'],[49,'chance'],[58,'proof'],[64,'proof'],[70,'finish']]){
  await clip.evaluate((v,t)=>{v.currentTime=t},when)
  await page.waitForURL('**/#'+hash,{timeout:7000})
  await page.waitForTimeout(300)
  console.log(when,hash,await page.locator('h1').innerText())
  if(when===64)await page.getByText('Remove the bug').waitFor()
 }
 await btn('Exit tour')
 await btn('Restart')
 assert.ok(page.url().endsWith('#hello'))
 console.log('PASS')
}finally{await browser.close()}
