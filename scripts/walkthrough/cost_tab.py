"""The "What a call costs" tab: stations, calculator, comparison table (HTML + CSS + JS)."""

NOTE = "Approximate, December 2026 list prices; check each provider's pricing page."

STATIONS = [
    ("phone", "Phone line", "Twilio", "Billed per minute the call is connected.", "~$0.0085/min"),
    ("listen", "Listen", "Speech to text", "Billed per minute of caller audio streamed. We stream the whole call, even while the bot talks.", "~$0.0077/min"),
    ("think", "Think", "The LLM", "Billed per token. The whole conversation is re-read on every turn, so cost grows with call length.", "~$0.004/min, growing"),
    ("speak", "Speak", "Text to speech", "Billed per minute of the bot's speech (or per character). Silence costs nothing.", "~$0.025/min of bot speech"),
    ("other", "Small items", "After and around", "A summary after the call is one extra LLM call. The server costs little. ngrok is free in development.", "~$0.001 + $0.001/min"),
]


def stations_html():
    out = ""
    for i, (k, t, sub, what, price) in enumerate(STATIONS):
        arrow = '<span class="stn-arr" aria-hidden="true"></span>' if i < 4 else ""
        out += (f'<div class="stn k-{k} rv" style="--i:{i}"><b>{t}</b><span class="stn-sub">{sub}</span>'
                f'<p>{what}</p><em>{price}</em>{arrow}</div>')
    return f'<div class="stations">{out}</div>'


def sel(ident, opts):
    o = "".join(f'<option value="{v}">{t}</option>' for v, t in opts)
    return f'<select id="{ident}" class="csel">{o}</select>'


def panel_body(head, say):
    phone = [("0.0085", "Twilio phone call (US inbound): $0.0085/min"), ("0", "Browser (WebRTC, no phone): $0/min"),
             ("0.011", "Twilio + call recording: $0.011/min")]
    listen = [("0.0077", "Deepgram Nova-3 streaming (ours): $0.0077/min"), ("0.0025", "AssemblyAI streaming: $0.0025/min")]
    think = [("0.004", "Small “mini” model (ours): $0.004/min"), ("0.03", "Mid-size model: $0.03/min"), ("0.06", "Top model: $0.06/min")]
    speak = [("0.025", "Cartesia (ours): $0.025/min"), ("0.015", "OpenAI TTS: $0.015/min"), ("0.08", "ElevenLabs: $0.08/min")]
    calc = f'''
<div class="calc">
 <div class="card pad ctl">
  <div class="presets"><button type="button" class="btn pre" data-p="class">Our class agent</button>
   <button type="button" class="btn pre" data-p="cheap">Cheapest (browser, AssemblyAI, mini, OpenAI TTS)</button>
   <button type="button" class="btn pre" data-p="premium">Premium voice (top model + ElevenLabs)</button></div>
  <label class="sl"><span>Call length <b id="v-len">3 min</b></span><input id="in-len" type="range" min="1" max="60" step="1" value="3"></label>
  <label class="sl"><span>Bot talks (share of the call) <b id="v-bot">40%</b></span><input id="in-bot" type="range" min="10" max="90" step="5" value="40"></label>
  <label class="fl"><span class="dot d-phone"></span>Phone{sel("s-phone", phone)}</label>
  <label class="fl"><span class="dot d-listen"></span>Listen{sel("s-listen", listen)}</label>
  <label class="fl"><span class="dot d-think"></span>Think{sel("s-think", think)}</label>
  <label class="fl"><span class="dot d-speak"></span>Speak{sel("s-speak", speak)}</label>
  <p class="tiny">After the call: summary $0.001 per call. Server: $0.001/min. Think: about 4 turns a minute; cost = rate × minutes × (1 + minutes/30), to show the growing context. Prompt caching and summarising can cut this roughly in half.</p>
 </div>
 <div class="card pad out" aria-live="polite">
  <div class="big"><span id="o-total">$0.096</span><small>for this call</small></div>
  <div class="mini-row"><div><b id="o-pm">$0.032</b><small>per minute, on average</small></div><div><b id="o-1k">$96</b><small>per 1,000 calls</small></div><div><b id="o-hr">$1.92</b><small>for one hour of calls</small></div></div>
  <div class="bar" id="o-bar" role="img" aria-label="Share of cost per stage"></div>
  <ul class="legend2" id="o-leg"></ul>
 </div>
</div>'''
    table = '''
<div class="card pad"><h3 class="h3">Same maths, three set-ups</h3>
 <div class="tb"><table class="blocks cmp"><thead><tr><th>Set-up</th><th class="r">3-minute support call</th><th class="r">1-hour interview</th><th class="r">Per minute (3 min)</th></tr></thead>
 <tbody id="cmp-body"></tbody></table></div>
 <p class="tiny">Both columns use the sliders' Bot talks % (shown above). Every number comes from the same calculator code.</p></div>'''
    take = '''
<div class="card pad take"><h3 class="h3">Three things to remember</h3><ul>
 <li class="rv" style="--i:0"><b>The LLM line grows with call length.</b> The whole conversation is re-read on every turn, so a long call costs more than the same minutes split into short calls.</li>
 <li class="rv" style="--i:1"><b>The voice choice is the biggest swing.</b> Going from Cartesia to a premium voice changes the bill more than any other single choice.</li>
 <li class="rv" style="--i:2"><b>A human agent costs about $0.50 to $1.50 per minute.</b> Even the premium set-up is a small fraction of that.</li></ul></div>'''
    return (head + say +
            f'<p class="approx">{NOTE}</p>'
            '<div class="card pad"><h3 class="h3">Where the money goes in one call</h3>' + stations_html() + '</div>' +
            calc + table + take)


