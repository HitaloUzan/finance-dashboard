/* ============================= STATE ============================= */
const state = {
  salesFilters: { start:null, end:null, region:'Todas', category:'Todas', segment:'Todas' },
  churnFilters: { contract:'Todas', internet:'Todas' },
  growth: 8,
  salesFilterOptions: null,   // {months, regions, categories, segments}
  churnFilterOptions: null,   // {contracts, internets}
};
const charts = {}; // echarts instances by id

/* ============================= HELPERS ============================= */
const fmtBRL = v => new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL',maximumFractionDigits:0}).format(v||0);
const fmtNum = v => new Intl.NumberFormat('pt-BR',{maximumFractionDigits:0}).format(v||0);
const fmtPct = v => (isFinite(v) ? (v*100).toFixed(1) : '0.0') + '%';
const MONTHS_PT = ['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'];
function monthLabel(key){ const [y,m] = key.split('-'); return MONTHS_PT[parseInt(m,10)-1]+'/'+y.slice(2); }

function setChart(id, option){
  const el = document.getElementById(id);
  if(!el) return;
  if(!charts[id]) charts[id] = echarts.init(el, null, {renderer:'canvas'});
  charts[id].setOption(option, true);
}
function resizeAll(){ Object.values(charts).forEach(c => c && c.resize()); }
window.addEventListener('resize', resizeAll);

async function apiGet(path, params){
  const url = new URL(path, window.location.origin);
  if(params) Object.entries(params).forEach(([k,v])=>{ if(v!==null && v!==undefined && v!=='') url.searchParams.set(k,v); });
  const res = await fetch(url);
  if(!res.ok) throw new Error(`${path} -> ${res.status}`);
  return res.json();
}

/* ============================= BOOTSTRAP ============================= */
async function bootstrap(){
  const health = await apiGet('/health');
  document.getElementById('dotSales').classList.add('on');
  document.getElementById('nameSales').textContent = `${fmtNum(health.sales_rows)} linhas`;
  document.getElementById('dotChurn').classList.add('on');
  document.getElementById('nameChurn').textContent = `${fmtNum(health.customers_rows)} linhas`;

  state.salesFilterOptions = await apiGet('/filters/sales');
  state.churnFilterOptions = await apiGet('/filters/customers');
  state.salesFilters.start = state.salesFilterOptions.months[0];
  state.salesFilters.end = state.salesFilterOptions.months[state.salesFilterOptions.months.length-1];

  buildFilterBar();
  renderCurrentPage();
}

/* ============================= FILTER BAR ============================= */
const pageMeta = {
  dre: {title:'DRE', subtitle:'Demonstração de resultado, derivada de Sales / Profit / Discount', uses:'sales'},
  metas: {title:'Metas', subtitle:'Receita real comparada a uma meta de crescimento definida por você', uses:'sales'},
  produtos: {title:'Produtos', subtitle:'Ranking de bestsellers por receita, quantidade e margem', uses:'sales'},
  churn: {title:'Churn por Classe', subtitle:'Cancelamento segmentado por tipo de contrato e serviço', uses:'churn'},
};

