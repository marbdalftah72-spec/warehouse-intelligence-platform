let lang = "ar";
const T = {
  ar:{policy:"السياسة",cost:"التكلفة الكلية",fill:"نسبة تلبية الطلب ٪",lost:"مبيعات مفقودة",orders:"طلبات الشراء",avgInv:"متوسط المخزون",turn:"دوران المخزون",scenario:"السيناريو",running:"جارٍ التشغيل…",best:"الأفضل تكلفة",fillCard:"نسبة تلبية الطلب",costCard:"تكلفة أفضل سياسة",ordersCard:"طلبات شراء",lostCard:"وحدات مفقودة"},
  en:{policy:"Policy",cost:"Total cost",fill:"Fill rate %",lost:"Lost sales",orders:"Purchase orders",avgInv:"Avg inventory",turn:"Turnover",scenario:"Scenario",running:"Running…",best:"Lowest cost",fillCard:"Fill rate",costCard:"Best policy cost",ordersCard:"Purchase orders",lostCard:"Lost units"}
};
const $ = id => document.getElementById(id);
function setLang(next){
  lang = next;
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  document.querySelectorAll("[data-ar]").forEach(el => el.textContent = el.dataset[lang]);
  $("langBtn").textContent = lang === "ar" ? "English" : "العربية";
}
$("langBtn").onclick = () => setLang(lang === "ar" ? "en" : "ar");

function drawChart(rows){
  const c = $("costChart"), ctx = c.getContext("2d");
  ctx.clearRect(0,0,c.width,c.height);
  const max = Math.max(...rows.map(r=>r.total_cost));
  const bw = c.width/(rows.length*1.6);
  rows.forEach((r,i)=>{
    const h = (r.total_cost/max)*(c.height-90);
    const x = 60+i*bw*1.6, y = c.height-50-h;
    ctx.fillStyle = i===0 ? "#22c55e" : "#3b82f6";
    ctx.fillRect(x,y,bw,h);
    ctx.fillStyle = "#e8eef7"; ctx.font = "20px system-ui"; ctx.textAlign="center";
    ctx.fillText(r.policy, x+bw/2, c.height-18);
    ctx.fillText(Math.round(r.total_cost).toLocaleString(), x+bw/2, y-10);
  });
}
function renderBenchmark(rows){
  const t=T[lang];
  $("kpiCards").innerHTML = [
    [rows[0].policy, t.best],
    [rows[0].total_cost.toLocaleString(), t.costCard],
    [rows[0].fill_rate_pct+"%", t.fillCard],
    [rows[0].orders_placed, t.ordersCard],
    [rows[0].lost_sales_units, t.lostCard],
  ].map(([v,l])=>`<div class="card"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
  $("policyTable").querySelector("thead").innerHTML =
    `<tr><th>${t.policy}</th><th>${t.cost}</th><th>${t.fill}</th><th>${t.lost}</th><th>${t.orders}</th><th>${t.avgInv}</th><th>${t.turn}</th></tr>`;
  $("policyTable").querySelector("tbody").innerHTML = rows.map((r,i)=>
    `<tr class="${i===0?"best":""}"><td>${r.policy}</td><td>${r.total_cost.toLocaleString()}</td><td>${r.fill_rate_pct}</td><td>${r.lost_sales_units}</td><td>${r.orders_placed}</td><td>${r.avg_inventory_units}</td><td>${r.inventory_turnover}</td></tr>`).join("");
  drawChart(rows);
}
async function runBenchmark(){
  $("status").textContent = T[lang].running;
  const rows = await (await fetch("/api/benchmark")).json();
  $("status").textContent = "";
  renderBenchmark(rows);
}
$("runBtn").onclick = runBenchmark;
$("scenarioBtn").onclick = async () => {
  const t=T[lang];
  const rows = await (await fetch("/api/scenarios")).json();
  $("scenarioTable").querySelector("thead").innerHTML =
    `<tr><th>${t.scenario}</th><th>${t.policy}</th><th>${t.cost}</th><th>${t.fill}</th><th>${t.lost}</th></tr>`;
  $("scenarioTable").querySelector("tbody").innerHTML = rows.map(r=>
    `<tr><td>${r.scenario}</td><td>${r.policy}</td><td>${r.total_cost.toLocaleString()}</td><td>${r.fill_rate_pct}</td><td>${r.lost_sales_units}</td></tr>`).join("");
};
$("forecastBtn").onclick = async () => {
  const series = $("seriesInput").value.split(/[,\s]+/).filter(Boolean).map(Number);
  const res = await fetch("/api/forecast",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({series,horizon:14})});
  $("forecastOut").textContent = JSON.stringify(await res.json(),null,2);
};
$("seriesInput").value = Array.from({length:60},(_,i)=>Math.round(20+6*Math.sin(i/7*6.28)+i*0.08)).join(",");
runBenchmark();
