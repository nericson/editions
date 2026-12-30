"use strict";
const $=s=>document.querySelector(s), all=s=>Array.from(document.querySelectorAll(s));
const {pages,subjects}=JSON.parse($("#data").textContent);
const labels={de:"German",en:"English",scan:"Facsimile"};
const sections=[[15,"After the War"],[17,"I. The Source of the Church’s Life"],[17,"The Word alone",1],[20,"The need for renewal",1],[34,"How renewal comes",1],[43,"II. Reason and Revelation"],[53,"III. The Church Brought to Completion"],[53,"The goal of God’s ways",1]];
const small=matchMedia("(max-width:735px)"), narrow=matchMedia("(max-width:1190px)");
const available=Object.keys(labels), dialog=$("#dialog"), box=$("#box");
const esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const text=s=>s.replaceAll('<span class="break"></span>'," ").replaceAll(/<\/?em>/g,"").replaceAll("&lt;","<").replaceAll("&gt;",">").replaceAll("&amp;","&");
let prefs={order:available,show:narrow.matches?["de","en"]:available,font:19,linked:true},current=15,focusId="",mobile="en",zoom=100,query="",last="";
try {
  const old=JSON.parse(localStorage.getItem("pieper-layout"));
  if(old && old.order.slice().sort().join()==="de,en,scan" && old.show.length && old.show.every(k=>available.includes(k))) prefs=old;
} catch {}
function save(){try{localStorage.setItem("pieper-layout",JSON.stringify(prefs))}catch{}}
function start(){return Number(location.hash.slice(2).split("-")[0])||15}
function go(n,id="",scroll=true){
  current=pages[n]?Number(n):15;
  focusId=(pages[current].find(b=>b.id===id)||{}).id||"";
  if(dialog.open)dialog.close();
  if(narrow.matches)$("#sidebar").hidden=true;
  const hash="#p"+(focusId||current);
  if(location.hash!==hash)location.hash=hash;
  last=hash;
  draw(scroll);
}
function fromUrl(){
  if(location.hash && location.hash===last)return;
  go(start(),location.hash.slice(2));
}
addEventListener("hashchange",fromUrl);
function toggleSide(){
  $("#sidebar").hidden=!$("#sidebar").hidden;
  $("#contents").setAttribute("aria-expanded",String(!$("#sidebar").hidden));
}
$("#sidebar").hidden=narrow.matches;
$("#contents").setAttribute("aria-label","Contents");
$("#contents").onclick=$("#hide").onclick=toggleSide;
$("#prev").onclick=()=>go(current-1);
$("#next").onclick=$("#continue").onclick=()=>go(current+1);
$("#page").innerHTML=Object.keys(pages).map(n=>'<option>'+n+'</option>').join("");
$("#page").onchange=e=>go(+e.target.value);
$("#match").onclick=()=>{prefs.linked=!prefs.linked;save();$("#match").setAttribute("aria-pressed",prefs.linked)};
$("#outline").innerHTML=sections.map(([n,label,sub],i)=>'<button class="'+(sub?'sub':'')+'" data-section="'+i+'">'+esc(label)+'<small>'+n+'</small></button>').join("");
all("[data-section]").forEach((el,i)=>el.onclick=()=>{
  const [n,label,sub]=sections[i];
  const target=pages[n].find(b=>b.k===(sub?"s":"h"));
  go(n,target?.id);
});
function mark(root,term){
  if(!term)return;
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),nodes=[];
  while(walker.nextNode())nodes.push(walker.currentNode);
  for(const node of nodes){
    let s=node.data,i=s.toLowerCase().indexOf(term.toLowerCase());
    if(i<0)continue;
    const frag=document.createDocumentFragment();
    while(i>=0){
      const m=document.createElement('mark');m.textContent=s.slice(i,i+term.length);
      frag.append(s.slice(0,i),m);s=s.slice(i+term.length);i=s.toLowerCase().indexOf(term.toLowerCase());
    }
    frag.append(s);node.replaceWith(frag);
  }
}
function pair(id,source=""){
  focusId=id;
  all("[data-id]").forEach(el=>{
    el.classList.toggle("paired",el.dataset.id===id);
    if(id && el.dataset.id===id && el.closest(".pane").id!==source)
      el.closest(".scroll").scrollTop=el.offsetTop-el.closest("article").offsetTop-10;
  });
  last="#p"+(id||current);
  if(location.hash!==last)history.replaceState(null,"",last);
}
function draw(scroll=false){
  const old=Object.fromEntries(all(".scroll").map(v=>[v.closest(".pane").id,[v.scrollTop,v.scrollLeft]]));
  const shown=small.matches?[mobile]:prefs.order.filter(k=>prefs.show.includes(k));
  document.documentElement.style.setProperty("--size",prefs.font+"px");
  $("#prev").disabled=current===15;$("#next").disabled=$("#continue").disabled=current===60;
  $("#page").value=String(current);
  $("#contents").setAttribute("aria-expanded",String(!$("#sidebar").hidden));
  $("#status").textContent="Scan "+(current-14)+" of 46"+(small.matches?"":"  ·  Printed page "+current);
  $("#match").hidden=shown.length===1;
  $("#match").setAttribute("aria-pressed",prefs.linked);
  const index=sections.findLastIndex(([n])=>n<=current);
  all("[data-section]").forEach((b,i)=>{if(i===index)b.setAttribute("aria-current","location");else b.removeAttribute("aria-current")});
  $("#mobile").innerHTML=available.map(k=>'<button data-tab="'+k+'" aria-pressed="'+(mobile===k)+'">'+labels[k]+'</button>').join("");
  all("[data-tab]").forEach(b=>b.onclick=()=>{mobile=b.dataset.tab;draw(true)});
  $("#panes").innerHTML=shown.map((k,i)=>{
    const controls=(i?'<button data-move="-1" aria-label="Move '+labels[k]+' left">←</button>':'')+(i<shown.length-1?'<button data-move="1" aria-label="Move '+labels[k]+' right">→</button>':'');
    const tools=k==="scan"?'<button id="out" aria-label="Zoom out">−</button><button class="fit" id="fit" title="Fit width">'+zoom+'%</button><button id="in" aria-label="Zoom in">+</button><a href="facsimiles/p'+current+'.webp" target="_blank" rel="noopener" aria-label="Open full image">Open</a>':'';
    const body=k==="scan"?'<div tabindex="0" class="scroll photo"><img src="facsimiles/p'+current+'.webp" style="width:'+zoom+'%" alt="German original, printed page '+current+'"></div>':
      '<div class="scroll" tabindex="0"><article lang="'+k+'">'+pages[current].map(b=>'<p class="'+b.k+'" data-id="'+b.id+'">'+b[k]+'</p>').join("")+'</article></div>';
    return '<section id="'+k+'" class="pane '+k+'" aria-label="'+labels[k]+'"><div class="rail"><h2>'+labels[k]+'</h2><div>'+tools+controls+'</div></div>'+body+'</section>';
  }).join("");
  all("[data-move]").forEach(b=>b.onclick=()=>{
    const a=b.closest(".pane").id,other=shown[shown.indexOf(a)+Number(b.dataset.move)];
    const order=prefs.order.slice(),i=order.indexOf(a),j=order.indexOf(other);
    [order[i],order[j]]=[order[j],order[i]];prefs.order=order;save();draw();
  });
  if($("#fit")){
    const change=z=>{zoom=Math.min(400,Math.max(75,z));$(".photo img").style.width=zoom+"%";$("#fit").textContent=zoom+"%"};
    $("#in").onclick=()=>change(zoom+25);$("#out").onclick=()=>change(zoom-25);$("#fit").onclick=()=>change(100);
    $(".photo img").onclick=()=>change(zoom===100?180:100);
  }
  all("[data-id]").forEach(b=>b.onclick=()=>{
    if(getSelection().toString())return;
    pair(focusId===b.dataset.id?"":b.dataset.id,b.closest(".pane").id);
  });
  if(query)all("article").forEach(a=>mark(a,query));
  if(!scroll)all(".scroll").forEach(v=>{const pos=old[v.closest(".pane").id];if(pos)v.scrollTo(pos[1],pos[0])});
  if(focusId){
    if(scroll)pair(focusId);
    else all("[data-id]").forEach(b=>b.classList.toggle("paired",b.dataset.id===focusId));
    if(query && scroll)all(".scroll").forEach(v=>v.querySelector(".paired mark")?.scrollIntoView({block:"center"}));
  }
  let primary;
  all(".scroll").forEach(v=>{
    for(const ev of ["pointerenter","touchstart","wheel","focusin","keydown"])v.addEventListener(ev,()=>primary=v,{passive:true});
    v.onscroll=()=>{
      if(!prefs.linked||primary!==v)return;
      const y=v.scrollTop/Math.max(v.scrollHeight-v.clientHeight,1);
      for(const o of all(".scroll"))if(o!==v)o.scrollTop=y*Math.max(0,o.scrollHeight-o.clientHeight);
    };
  });
}
function tool(name){
  $("#dt").textContent=({search:"Search both texts",index:"Subject index",about:"About this edition",cite:"Cite this passage",view:"Reading settings",more:"Reader tools"})[name];
  box.innerHTML="";
  if(name==="search"){
    box.innerHTML='<input type="search" id="find" placeholder="A word or phrase in English or German" aria-label="Full text search"><small id="total" aria-live="polite"></small><div id="hits"></div>';
    const field=$("#find");field.value=query;
    const search=()=>{
      query=field.value.trim();let rows=[];
      if(query){
        for(const [n,blocks] of Object.entries(pages)){
          for(const block of blocks)for(const k of ["de","en"]){
            const s=text(block[k]),i=s.toLowerCase().indexOf(query.toLowerCase());
            if(i<0)continue;
            const excerpt=(i>60?"…":"")+s.slice(Math.max(0,i-60),i+query.length+83)+(s.length>i+query.length+83?"…":"");
            rows.push('<button class="result" data-hit="'+block.id+'" data-lang="'+k+'"><small>'+labels[k]+' · p. '+n+'</small><span>'+esc(excerpt)+'</span></button>');
          }
        }
      }
      $("#total").textContent=query?rows.length+" matching passage"+(rows.length===1?"":"s"):"Search all 46 pages. Results link to the corresponding passage.";
      $("#hits").innerHTML=rows.join("");
      all("[data-hit]").forEach(b=>{mark(b.querySelector("span"),query);b.onclick=()=>{
        const k=b.dataset.lang;mobile=k;
        if(!prefs.show.includes(k))prefs.show.push(k);
        go(+b.dataset.hit.split("-")[0],b.dataset.hit);
      }});
    };
    field.oninput=search;search();field.autofocus=true;
  }else if(name==="index"){
    box.innerHTML='<input id="subject" type="search" aria-label="Filter subjects" placeholder="Filter subjects"><small>Choose a printed page to open it.</small><div id="topics"></div>';
    let field=$("#subject");
    field.oninput=()=>{
      const list=Object.entries(subjects).filter(([label])=>label.toLowerCase().includes(field.value.trim().toLowerCase()));
      $("#topics").innerHTML=list.map(([label,locations])=>'<div class="entry">'+esc(label)+'<span>'+locations.map(n=>'<button data-page="'+n+'">'+n+'</button>').join("")+'</span></div>').join("")||"No matching subjects.";
      all("[data-page]").forEach(b=>b.onclick=()=>go(+b.dataset.page));
    };field.oninput();
  }else if(name==="view"){
    box.innerHTML='<div class="row"><strong>Text size</strong><button class="out" id="smaller" aria-label="Smaller text">A−</button><span id="pt">'+prefs.font+' px</span><button class="out" id="larger" aria-label="Larger text">A+</button></div>'+
    (small.matches?'<p>Use the German, English, and Facsimile tabs to switch panes.</p>':'<div class="row">'+available.map(k=>'<label><input type="checkbox" data-show="'+k+'" '+(prefs.show.includes(k)?"checked":"")+'>'+labels[k]+'</label>').join("")+'</div><p>Use the arrows in a pane heading to change its position. Select a paragraph to find its counterpart.</p>')+
    '<div class="row"><button id="reset" class="out">Reset layout</button><button id="done" class="solid">Done</button></div>';
    const resize=n=>{prefs.font=Math.max(15,Math.min(30,prefs.font+n));$("#pt").textContent=prefs.font+" px";save();draw()};
    $("#larger").onclick=()=>resize(1);$("#smaller").onclick=()=>resize(-1);
    all("[data-show]").forEach(v=>v.onchange=()=>{
      if(!all("[data-show]:checked").length){v.checked=true;return}
      prefs.show=all("[data-show]:checked").map(a=>a.dataset.show);save();draw();
    });
    $("#reset").onclick=()=>{prefs={order:available,show:narrow.matches?["de","en"]:available,font:19,linked:true};zoom=100;save();draw();tool("view")};
    $("#done").onclick=()=>dialog.close();
  }else if(name==="cite"){
    const url=location.protocol==="file:"?"https://nericson.github.io/editions/editions/pieper-reconstruction/parallel.html"+location.hash:location.href;
    box.innerHTML='<p>August Pieper, “Die wahre Rekonstruktion der Kirche,” New Ulm, Minnesota, August 1919, p. '+current+'. <i>The True Reconstruction of the Church</i>, digital reading edition, translated by GPT-Astra 6.3, version 1.1 (Editions, 2026).</p><textarea aria-label="Permanent link" readonly rows="3">'+esc(url)+'</textarea><div class="row"><button id="copy" class="solid">Copy link</button></div><small>Select a paragraph before citing to link directly to it. The English PDF has its own pagination.</small>';
    $("#copy").onclick=async()=>{try{await navigator.clipboard.writeText(url);$("#copy").textContent="Copied"}catch{$("textarea").select();$("#copy").textContent="Link selected"}};
  }else if(name==="about"){
    box.innerHTML=`<p><i>Die wahre Rekonstruktion der Kirche</i>, signed “Aug. Pieper,” survives here in a scan of printed pages 15–60. Pieper delivered the essay at the <a href="https://journaloftheology.org/jtheo_arch/jt-1982-vol-022-num-03.pdf#page=16">fifteenth biennial convention</a> of the Evangelical Lutheran Joint Synod of Wisconsin and Other States in New Ulm, Minnesota, in August 1919.</p>
    <p>This reading edition pairs a German transcription with a new English translation by GPT-Astra 6.3. The abbreviation ET at the first biblical citation identifies the English translation of Scripture as Pieper quotes or paraphrases it in German. The translation uses contemporary terms for the peoples he names.</p>
    <h3>Reading the pages</h3><p>Use the arrow keys to turn pages and / to search. Select a paragraph to align its counterpart. The German retains historical spellings and printed citations. Long s and ligatures are expanded, line endings joined, and emphasis represented selectively. A divided word belongs to the page on which it begins. The scans preserve the typography. The English supplies short headings for the introduction and three theses and divides long paragraphs for readability.</p>
    <h3>Editorial decisions</h3><p>On p. 22 the heavily inked word before “Hülfe, Errettung” is difficult to decipher. The transcription reads <i>Gutes</i>. On p. 32 both texts retain the printed year 1560, although Pieper’s chronology suggests about 1650.</p>
    <p>English references follow 1 Tim 6 for the German “2. Tim. 6” (p. 23), 1 Pet 4:11 for “1. Petr. 1, 4” (p. 26), Luke 10:7 for “Luk. 7” (p. 38), and Job 41:11 for the quotation numbered 41:2 (p. 48). Several verse ranges are expanded. The translation supplies missing closing quotation marks.</p>
    <p><a href="index.html">Download the texts and facsimiles</a></p>`;
  }else{
    box.innerHTML='<div class="list"><button data-tool="search">Search both texts</button><button data-tool="index">Subject index</button><button data-tool="cite">Cite this passage</button><button data-tool="about">About the edition</button><a href="'+esc($("header a.pdf").getAttribute("href"))+'">English PDF</a><a href="reading.html">Continuous English</a><a href="../../readers/index.html">All parallel readers</a></div>';
  }
  if(!dialog.open)dialog.showModal();dialog.scrollTop=0;
  (box.querySelector("input")||$("#close")).focus();
}
document.addEventListener("click",e=>{let b=e.target.closest("[data-tool]");if(b)tool(b.dataset.tool)});
$("#close").onclick=()=>dialog.close();
dialog.onclick=e=>{if(e.target===dialog)dialog.close()};
dialog.addEventListener("close",()=>{if(!query)all("mark").forEach(m=>m.replaceWith(m.textContent))});
document.addEventListener("keydown",e=>{
  if(dialog.open||e.target.matches("input,select,textarea")||e.altKey||e.ctrlKey||e.metaKey)return;
  if(e.key==="Escape"&&!$("#sidebar").hidden)toggleSide();
  if(e.key==="ArrowRight"&&current<60)go(current+1);
  if(e.key==="ArrowLeft"&&current>15)go(current-1);
  if(e.key==="/"){e.preventDefault();tool("search")}
});
small.onchange=()=>draw();
narrow.onchange=()=>{$("#sidebar").hidden=narrow.matches;draw()};
fromUrl();