function buildFilterBar(){
  const page = currentPage();
  const bar = document.getElementById('filterBar');
  bar.innerHTML = '';
  if(pageMeta[page].uses === 'sales'){
    if(!state.salesFilterOptions) return;
    const { months, regions, categories, segments } = state.salesFilterOptions;
    bar.appendChild(makeSelectField('De', months.map(m=>({v:m,l:monthLabel(m)})), state.salesFilters.start, v=>{ state.salesFilters.start=v; renderCurrentPage(); }));
    bar.appendChild(makeSelectField('Até', months.map(m=>({v:m,l:monthLabel(m)})), state.salesFilters.end, v=>{ state.salesFilters.end=v; renderCurrentPage(); }));
    bar.appendChild(makeSelectField('Região', ['Todas',...regions].map(v=>({v,l:v})), state.salesFilters.region, v=>{ state.salesFilters.region=v; renderCurrentPage(); }));
    bar.appendChild(makeSelectField('Categoria', ['Todas',...categories].map(v=>({v,l:v})), state.salesFilters.category, v=>{ state.salesFilters.category=v; renderCurrentPage(); }));
    bar.appendChild(makeSelectField('Segmento', ['Todas',...segments].map(v=>({v,l:v})), state.salesFilters.segment, v=>{ state.salesFilters.segment=v; renderCurrentPage(); }));
  } else {
    if(!state.churnFilterOptions) return;
    const { contracts, internets } = state.churnFilterOptions;
    bar.appendChild(makeSelectField('Classe de contrato', ['Todas',...contracts].map(v=>({v,l:v})), state.churnFilters.contract, v=>{ state.churnFilters.contract=v; renderCurrentPage(); }));
    bar.appendChild(makeSelectField('Serviço de internet', ['Todas',...internets].map(v=>({v,l:v})), state.churnFilters.internet, v=>{ state.churnFilters.internet=v; renderCurrentPage(); }));
  }
}
function makeSelectField(label, options, current, onChange){
  const wrap = document.createElement('div'); wrap.className='field';
  const lbl = document.createElement('label'); lbl.textContent = label;
  const sel = document.createElement('select');
  options.forEach(o=>{
    const opt = document.createElement('option'); opt.value=o.v; opt.textContent=o.l;
    if(o.v===current) opt.selected = true;
    sel.appendChild(opt);
  });
  sel.addEventListener('change', ()=> onChange(sel.value));
  wrap.appendChild(lbl); wrap.appendChild(sel);
  return wrap;
}

/* ============================= NAV ============================= */
function currentPage(){ return document.querySelector('.nav-item.active').dataset.page; }
document.querySelectorAll('.nav-item').forEach(btn=>{
  btn.addEventListener('click', ()=>{
    document.querySelectorAll('.nav-item').forEach(b=>b.classList.remove('active'));
    btn.classList.add('active');
    document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));
    document.getElementById('page-'+btn.dataset.page).classList.add('active');
    const meta = pageMeta[btn.dataset.page];
    document.getElementById('pageTitle').textContent = meta.title;
    document.getElementById('pageSubtitle').textContent = meta.subtitle;
    document.getElementById('sidebar').classList.remove('open');
    buildFilterBar();
    renderCurrentPage();
    setTimeout(resizeAll, 50);
  });
});
document.getElementById('menuToggle').addEventListener('click', ()=>{
  document.getElementById('sidebar').classList.toggle('open');
});
document.getElementById('growthInput').addEventListener('input', (e)=>{
  state.growth = parseFloat(e.target.value) || 0;
  renderMetas();
});

function renderCurrentPage(){
  const page = currentPage();
  if(page==='dre') renderDre();
  if(page==='metas') renderMetas();
  if(page==='produtos') renderProdutos();
  if(page==='churn') renderChurn();
}

/* ============================= KPI CARD BUILDER ============================= */
function kpiCard(label, value, delta, deltaClass){
  const d = document.createElement('div'); d.className='kpi';
  d.innerHTML = `<div class="kl">${label}</div><div class="kv">${value}</div>${delta? `<div class="kd ${deltaClass||''}">${delta}</div>`:''}`;
  return d;
}

function salesParams(){
  const f = state.salesFilters;
  return { start:f.start, end:f.end, region:f.region, category:f.category, segment:f.segment };
}