CSS = r"""
.approx{margin:6px 0 0;font-size:.8rem;color:var(--mute);border-left:3px solid var(--line);padding-left:10px}
.stations{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:22px}
.stn{position:relative;border:2px solid var(--line);border-radius:14px;padding:10px 12px;background:var(--panel2);min-width:0}
.stn b{display:block;font-family:"Bricolage Grotesque",sans-serif;font-size:1.05rem}
.stn-sub{display:block;font-size:.72rem;color:var(--mute);margin-bottom:4px}
.stn p{margin:0 0 6px;font-size:.8rem;line-height:1.35}
.stn em{font-style:normal;font-weight:700;font-size:.78rem;font-variant-numeric:tabular-nums}
.stn.k-phone{border-color:var(--mute)}.stn.k-listen{border-color:var(--listen)}.stn.k-think{border-color:var(--think)}.stn.k-speak{border-color:var(--speak)}.stn.k-other{border-style:dashed}
.stn.k-listen em{color:var(--listen)}.stn.k-think em{color:var(--think)}.stn.k-speak em{color:var(--speak)}
.stn-arr{position:absolute;right:-17px;top:30px;border:6px solid transparent;border-left:9px solid var(--mute);border-right:0}
.calc{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;align-items:start}
.ctl,.out{margin:14px 0}
.presets{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}
.btn.pre{padding:6px 12px;font-size:.78rem;font-weight:600}
.btn.pre.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.sl{display:block;margin:10px 0}.sl span{display:flex;justify-content:space-between;font-size:.9rem}
.sl b{font-variant-numeric:tabular-nums}
.sl input{width:100%;accent-color:var(--speak)}
.fl{display:grid;grid-template-columns:14px 4.5em minmax(0,1fr);align-items:center;gap:8px;margin:8px 0;font-weight:700;font-size:.9rem}
.csel{width:100%;min-width:0;font:inherit;font-size:.8rem;font-weight:400;padding:6px 8px;border-radius:8px;border:1.5px solid var(--line);background:var(--panel);color:var(--ink)}
.dot{width:12px;height:12px;border-radius:50%;background:var(--mute)}
.d-listen,.sg-listen{background:var(--listen)}.d-think,.sg-think{background:var(--think)}.d-speak,.sg-speak{background:var(--speak)}.d-phone,.sg-phone{background:var(--mute)}
.sg-other{background:color-mix(in srgb,var(--mute) 35%,var(--panel))}
.big{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.big span{font-family:"Bricolage Grotesque",sans-serif;font-weight:800;font-size:clamp(2.4rem,6vw,3.6rem);line-height:1;font-variant-numeric:tabular-nums;color:var(--speak)}
.big small,.mini-row small{color:var(--mute);font-size:.8rem}
.mini-row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:14px 0}
.mini-row b{display:block;font-size:1.25rem;font-variant-numeric:tabular-nums}
.bar{display:flex;height:30px;border-radius:8px;overflow:hidden;border:1px solid var(--line);background:var(--panel2)}
.bar i{display:block;height:100%;min-width:0;transition:flex-grow .5s ease}
.legend2{list-style:none;margin:10px 0 0;padding:0;display:grid;gap:4px;font-size:.84rem}
.legend2 li{display:grid;grid-template-columns:14px minmax(0,1fr) auto auto;gap:8px;align-items:center;font-variant-numeric:tabular-nums}
.legend2 .pc{color:var(--mute);min-width:3em;text-align:right}
.cmp th.r,.cmp td.r{text-align:right;font-variant-numeric:tabular-nums}
.cmp td{font-size:.9rem}
.cmp tr.cur td{background:color-mix(in srgb,var(--speak) 8%,transparent)}
.take ul{margin:0;padding-left:1.2em;display:grid;gap:8px}
@media (max-width:980px){.stations{grid-template-columns:minmax(0,1fr)}.stn-arr{display:none}.calc{grid-template-columns:minmax(0,1fr)}}
@media (max-width:520px){.mini-row{grid-template-columns:1fr 1fr}.fl{grid-template-columns:12px 3.6em minmax(0,1fr)}}
"""