/* ============================= PAGE: DRE ============================= */
async function renderDre(){
  document.getElementById('dreLoading').style.display='block';
  document.getElementById('dreContent').style.display='none';
  const data = await apiGet('/dre', salesParams());
  document.getElementById('dreLoading').style.display='none';
  document.getElementById('dreContent').style.display='block';

  const { receita, custo, lucro, margem } = data.kpis;
  const kpis = document.getElementById('dreKpis'); kpis.innerHTML='';
  kpis.appendChild(kpiCard('Receita bruta', fmtBRL(receita)));
  kpis.appendChild(kpiCard('Custos &amp; despesas', fmtBRL(custo)));
  kpis.appendChild(kpiCard('Lucro líquido', fmtBRL(lucro), null, lucro>=0?'pos':'neg'));
  kpis.appendChild(kpiCard('Margem líquida', fmtPct(margem), null, margem>=0?'pos':'neg'));

  setChart('chartWaterfall', {
    textStyle:{fontFamily:'IBM Plex Sans', color:'#A7A3C2'},
    grid:{left:10,right:10,top:20,bottom:30,containLabel:true},
    xAxis:{type:'category', data:['Receita Bruta','Custos & Despesas','Lucro Líquido'], axisLine:{lineStyle:{color:'#2A2840'}}, axisLabel:{color:'#A7A3C2'}},
    yAxis:{type:'value', axisLabel:{color:'#A7A3C2', formatter:v=>fmtBRL(v)}, splitLine:{lineStyle:{color:'#211F30'}}},
    tooltip:{trigger:'axis', valueFormatter:v=>fmtBRL(v), backgroundColor:'#211F30', borderColor:'#2A2840', textStyle:{color:'#F3F1FA'}},
    series:[
      {name:'base', type:'bar', stack:'wf', itemStyle:{color:'transparent'}, emphasis:{itemStyle:{color:'transparent'}}, data:[0, lucro>0?lucro:0, 0]},
      {name:'valor', type:'bar', stack:'wf', barWidth:'55%',
        data:[
          {value:receita, itemStyle:{color:'#7C6FF0'}},
          {value:custo, itemStyle:{color:'#FB7185'}},
          {value:lucro, itemStyle:{color: lucro>=0? '#34D399':'#FB7185'}}
        ]}
    ]
  });

  const months = data.trend.months;
  setChart('chartTrend', {
    textStyle:{fontFamily:'IBM Plex Sans'},
    grid:{left:10,right:10,top:30,bottom:30,containLabel:true},
    legend:{data:['Receita','Lucro'], top:0, textStyle:{color:'#A7A3C2'}},
    tooltip:{trigger:'axis', backgroundColor:'#211F30', borderColor:'#2A2840', textStyle:{color:'#F3F1FA'}, valueFormatter:v=>fmtBRL(v)},
    xAxis:{type:'category', data:months.map(monthLabel), axisLabel:{color:'#A7A3C2'}, axisLine:{lineStyle:{color:'#2A2840'}}},
    yAxis:{type:'value', axisLabel:{color:'#A7A3C2', formatter:v=>fmtBRL(v)}, splitLine:{lineStyle:{color:'#211F30'}}},
    series:[
      {name:'Receita', type:'line', smooth:true, symbol:'circle', symbolSize:6, data:data.trend.sales, lineStyle:{color:'#7C6FF0', width:2.5}, itemStyle:{color:'#7C6FF0'}, areaStyle:{color:'rgba(124,111,240,0.10)'}},
      {name:'Lucro', type:'line', smooth:true, symbol:'circle', symbolSize:6, data:data.trend.profit, lineStyle:{color:'#34D399', width:2.5}, itemStyle:{color:'#34D399'}},
    ]
  });

  const tbl = document.getElementById('tblDreCat');
  tbl.innerHTML = `<thead><tr><th>Categoria</th><th style="text-align:right">Receita</th><th style="text-align:right">Custo implícito</th><th style="text-align:right">Lucro</th><th style="text-align:right">Margem</th></tr></thead>
  <tbody>${data.by_category.map(c=>
    `<tr><td class="strong">${c.category}</td><td class="num">${fmtBRL(c.receita)}</td><td class="num">${fmtBRL(c.custo)}</td><td class="num">${fmtBRL(c.lucro)}</td><td class="num"><span class="badge ${c.margem>=0?'pos':'neg'}">${fmtPct(c.margem)}</span></td></tr>`
  ).join('')}</tbody>`;
}

/* ============================= PAGE: METAS ============================= */
async function renderMetas(){
  document.getElementById('metasLoading').style.display='block';
  document.getElementById('metasContent').style.display='none';
  const growth = parseFloat(document.getElementById('growthInput').value) || 0;
  const data = await apiGet('/metas', {...salesParams(), growth_pct:growth});
  document.getElementById('metasLoading').style.display='none';
  document.getElementById('metasContent').style.display='block';

  const k = data.kpis;
  const kpis = document.getElementById('metasKpis'); kpis.innerHTML='';
  kpis.appendChild(kpiCard('Receita do período (c/ meta)', fmtBRL(k.receita_periodo)));
  kpis.appendChild(kpiCard('Meta acumulada', fmtBRL(k.meta_acumulada)));
  kpis.appendChild(kpiCard('Atingimento', fmtPct(k.atingimento), null, k.atingimento>=1?'pos':'neg'));
  kpis.appendChild(kpiCard('Meses acima da meta', `${k.meses_acima} / ${k.meses_com_meta}`));

  setChart('chartMetas', {
    textStyle:{fontFamily:'IBM Plex Sans'},
    grid:{left:10,right:10,top:30,bottom:30,containLabel:true},
    legend:{data:['Real','Meta'], top:0, textStyle:{color:'#A7A3C2'}},
    tooltip:{trigger:'axis', backgroundColor:'#211F30', borderColor:'#2A2840', textStyle:{color:'#F3F1FA'}, valueFormatter:v=>v==null?'—':fmtBRL(v)},
    xAxis:{type:'category', data:data.months.map(monthLabel), axisLabel:{color:'#A7A3C2'}, axisLine:{lineStyle:{color:'#2A2840'}}},
    yAxis:{type:'value', axisLabel:{color:'#A7A3C2', formatter:v=>fmtBRL(v)}, splitLine:{lineStyle:{color:'#211F30'}}},
    series:[
      {name:'Real', type:'bar', data:data.real, itemStyle:{color:'#7C6FF0', borderRadius:[4,4,0,0]}, barWidth:'32%'},
      {name:'Meta', type:'line', data:data.meta, symbol:'circle', symbolSize:6, lineStyle:{color:'#F5B841', width:2, type:'dashed'}, itemStyle:{color:'#F5B841'}},
    ]
  });

  const tbl = document.getElementById('tblMetas');
  tbl.innerHTML = `<thead><tr><th>Mês</th><th style="text-align:right">Real</th><th style="text-align:right">Meta</th><th style="text-align:right">Atingimento</th><th>Status</th></tr></thead>
  <tbody>${data.table.map(r=>{
    if(r.meta==null) return `<tr><td class="strong">${monthLabel(r.month)}</td><td class="num">${fmtBRL(r.real)}</td><td class="num">—</td><td class="num">—</td><td>—</td></tr>`;
    return `<tr><td class="strong">${monthLabel(r.month)}</td><td class="num">${fmtBRL(r.real)}</td><td class="num">${fmtBRL(r.meta)}</td><td class="num">${fmtPct(r.atingimento)}</td><td><span class="badge ${r.status==='acima'?'pos':'neg'}">${r.status==='acima'?'Acima':'Abaixo'}</span></td></tr>`;
  }).join('')}</tbody>`;
}