JS = r"""
/* ---------- cost calculator ---------- */
(function(){
  var $=function(s){return document.querySelector(s)};
  var PRE={class:{phone:'0.0085',listen:'0.0077',think:'0.004',speak:'0.025'},
           cheap:{phone:'0',listen:'0.0025',think:'0.004',speak:'0.015'},
           premium:{phone:'0.0085',listen:'0.0077',think:'0.06',speak:'0.08'}};
  var NAMES={class:'Our class agent',cheap:'Cheapest',premium:'Premium voice'};
  var SUMMARY=0.001,SERVER=0.001;
  function money(x){return x<1?'$'+x.toFixed(3):'$'+x.toFixed(2)}
  function calc(c,min,botPct){
    var phone=c.phone*min, listen=c.listen*min, think=c.think*min*(1+min/30), speak=c.speak*min*botPct/100, other=SUMMARY+SERVER*min;
    var parts=[['phone','Phone line',phone],['listen','Listen',listen],['think','Think',think],['speak','Speak',speak],['other','Summary and server',other]];
    return {parts:parts,total:phone+listen+think+speak+other};
  }
  var len=$('#in-len'),bot=$('#in-bot'),sp=$('#s-phone'),sl=$('#s-listen'),st=$('#s-think'),ss=$('#s-speak');
  function cfg(){return {phone:+sp.value,listen:+sl.value,think:+st.value,speak:+ss.value}}
  function same(a,b){return a.phone==b.phone&&a.listen==b.listen&&a.think==b.think&&a.speak==b.speak}
  function render(){
    var m=+len.value,b=+bot.value,c=cfg(),r=calc(c,m,b);
    $('#v-len').textContent=m+(m===1?' min':' min');$('#v-bot').textContent=b+'%';
    $('#o-total').textContent=money(r.total);$('#o-pm').textContent=money(r.total/m);
    $('#o-1k').textContent=money(r.total*1000);$('#o-hr').textContent=money(r.total/m*60);
    var bar=$('#o-bar'),leg=$('#o-leg');bar.innerHTML='';leg.innerHTML='';
    r.parts.forEach(function(p){
      var i=document.createElement('i');i.className='sg-'+p[0];i.style.flex=(p[2]/r.total*100)+' 1 0';i.title=p[1]+' '+money(p[2]);bar.appendChild(i);
      var li=document.createElement('li');li.innerHTML='<span class="dot sg-'+p[0]+'"></span><span>'+p[1]+'</span><b>'+money(p[2])+'</b><span class="pc">'+Math.round(p[2]/r.total*100)+'%</span>';leg.appendChild(li);
    });
    var cur=null;Object.keys(PRE).forEach(function(k){if(same(c,{phone:+PRE[k].phone,listen:+PRE[k].listen,think:+PRE[k].think,speak:+PRE[k].speak}))cur=k});
    Array.prototype.forEach.call(document.querySelectorAll('.btn.pre'),function(btn){btn.classList.toggle('on',btn.dataset.p===cur)});
    var tb=$('#cmp-body');tb.innerHTML='';
    Object.keys(PRE).forEach(function(k){
      var cc={phone:+PRE[k].phone,listen:+PRE[k].listen,think:+PRE[k].think,speak:+PRE[k].speak};
      var a=calc(cc,3,b).total,h=calc(cc,60,b).total,tr=document.createElement('tr');if(k===cur)tr.className='cur';
      tr.innerHTML='<td><b>'+NAMES[k]+'</b></td><td class="r">'+money(a)+'</td><td class="r">'+money(h)+'</td><td class="r">'+money(a/3)+'</td>';tb.appendChild(tr);
    });
  }
  function apply(k){var p=PRE[k];sp.value=p.phone;sl.value=p.listen;st.value=p.think;ss.value=p.speak;render()}
  [len,bot,sp,sl,st,ss].forEach(function(el){el.addEventListener('input',render);el.addEventListener('change',render)});
  Array.prototype.forEach.call(document.querySelectorAll('.btn.pre'),function(btn){btn.onclick=function(){apply(btn.dataset.p)}});
  apply('class');
  window.__costDefault=function(){return calc(PRE.class,3,40)};
})();
"""