/* ============================= PAGE: PRODUTOS ============================= */
async function renderProdutos(){
  document.getElementById('prodLoading').style.display='block';
  document.getElementById('prodContent').style.display='none';
  const data = await apiGet('/produtos', salesParams());
  document.getElementById('prodLoading').style.display='none';
  document.getElementById('prodContent').style.display='block';

  const k = data.kpis;
  const kpis = document.getElementById('prodKpis'); kpis.innerHTML='';
  kpis.appendChild(kpiCard('Receita total', fmtBRL(k.receita_total)));
  kpis.appendChild(kpiCard('Produto #1', k.produto_top || '—'));
  kpis.appendChild(kpiCard('Ticket médio', fmtBRL(k.ticket_medio)));
  kpis.appendChild(kpiCard('Margem média', fmtPct(k.margem_media), null, k.margem_media>=0?'pos':'neg'));

  setChart('chartTopProd', {
    textStyle:{fontFamily:'IBM Plex Sans'},
    grid:{left:10,right:30,top:10,bottom:10,containLabel:true},
    tooltip:{trigger:'axis', backgroundColor:'#211F30', borderColor:'#2A2840', textStyle:{color:'#F3F1FA'}, valueFormatter:v=>fmtBRL(v)},
    xAxis:{type:'value', axisLabel:{color:'#A7A3C2', formatter:v=>fmtBRL(v)}, splitLine:{lineStyle:{color:'#211F30'}}},
    yAxis:{type:'category', data: [...data.top10.products].reverse(), axisLabel:{color:'#A7A3C2', width:150, overflow:'truncate'}, axisLine:{lineStyle:{color:'#2A2840'}}},
    series:[{type:'bar', data: [...data.top10.receita].reverse(), itemStyle:{color:'#7C6FF0', borderRadius:[0,4,4,0]}, barWidth:'55%'}]
  });

  setChart('chartTreemap', {
    tooltip:{backgroundColor:'#211F30', borderColor:'#2A2840', textStyle:{color:'#F3F1FA'}, formatter:p=>`${p.name}<br>${fmtBRL(p.value)}`},
    series:[{type:'treemap', data:data.treemap, breadcrumb:{show:false}, roam:false,
      label:{color:'#fff', fontFamily:'IBM Plex Sans', fontSize:11.5},
      itemStyle:{borderColor:'#0F0E17', borderWidth:2, gapWidth:2},
      levels:[{itemStyle:{borderColor:'#0F0E17'}}],
      color:['#7C6FF0','#52C7E8','#F5B841','#34D399','#FB7185','#9F8FFF']
    }]
  });

  setChart('chartPareto', {
    textStyle:{fontFamily:'IBM Plex Sans'},
    grid:{left:10,right:40,top:20,bottom:10,containLabel:true},
    tooltip:{trigger:'axis', backgroundColor:'#211F30', borderColor:'#2A2840', textStyle:{color:'#F3F1FA'}},
    xAxis:{type:'category', data:data.pareto.map((_,i)=>i+1), axisLabel:{color:'#A7A3C2', interval: Math.ceil(data.pareto.length/15)}, axisLine:{lineStyle:{color:'#2A2840'}}, name:'Produtos (ranking)', nameTextStyle:{color:'#6E6A8C'}},
    yAxis:{type:'value', max:1, axisLabel:{color:'#A7A3C2', formatter:v=>(v*100).toFixed(0)+'%'}, splitLine:{lineStyle:{color:'#211F30'}}},
    series:[{type:'line', data:data.pareto, showSymbol:false, lineStyle:{color:'#F5B841', width:2.5}, areaStyle:{color:'rgba(245,184,65,0.08)'}}]
  });

  const tbl = document.getElementById('tblProdutos');
  tbl.innerHTML = `<thead><tr><th>#</th><th>Produto</th><th>Categoria</th><th style="text-align:right">Receita</th><th style="text-align:right">Qtd.</th><th style="text-align:right">Margem</th></tr></thead>
  <tbody>${data.ranking.map(p=>
    `<tr><td class="num">${p.rank}</td><td class="strong">${p.product}</td><td>${p.category}</td><td class="num">${fmtBRL(p.receita)}</td><td class="num">${fmtNum(p.qty)}</td><td class="num"><span class="badge ${p.margem>=0?'pos':'neg'}">${fmtPct(p.margem)}</span></td></tr>`
  ).join('')}</tbody>`;
}

/* ============================= PAGE: CHURN ============================= */
async function renderChurn(){
  document.getElementById('churnLoading').style.display='block';
  document.getElementById('churnContent').style.display='none';
  const f = state.churnFilters;
  const data = await apiGet('/churn', { contract:f.contract, internet:f.internet });
  document.getElementById('churnLoading').style.display='none';
  document.getElementById('churnContent').style.display='block';

  const k = data.kpis;
  const kpis = document.getElementById('churnKpis'); kpis.innerHTML='';
  kpis.appendChild(kpiCard('Taxa de churn geral', fmtPct(k.taxa_geral), null, k.taxa_geral>0.2?'neg':'pos'));
  kpis.appendChild(kpiCard('Clientes ativos', fmtNum(k.ativos)));
  kpis.appendChild(kpiCard('Clientes cancelados', fmtNum(k.cancelados)));
  kpis.appendChild(kpiCard('Receita mensal em risco', fmtBRL(k.receita_risco)));

  setChart('chartChurnDonut', {
    tooltip:{trigger:'item', backgroundColor:'#211F30', borderColor:'#2A2840', textStyle:{color:'#F3F1FA'}},
    legend:{bottom:0, textStyle:{color:'#A7A3C2'}},
    series:[{type:'pie', radius:['48%','72%'], avoidLabelOverlap:true,
      itemStyle:{borderColor:'#191825', borderWidth:2},
      label:{color:'#F3F1FA', formatter:'{b}\n{d}%', fontFamily:'IBM Plex Sans', fontSize:11.5},
      data: data.by_class.map((c,i)=>({name:c.contract, value:c.total, itemStyle:{color:['#7C6FF0','#52C7E8','#F5B841','#34D399'][i%4]}}))
    }]
  });

  setChart('chartChurnClass', {
    textStyle:{fontFamily:'IBM Plex Sans'},
    grid:{left:10,right:20,top:10,bottom:30,containLabel:true},
    tooltip:{trigger:'axis', backgroundColor:'#211F30', borderColor:'#2A2840', textStyle:{color:'#F3F1FA'}, valueFormatter:v=>fmtPct(v)},
    xAxis:{type:'category', data:data.by_class.map(c=>c.contract), axisLabel:{color:'#A7A3C2'}, axisLine:{lineStyle:{color:'#2A2840'}}},
    yAxis:{type:'value', axisLabel:{color:'#A7A3C2', formatter:v=>(v*100).toFixed(0)+'%'}, splitLine:{lineStyle:{color:'#211F30'}}},
    series:[{type:'bar', barWidth:'45%', data: data.by_class.map(c=> ({value: c.taxa, itemStyle:{color: c.taxa > k.taxa_geral ? '#FB7185':'#34D399'}})) }]
  });

  setChart('chartChurnTenure', {
    textStyle:{fontFamily:'IBM Plex Sans'},
    grid:{left:10,right:20,top:10,bottom:30,containLabel:true},
    tooltip:{trigger:'axis', backgroundColor:'#211F30', borderColor:'#2A2840', textStyle:{color:'#F3F1FA'}, valueFormatter:v=>fmtPct(v)},
    xAxis:{type:'category', data:data.tenure.map(t=>t.label), axisLabel:{color:'#A7A3C2'}, axisLine:{lineStyle:{color:'#2A2840'}}},
    yAxis:{type:'value', axisLabel:{color:'#A7A3C2', formatter:v=>(v*100).toFixed(0)+'%'}, splitLine:{lineStyle:{color:'#211F30'}}},
    series:[{type:'bar', data:data.tenure.map(t=>t.taxa), barWidth:'50%', itemStyle:{color:'#52C7E8', borderRadius:[4,4,0,0]}}]
  });

  const tbl = document.getElementById('tblChurn');
  tbl.innerHTML = `<thead><tr><th>Classe</th><th style="text-align:right">Clientes</th><th style="text-align:right">Cancelados</th><th style="text-align:right">Taxa</th><th style="text-align:right">Receita mensal em risco</th></tr></thead>
  <tbody>${data.by_class.map(c=>
    `<tr><td class="strong">${c.contract}</td><td class="num">${fmtNum(c.total)}</td><td class="num">${fmtNum(c.churned)}</td><td class="num"><span class="badge ${c.taxa>k.taxa_geral?'neg':'pos'}">${fmtPct(c.taxa)}</span></td><td class="num">${fmtBRL(c.receita_risco)}</td></tr>`
  ).join('')}</tbody>`;
}

bootstrap();
