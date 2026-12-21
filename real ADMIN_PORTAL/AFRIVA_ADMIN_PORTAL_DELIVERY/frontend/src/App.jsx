
import React,{useEffect,useMemo,useRef,useState}from"react";
import{Activity,ArrowDownRight,ArrowUpRight,BarChart3,Boxes,ChevronDown,ChevronLeft,ChevronRight,ClipboardList,CloudUpload,CreditCard,FileText,LayoutDashboard,LogOut,Menu,Package,RefreshCw,Search,Settings,ShieldCheck,ShoppingBag,ShoppingCart,Star,Tags,Truck,Users,X,AlertTriangle,Plus,Eye,CheckCircle2,Clock3}from"lucide-react";
import{api,login,setTokens,clearTokens,getToken,resolveMediaUrl}from"./api";
import{ProductImageManager,ProductImagesPanel,PendingImagesPicker,uploadProductImage,AssetImageManager,OrderDetailModal,ReturnDetailModal,CustomerDetailModal}from"./AdminModals";
import{ContentManagementView,AdminSettingsView}from"./AdminExtraViews";

const nav=[["Overview",LayoutDashboard,"/admin/dashboard"],["Products",Package,"/products/admin/list"],["Orders",ShoppingCart,"/orders/admin/list"],["Customers",Users,"/admin/users"],["Returns",RefreshCw,"/returns/admin/list"],["Payments",CreditCard,"/payments/admin/list"],["Refunds",CreditCard,"/admin/refunds"],["Categories",Tags,"/categories"],["Brands",Boxes,"/brands/admin/list"],["Inventory",ClipboardList,"/products/low-stock"],["Analytics",BarChart3,"/admin/dashboard/revenue"],["Monitoring",Activity,"/admin/monitoring/overview"],["Reviews",Star,"/reviews/admin/list"],["Promotions",Tags,"/promo-codes"],["Shipping",Truck,"/shipments/methods/admin"],["Shipments",Truck,"/shipments/admin/list"],["Content",FileText,"/content/pages/admin"],["Settings",Settings,"/users/me"]];
const titleMap={"Overview":"Store overview","Products":"Product catalogue","Orders":"Order management","Customers":"Customer directory","Returns":"Returns & exchanges","Payments":"Payment transactions","Refunds":"Refund management","Categories":"Category management","Brands":"Brand management","Inventory":"Inventory control","Analytics":"Revenue analytics","Monitoring":"System monitoring","Reviews":"Review moderation","Promotions":"Discount campaigns","Shipping":"Shipping methods","Shipments":"Shipment tracking","Content":"Website content","Settings":"Profile & settings"};
const money=v=>new Intl.NumberFormat("en-PK",{style:"currency",currency:"PKR",maximumFractionDigits:0}).format(Number(v||0));
const date=v=>v?new Date(v).toLocaleDateString("en-PK",{day:"2-digit",month:"short",year:"numeric"}):"â€”";

function Login({onLogin}){
const[email,setEmail]=useState("");
const[pw,setPw]=useState("");
const[busy,setBusy]=useState(false);
const[err,setErr]=useState("");
async function submit(e){
e.preventDefault();
setBusy(true);
setErr("");
try{
const d=await login(email,pw);
setTokens(d);
onLogin()
}catch(x){setErr(x.message)}
finally{setBusy(false)}
}
return <div className="login-wrap">
<div className="login-art">
<div className="art-word">A<span>F</span>RIVA</div>
<div className="art-caption">THE CONTROL ROOM<br/><b>Built for the next era of fashion.</b></div>
<div className="art-orb"/>
</div>
<form className="login-card" onSubmit={submit}>
<div className="eyebrow">AFRIVA / ADMINISTRATION</div>
<h1>Welcome<br/>back<span>.</span></h1>
<p className="muted">Sign in with your existing AFRIVA administrator account.</p>
<label>Email address<input type="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="admin@afriva.com"/></label>
<label>Password<input type="password" required value={pw} onChange={e=>setPw(e.target.value)} placeholder="Your password"/></label>
{err&&<div className="error">{err}</div>}
<button className="primary full" disabled={busy}>{busy?"Signing inâ€¦":"Enter admin studio"} <span>â†—</span></button>
<small>Access is restricted to accounts with the admin role.</small>
</form>
</div>
}

function App(){
const[authed,setAuthed]=useState(!!getToken());
const[active,setActive]=useState("Overview");
const[data,setData]=useState(null);
const[loading,setLoading]=useState(false);
const[err,setErr]=useState("");
const[query,setQuery]=useState("");
const[page,setPage]=useState(1);
const[mobile,setMobile]=useState(false);
const[toast,setToast]=useState("");
const[days,setDays]=useState(30);
const[editor,setEditor]=useState(null);
const[saveBusy,setSaveBusy]=useState(false);
const[variantProduct,setVariantProduct]=useState(null);
const[imageProduct,setImageProduct]=useState(null);
const[assetTarget,setAssetTarget]=useState(null);
const[detailOrderId,setDetailOrderId]=useState(null);
const[detailReturnId,setDetailReturnId]=useState(null);
const[detailUserId,setDetailUserId]=useState(null);

useEffect(()=>{
const fn=()=>setAuthed(false);
window.addEventListener("afriva:logout",fn);
return()=>window.removeEventListener("afriva:logout",fn)
},[]);

const current=nav.find(n=>n[0]===active)||nav[0];

async function load(){
if(!authed)return;
if(["Content","Settings"].includes(active)){setData(null);setErr("");return}
setLoading(true);
setErr("");
try{
let d;
if(active==="Overview")d=await api(`/admin/dashboard?days=${days}`);
else if(active==="Analytics")d=await api(`/admin/dashboard/revenue?days=${days}&group=day`);
else{
const paths={
Products:`/products/admin/list?page=${page}&page_size=12&q=${encodeURIComponent(query)}`,
Orders:`/orders/admin/list?page=${page}&page_size=12&q=${encodeURIComponent(query)}`,
Customers:`/admin/users?page=${page}&page_size=12&q=${encodeURIComponent(query)}`,
Returns:`/returns/admin/list?page=${page}&page_size=12&q=${encodeURIComponent(query)}`,
Payments:`/payments/admin/list?page=${page}&page_size=12`,
Refunds:`/admin/refunds?page=${page}&page_size=12`,
Categories:`/categories?page=${page}&page_size=12&q=${encodeURIComponent(query)}`,
Brands:`/brands?page=${page}&page_size=12&q=${encodeURIComponent(query)}`,
Inventory:`/admin/products/low-stock?limit=50`,
Monitoring:`/admin/monitoring/overview`,
Reviews:`/reviews/admin/list?page=${page}&page_size=12`,
Promotions:`/promo-codes?page=${page}&page_size=12&q=${encodeURIComponent(query)}`,
Shipping:`/shipments/methods/admin`,
Shipments:`/shipments/admin/list?page=${page}&page_size=12&q=${encodeURIComponent(query)}`
};
d=await api(paths[active]||"/admin/dashboard")
}
setData(d)
}catch(e){setErr(e.message);setData(null)}
finally{setLoading(false)}
}

useEffect(()=>{load()},[authed,active,page,days]);

useEffect(()=>{
if(active!=="Overview"){
const t=setTimeout(load,350);
return()=>clearTimeout(t)
}
},[query]);

function notify(s){
setToast(s);
setTimeout(()=>setToast(""),2800)
}

async function changeOrder(id,status){
try{
await api(`/orders/${id}/status`,{method:"PATCH",body:{status,note:"Updated from AFRIVA Admin Studio"}});
notify("Order status updated");
load()
}catch(e){notify(e.message)}
}

function openEditor(type,item=null){
setEditor({type,item});
}

async function saveEntity(values){
if(!editor)return;
setSaveBusy(true);
try{
const {type,item}=editor;
const base={
Products:"/products",
Categories:"/categories",
Brands:"/brands",
Promotions:"/promo-codes",
Shipping:"/shipments/methods"
}[type];

let payload;
let pendingImages=[];

if(type==="Products"){
const{__pendingImages=[],...vals}=values;
pendingImages=__pendingImages;
payload={
...vals,
price:Number(vals.price),
discounted_price:vals.discounted_price===""?null:Number(vals.discounted_price),
category_id:Number(vals.category_id),
brand_id:vals.brand_id===""?null:Number(vals.brand_id),
dress_style:vals.dress_style||null,
is_featured:!!vals.is_featured,
stock_quantity:Number(vals.stock_quantity)
};
}
else if(type==="Categories"){
payload={
...values,
parent_id:values.parent_id===""?null:Number(values.parent_id),
sort_order:Number(values.sort_order),
is_active:!!values.is_active
};
}
else if(type==="Brands"){
payload={
...values,
is_active:!!values.is_active,
is_featured:!!values.is_featured
};
}
else if(type==="Promotions"){
const {code,...promoValues}=values;
payload={
...promoValues,
...(!item?{code:code.toUpperCase()}:{}),
discount_value:Number(values.discount_value),
min_order_amount:Number(values.min_order_amount||0),
max_discount_amount:values.max_discount_amount===""?null:Number(values.max_discount_amount),
usage_limit:values.usage_limit===""?null:Number(values.usage_limit),
per_user_limit:values.per_user_limit===""?null:Number(values.per_user_limit),
is_active:!!values.is_active
};
}
else{
const {code,...shippingValues}=values;
payload={
...shippingValues,
...(!item?{code}:{}),
base_fee:Number(values.base_fee),
free_threshold:values.free_threshold===""?null:Number(values.free_threshold),
min_days:Number(values.min_days),
max_days:Number(values.max_days),
sort_order:Number(values.sort_order||0),
is_active:!!values.is_active,
is_default:!!values.is_default
};
}

const saved=await api(item?`${base}/${item.id}`:base,{
method:item?"PATCH":"POST",
body:payload
});

let uploadedCount=0;
const uploadFailures=[];
if(type==="Products"&&!item&&pendingImages.length){
for(const q of pendingImages){
try{
await uploadProductImage(saved.id,q.file);
uploadedCount+=1;
URL.revokeObjectURL(q.preview);
}catch(e){
uploadFailures.push(`${q.file.name}: ${e.message}`);
}
}
}

setEditor(null);
if(uploadFailures.length){
notify(`Product created${uploadedCount?` and ${uploadedCount} image(s) uploaded`:""}, but image upload failed — ${uploadFailures.join("; ")}. Open the product's Images panel to retry.`);
}else if(type==="Products"&&!item&&uploadedCount){
notify(`Product created with ${uploadedCount} image${uploadedCount>1?"s":""} uploaded`);
}else{
notify(`${type.slice(0,-1)} ${item?"updated":"created"}`);
}
load()
}catch(e){notify(e.message)}
finally{setSaveBusy(false)}
}

async function deleteEntity(type,item){
if(!window.confirm(`Delete ${item.name||item.id}? This cannot be undone.`))return;
try{
const base={
Products:"/products",
Categories:"/categories",
Brands:"/brands",
Promotions:"/promo-codes",
Shipping:"/shipments/methods"
}[type];
await api(`${base}/${item.id}`,{method:"DELETE"});
notify(`${type.slice(0,-1)} deleted`);
load()
}catch(e){notify(e.message)}
}

async function moderateReturn(id,action){
const note=window.prompt("Add an admin note:","Reviewed in AFRIVA Admin Studio");
if(note===null)return;
try{
await api(`/returns/${id}/${action}`,{method:"POST",body:{note}});
notify(`Return ${action}d`);
load()
}catch(e){notify(e.message)}
}

async function changeShipment(orderId,status){
const location=window.prompt("Current hub / location (optional):","");
if(location===null)return;
const description=window.prompt("Tracking update description (optional):",`Shipment status changed to ${status.replaceAll("_"," ")}`);
if(description===null)return;
try{
await api(`/shipments/admin/order/${orderId}/events`,{
method:"POST",
body:{status,location:location||null,description:description||null}
});
notify("Shipment tracking updated");
load()
}catch(e){notify(e.message)}
}

async function moderateReview(id,action){
let body={};
if(action==="reject"){
const reason=window.prompt("Reason for rejecting this review:","Does not meet review guidelines");
if(reason===null)return;
body={reason}
}
try{
await api(`/reviews/${id}/${action}`,{method:"POST",body});
notify(`Review ${action}d`);
load()
}catch(e){notify(e.message)}
}

async function setCustomerActive(id,is_active){
try{
await api(`/admin/users/${id}/status`,{method:"PATCH",body:{is_active}});
notify("Customer status updated");
load()
}catch(e){notify(e.message)}
}

async function uploadAsset(type,id,file){
const form=new FormData();
form.append("file",file);
const path=type==="Categories"?`/categories/${id}/image`:`/brands/${id}/logo`;
try{
await api(path,{method:"POST",body:form});
notify(`${type.slice(0,-1)} image uploaded`);
load()
}catch(e){notify(e.message)}
}

async function completeRefund(id){
const ref=window.prompt("Provider reference (optional):","");
if(ref===null)return;
try{
await api(`/payments/refunds/${id}/complete`,{method:"POST",body:{provider_reference:ref||null}});
notify("Refund marked completed");
load()
}catch(e){notify(e.message)}
}

async function openVariants(product){
setVariantProduct(product)
}

if(!authed)return <Login onLogin={()=>setAuthed(true)}/>;

const stats=data?.totals?[
["Gross revenue",money(data.revenue?.gross),"Net after refunds "+money(data.revenue?.net),CreditCard],
["Orders",data.totals.orders,`${data.orders?.pending||0} pending`,ShoppingCart],
["Customers",data.totals.users,"Registered accounts",Users],
["Products",data.totals.products,`${data.totals.active_products||0} active`,Package]
]:[];

return <div className="shell">
<aside className={`sidebar ${mobile?"show":""}`}>
<div className="brand">
<div className="brand-mark">A</div>
<div>AFRIVA<small>ADMIN STUDIO</small></div>
<button className="mobile-close" onClick={()=>setMobile(false)}><X size={18}/></button>
</div>
<div className="workspace"><span className="live-dot"/> STORE CONTROL <ChevronDown size={14}/></div>
<div className="nav-label">WORKSPACE</div>
<nav>
{nav.map(([name,Icon])=><button key={name} className={active===name?"nav-item selected":"nav-item"} onClick={()=>{setActive(name);setPage(1);setQuery("");setMobile(false)}}>
<Icon size={17}/><span>{name}</span>
{name==="Orders"&&data?.orders?.pending>0&&<i>{data.orders.pending}</i>}
</button>)}
</nav>
<div className="sidebar-bottom">
<div className="secure"><ShieldCheck size={17}/><div><b>Protected workspace</b><small>Authenticated session</small></div></div>
<button className="nav-item" onClick={()=>{clearTokens();setAuthed(false)}}><LogOut size={17}/>Sign out</button>
<div className="version">AFRIVA ADMIN Â· v1.0</div>
</div>
</aside>

<main className="main">
<header className="topbar">
<button className="hamb" onClick={()=>setMobile(true)}><Menu/></button>
<div className="crumb">AFRIVA <span>/</span> <b>{active}</b></div>
<div className="top-actions">
<span className="status-pill"><span className="live-dot"/> API CONNECTED</span>
<div className="avatar">A</div>
</div>
</header>

<section className="content">
<div className="page-head">
<div>
<div className="eyebrow">OPERATIONS / {active.toUpperCase()}</div>
<h1>{titleMap[active]||active}<span>.</span></h1>
<p className="muted">{active==="Overview"?"A live view of your store performance and operations.":`Manage ${active.toLowerCase()} using live AFRIVA database records.`}</p>
</div>
<div className="head-actions">
{active==="Overview"&&<select value={days} onChange={e=>setDays(+e.target.value)}>
<option value="7">Last 7 days</option>
<option value="30">Last 30 days</option>
<option value="90">Last 90 days</option>
<option value="365">Last year</option>
</select>}
<button className="icon-btn" onClick={load} title="Refresh"><RefreshCw size={17}/></button>
</div>
</div>

{err&&<div className="error-banner"><AlertTriangle size={18}/><div><b>Could not load {active.toLowerCase()}</b><span>{err}</span></div><button onClick={load}>Retry</button></div>}
{loading&&<div className="loading"><span className="spinner"/> Loading live store dataâ€¦</div>}

{active==="Overview"&&data&&<>
<div className="stat-grid">
{stats.map(([label,value,sub,Icon],i)=><div className="stat-card" key={label}>
<div className="stat-top"><span>{label}</span><div className="stat-icon"><Icon size={18}/></div></div>
<strong>{value}</strong><small>{sub}</small>
</div>)}
</div>

<div className="dashboard-grid">
<div className="panel revenue-panel">
<div className="panel-head"><div><h3>Revenue overview</h3><p>Payments recorded in the selected period</p></div><span className="tag">LIVE DATA</span></div>
<div className="revenue-total">{money(data.revenue?.period_net)}<small>NET REVENUE Â· {days} DAYS</small></div>
<div className="mini-bars">
{(data.recent_orders||[]).slice(0,9).reverse().map((o,i)=><div key={o.id} style={{height:`${Math.max(12,Math.min(100,Number(o.total||0)/Math.max(1,...(data.recent_orders||[]).map(x=>Number(x.total||0)))*100))}%`}} title={`${o.order_number}: ${money(o.total)}`}/>)}
</div>
<div className="chart-foot"><span>Recent order value distribution</span><b>{data.recent_orders?.length||0} recent orders</b></div>
</div>

<div className="panel attention">
<div className="panel-head"><div><h3>Needs attention</h3><p>Operational items requiring action</p></div><AlertTriangle size={18}/></div>
{Object.entries(data.attention||{}).map(([k,v])=><div className="attention-row" key={k}><span>{k.replaceAll("_"," ")}</span><b className={v>0?"warn":""}>{v}</b></div>)}
</div>
</div>

<div className="panel">
<div className="panel-head"><div><h3>Recent orders</h3><p>Latest activity from your store</p></div><button className="text-btn" onClick={()=>setActive("Orders")}>View all â†—</button></div>
<DataTable rows={data.recent_orders||[]} columns={orderCols} empty="No orders recorded yet."/>
</div>

<div className="panel">
<div className="panel-head"><div><h3>Inventory watchlist</h3><p>Products at or below your low-stock threshold</p></div><button className="text-btn" onClick={()=>setActive("Inventory")}>View inventory â†—</button></div>
<DataTable rows={data.low_stock||[]} columns={stockCols} empty="No low-stock products."/>
</div>
</>}

{active==="Analytics"&&data&&<div className="panel">
<div className="panel-head"><div><h3>Revenue by day</h3><p>Actual paid payments from PostgreSQL</p></div><b>{money(data.total)}</b></div>
<div className="analytics-list">
{(data.points||[]).map(p=><div className="analytics-row" key={p.period}>
<span>{p.period}</span>
<div className="track"><i style={{width:`${Math.max(1,Number(p.revenue)/Math.max(1,...data.points.map(x=>Number(x.revenue)))*100)}%`}}/></div>
<b>{money(p.revenue)}</b>
</div>)}
</div>
{!data.points?.length&&<div className="empty">No paid revenue in this period.</div>}
</div>}

{active==="Content"&&<ContentManagementView onNotify={notify}/>}
{active==="Settings"&&<AdminSettingsView onNotify={notify}/>}

{!["Overview","Analytics","Content","Settings"].includes(active)&&<div className="panel">
<div className="panel-head">
<div><h3>{active} records</h3><p>Live records returned by the AFRIVA API</p></div>
<div className="table-tools">
{["Products","Categories","Brands","Promotions","Shipping"].includes(active)&&<button className="primary" onClick={()=>openEditor(active)}>+ Create</button>}
<div className="search"><Search size={16}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search recordsâ€¦"/></div>
<button className="icon-btn" onClick={load}><RefreshCw size={16}/></button>
</div>
</div>
{data&&<EntityTable type={active} data={data} onOrderStatus={changeOrder} onOrderDetail={setDetailOrderId} onReturnDetail={setDetailReturnId} onCustomerDetail={setDetailUserId} onCompleteRefund={completeRefund} onEdit={openEditor} onDelete={deleteEntity} onReturn={moderateReturn} onReview={moderateReview} onShipmentStatus={changeShipment} onCustomerActive={setCustomerActive} onManageImages={setImageProduct} onManageAsset={(t,item)=>setAssetTarget({type:t,item})} onVariants={openVariants}/>}
<div className="pagination">
<span>Page {page} Â· {data?.total??data?.items?.length??data?.length??0} total records</span>
<div>
<button disabled={page<=1} onClick={()=>setPage(p=>p-1)}><ChevronLeft size={16}/></button>
<button disabled={data?.has_next===false||(!data?.has_next&&((data?.items?.length||0)<12))} onClick={()=>setPage(p=>p+1)}><ChevronRight size={16}/></button>
</div>
</div>
</div>}

<footer>AFRIVA ADMIN STUDIO <span>Â·</span> Data shown is served by your configured AFRIVA API.</footer>
</section>
</main>

{toast&&<div className="toast"><CheckCircle2 size={17}/>{toast}</div>}

{editor&&(["Promotions","Shipping"].includes(editor.type)?
<ConfigEditor type={editor.type} item={editor.item} busy={saveBusy} onClose={()=>setEditor(null)} onSave={saveEntity}/>:
<EntityEditor type={editor.type} item={editor.item} busy={saveBusy} onClose={()=>setEditor(null)} onSave={saveEntity} onNotify={notify} onRefresh={load}/>)}

{variantProduct&&<VariantManager product={variantProduct} onClose={()=>setVariantProduct(null)} onNotify={notify} onRefresh={load}/>}
{imageProduct&&<ProductImageManager product={imageProduct} onClose={()=>setImageProduct(null)} onNotify={notify} onRefresh={load}/>}
{assetTarget&&<AssetImageManager type={assetTarget.type} item={assetTarget.item} onClose={()=>setAssetTarget(null)} onNotify={notify} onRefresh={load}/>}
{detailOrderId&&<OrderDetailModal orderId={detailOrderId} money={money} date={date} onClose={()=>setDetailOrderId(null)} onStatusChange={changeOrder}/>}
{detailReturnId&&<ReturnDetailModal returnId={detailReturnId} money={money} date={date} onClose={()=>setDetailReturnId(null)} onRefresh={load} onNotify={notify}/>}
{detailUserId&&<CustomerDetailModal userId={detailUserId} money={money} date={date} onClose={()=>setDetailUserId(null)} onRefresh={load} onNotify={notify}/>}
</div>
}

const orderCols=[
{k:"order_number",t:"ORDER"},
{k:"customer",t:"CUSTOMER",f:v=>v?.name||v?.email||"â€”"},
{k:"status",t:"STATUS",badge:1},
{k:"payment_status",t:"PAYMENT"},
{k:"total",t:"TOTAL",f:money},
{k:"created_at",t:"DATE",f:date}
];

const stockCols=[
{k:"product_name",t:"PRODUCT"},
{k:"sku",t:"SKU"},
{k:"color",t:"COLOR"},
{k:"size",t:"SIZE"},
{k:"stock_quantity",t:"AVAILABLE",badge:1}
];

function DataTable({rows,columns,empty}){
return <div className="table-scroll">
<table>
<thead><tr>{columns.map((c,ci)=><th key={`${c.k}-${ci}`}>{c.t}</th>)}</tr></thead>
<tbody>
{rows.map((r,i)=><tr key={r.id||i}>
{columns.map((c,ci)=><td key={`${c.k}-${ci}`}>
{c.badge?<span className={`badge ${String(r[c.k]).toLowerCase()}`}>{r[c.k]??"â€”"}</span>:c.f?c.f(r[c.k]):typeof r[c.k]==="object"?(r[c.k]?.name||r[c.k]?.email||"â€”"):(r[c.k]??"â€”")}
</td>)}
</tr>)}
</tbody>
</table>
{!rows.length&&<div className="empty">{empty}</div>}
</div>
}

function EntityTable({type,data,onOrderStatus,onOrderDetail,onReturnDetail,onCustomerDetail,onCompleteRefund,onEdit,onDelete,onReturn,onReview,onShipmentStatus,onCustomerActive,onManageImages,onManageAsset,onVariants}){
let rows=Array.isArray(data)?data:(data?.items||[]);
let columns=[];

if(type==="Products")columns=[
{k:"primary_image_url",t:"IMAGE",thumb:1},{k:"name",t:"PRODUCT"},{k:"sku",t:"SKU"},{k:"category_name",t:"CATEGORY"},{k:"price",t:"PRICE",f:money},{k:"status",t:"STATUS",badge:1},{k:"stock_quantity",t:"STOCK"}
];
if(type==="Orders")columns=[...orderCols,{k:"id",t:"UPDATE",action:1}];
if(type==="Customers")columns=[
{k:"email",t:"EMAIL"},{k:"username",t:"USERNAME"},{k:"first_name",t:"FIRST NAME"},{k:"last_name",t:"LAST NAME"},{k:"role",t:"ROLE",badge:1},{k:"is_active",t:"ACTIVE"},{k:"id",t:"ACTION",customerAction:1}
];
if(type==="Returns")columns=[
{k:"return_number",t:"RETURN"},{k:"order_number",t:"ORDER"},{k:"status",t:"STATUS",badge:1},{k:"reason",t:"REASON"},{k:"created_at",t:"DATE",f:date},{k:"id",t:"REVIEW",returnAction:1}
];
if(type==="Payments")columns=[
{k:"reference",t:"REFERENCE"},{k:"order_id",t:"ORDER ID"},{k:"method_code",t:"METHOD"},{k:"amount",t:"AMOUNT",f:money},{k:"status",t:"STATUS",badge:1},{k:"created_at",t:"DATE",f:date}
];
if(type==="Refunds")columns=[
{k:"id",t:"REFUND"},{k:"order_number",t:"ORDER"},{k:"amount",t:"AMOUNT",f:money},{k:"reason",t:"REASON"},{k:"status",t:"STATUS",badge:1},{k:"id",t:"ACTION",refundAction:1}
];
if(type==="Categories")columns=[
{k:"image_url",t:"IMAGE",thumb:1},{k:"name",t:"CATEGORY"},{k:"slug",t:"SLUG"},{k:"is_active",t:"ACTIVE"}
];
if(type==="Brands")columns=[
{k:"logo_url",t:"LOGO",thumb:1},{k:"name",t:"BRAND"},{k:"slug",t:"SLUG"},{k:"is_featured",t:"FEATURED"},{k:"is_active",t:"ACTIVE"}
];
if(type==="Inventory")columns=stockCols;
if(type==="Reviews")columns=[
{k:"id",t:"REVIEW ID",reviewAction:1},{k:"product_id",t:"PRODUCT ID"},{k:"rating",t:"RATING"},{k:"title",t:"TITLE"},{k:"status",t:"STATUS",badge:1},{k:"created_at",t:"DATE",f:date}
];
if(type==="Promotions")columns=[
{k:"code",t:"CODE"},{k:"discount_type",t:"TYPE"},{k:"discount_value",t:"VALUE"},{k:"used_count",t:"USED"},{k:"usage_limit",t:"LIMIT"},{k:"is_active",t:"ACTIVE"}
];
if(type==="Shipping")columns=[
{k:"name",t:"METHOD"},{k:"code",t:"CODE"},{k:"base_fee",t:"BASE FEE",f:money},{k:"min_days",t:"MIN DAYS"},{k:"max_days",t:"MAX DAYS"},{k:"is_active",t:"ACTIVE"}
];
if(type==="Shipments")columns=[
{k:"order_id",t:"ORDER ID"},{k:"method_name",t:"METHOD"},{k:"status",t:"STATUS",badge:1},{k:"courier_name",t:"COURIER"},{k:"tracking_number",t:"TRACKING"},{k:"estimated_delivery_date",t:"ETA",f:date},{k:"order_id",t:"UPDATE",shipmentAction:1}
];
if(type==="Monitoring")columns=[
{k:"generated_at",t:"GENERATED"},{k:"traffic",t:"TRAFFIC",f:v=>JSON.stringify(v)},{k:"api",t:"API",f:v=>JSON.stringify(v)},{k:"health",t:"HEALTH",f:v=>JSON.stringify(v)}
];

const actionColumns=(["Products","Categories","Brands","Promotions","Shipping"].includes(type));

return <div className="table-scroll">
<table>
<thead><tr>{columns.map((c,ci)=><th key={`${c.k}-${ci}`}>{c.t}</th>)}{actionColumns&&<th>ACTIONS</th>}</tr></thead>
<tbody>
{rows.map((r,i)=><tr key={r.id||i}>
{columns.map((c,ci)=><td key={`${c.k}-${ci}`}>
{c.shipmentAction?
<select className="small-select" defaultValue="" onChange={e=>e.target.value&&onShipmentStatus(r.order_id,e.target.value)}>
<option value="">Update status</option>
{["pending","processing","shipped","in_transit","out_for_delivery","delivered","delivery_failed","returned_to_sender"].map(x=><option key={x} value={x}>{x.replaceAll("_"," ")}</option>)}
</select>
:c.reviewAction?
<div className="row-actions">
<button className="text-btn" onClick={()=>onReview(r.id,"approve")}>Approve</button>
<button className="text-btn danger-text" onClick={()=>onReview(r.id,"reject")}>Reject</button>
</div>
:c.action?
<div className="row-actions">
<button className="text-btn" onClick={()=>onOrderDetail(r.id)}>Details</button>
<select className="small-select" defaultValue="" onChange={e=>e.target.value&&onOrderStatus(r.id,e.target.value)}>
<option value="">Set status</option>
{["pending","confirmed","processing","shipped","delivered","cancelled","returned","refunded"].map(s=><option key={s}>{s}</option>)}
</select>
</div>
:c.customerAction?
<div className="row-actions">
<button className="text-btn" onClick={()=>onCustomerDetail(r.id)}>Details</button>
<button className="text-btn" onClick={()=>onCustomerActive(r.id,!r.is_active)}>{r.is_active?"Deactivate":"Activate"}</button>
</div>
:c.returnAction?
<div className="row-actions">
<button className="text-btn" onClick={()=>onReturnDetail(r.id)}>Details</button>
{r.status==="requested"&&<button className="text-btn" onClick={()=>onReturn(r.id,"approve")}>Approve</button>}
{r.status==="requested"&&<button className="text-btn danger-text" onClick={()=>onReturn(r.id,"reject")}>Reject</button>}
</div>
:c.refundAction?
(r.status==="pending"?<button className="text-btn" onClick={()=>onCompleteRefund(r.id)}>Complete</button>:"â€”")
:c.thumb?
(r[c.k]?<img className="thumb" src={resolveMediaUrl(r[c.k])} alt={r.name||"img"}/>:<span className="thumb-placeholder">â€”</span>)
:c.shipmentAction?
<select className="small-select" defaultValue="" onChange={e=>e.target.value&&onShipmentStatus(r.order_id,e.target.value)}>
<option value="">Update status</option>
{["pending","processing","shipped","in_transit","out_for_delivery","delivered","delivery_failed","returned_to_sender"].map(x=><option key={x} value={x}>{x.replaceAll("_"," ")}</option>)}
</select>
:c.badge?
<span className={`badge ${String(r[c.k]).toLowerCase()}`}>{r[c.k]??"â€”"}</span>
:c.f?c.f(r[c.k])
:typeof r[c.k]==="object"?(r[c.k]?.name||r[c.k]?.email||"â€”"):(r[c.k]??"â€”")}
</td>)}

{actionColumns&&<td>
<div className="row-actions">
<button className="text-btn" onClick={()=>onEdit(type,r)}>Edit</button>
<button className="text-btn danger-text" onClick={()=>onDelete(type,r)}>Delete</button>
{type==="Products"&&<button className="text-btn" onClick={()=>onVariants(r)}>Variants</button>}
{type==="Products"&&<button className="text-btn" onClick={()=>onManageImages(r)}>Images</button>}
{["Categories","Brands"].includes(type)&&<button className="text-btn" onClick={()=>onManageAsset(type,r)}>{type==="Brands"?"Logo":"Image"}</button>}
</div>
</td>}
</tr>)}
</tbody>
</table>
{!rows.length&&<div className="empty">No {type.toLowerCase()} found.</div>}
</div>
}

function EntityEditor({type,item,busy,onClose,onSave,onNotify,onRefresh}){
const product=type==="Products";
const category=type==="Categories";
const[cats,setCats]=useState([]);
const[brands,setBrands]=useState([]);
const[pendingImages,setPendingImages]=useState([]);
const pendingRef=useRef(pendingImages);
pendingRef.current=pendingImages;

useEffect(()=>{
return()=>{pendingRef.current.forEach(q=>URL.revokeObjectURL(q.preview))}
},[]);

useEffect(()=>{
if(product||category){
api("/categories?page=1&page_size=100").then(r=>setCats(r?.items||[])).catch(()=>{});
}
if(product){
api("/brands?page=1&page_size=100").then(r=>setBrands(r?.items||[])).catch(e=>console.error("Brands load failed:",e));
}
},[product,category]);

const [v,setV]=useState(()=>product?{
name:item?.name||"",
sku:item?.sku||"",
price:item?.price||"",
discounted_price:item?.discounted_price??"",
category_id:item?.category_id||"",
brand_id:item?.brand_id??"",
gender:item?.gender||"unisex",
dress_style:item?.dress_style||"",
is_featured:item?.is_featured??false,
stock_quantity:item?.stock_quantity??0,
status:item?.status||"active",
description:item?.description||""
}:category?{
name:item?.name||"",
description:item?.description||"",
parent_id:item?.parent_id??"",
sort_order:item?.sort_order??0,
is_active:item?.is_active??true
}:{
name:item?.name||"",
description:item?.description||"",
is_featured:item?.is_featured??false,
is_active:item?.is_active??true
});

const change=(k,val)=>setV(x=>({...x,[k]:val}));

function field(k,label,kind="text",extra={}){
return <label className="editor-field">{label}
{kind==="textarea"?
<textarea value={v[k]??""} onChange={e=>change(k,e.target.value)} {...extra}/>:
<input type={kind} value={v[k]??""} onChange={e=>change(k,e.target.value)} {...extra}/>}
</label>
}

return <div className="modal-backdrop" onMouseDown={e=>e.target===e.currentTarget&&onClose()}>
<form className="editor-modal" onSubmit={e=>{e.preventDefault();onSave(product?{...v,__pendingImages:pendingImages}:v)}}>
<div className="modal-head">
<div><div className="eyebrow">AFRIVA / CATALOGUE</div><h2>{item?"Edit":"Create"} {type.slice(0,-1)}</h2></div>
<button type="button" className="icon-btn" onClick={onClose}>Ã—</button>
</div>
<div className="editor-grid">
{field("name","Name","text",{required:true,minLength:2})}
{product&&<>
{field("sku","SKU","text",{required:true})}
{field("price","Price (PKR)","number",{required:true,min:0,step:"0.01"})}
{field("discounted_price","Discounted price","number",{min:0,step:"0.01"})}
<label className="editor-field">Category
<select required value={v.category_id} onChange={e=>change("category_id",e.target.value)}>
<option value="">Select category</option>
{cats.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}
</select>
</label>
<label className="editor-field">Brand (required)
<select required value={v.brand_id} onChange={e=>change("brand_id",e.target.value)}>
<option value="">Select brand</option>
{brands.map(b=><option key={b.id} value={b.id}>{b.name}</option>)}
</select>
</label>
<label className="editor-field">Gender<select value={v.gender} onChange={e=>change("gender",e.target.value)}>{["men","women","kids","unisex"].map(x=><option key={x}>{x}</option>)}</select></label>
<label className="editor-field">Dress style
<select value={v.dress_style} onChange={e=>change("dress_style",e.target.value)}>
<option value="">None</option>
{["Casual","Formal","Party","Gym"].map(x=><option key={x} value={x}>{x}</option>)}
</select>
</label>
{field("stock_quantity","Stock quantity","number",{min:0})}
<label className="editor-field">Status<select value={v.status} onChange={e=>change("status",e.target.value)}>{["draft","active","archived"].map(x=><option key={x}>{x}</option>)}</select></label>
<label className="check-field"><input type="checkbox" checked={!!v.is_featured} onChange={e=>change("is_featured",e.target.checked)}/> Featured product</label>
</>}
{category&&<>
{field("sort_order","Sort order","number")}
<label className="editor-field">Parent category (optional)
<select value={v.parent_id} onChange={e=>change("parent_id",e.target.value)}>
<option value="">Top-level category</option>
{cats.filter(c=>!item||c.id!==item.id).map(c=><option key={c.id} value={c.id}>{c.name}</option>)}
</select>
</label>
</>}
{field("description","Description","textarea")}
{!product&&<>
<label className="check-field"><input type="checkbox" checked={!!v.is_active} onChange={e=>change("is_active",e.target.checked)}/> Active</label>
{!category&&<label className="check-field"><input type="checkbox" checked={!!v.is_featured} onChange={e=>change("is_featured",e.target.checked)}/> Featured</label>}
</>}
</div>
{product&&<div className="embed-images">
{item?
<ProductImagesPanel productId={item.id} productName={item.name} onNotify={onNotify} onChanged={onRefresh}/>:
<PendingImagesPicker items={pendingImages} onChange={setPendingImages} label="PRODUCT IMAGES (uploaded automatically after the product is saved)"/>
}
</div>}
<div className="modal-actions">
<button type="button" className="secondary" onClick={onClose}>Cancel</button>
<button className="primary" disabled={busy}>{busy?(product&&pendingImages.length?"Saving & uploading…":"Saving…"):item?"Save changes":product&&pendingImages.length?`Create & upload ${pendingImages.length} image${pendingImages.length>1?"s":""}`:product?"Create product":"Create"}</button>
</div>
</form>
</div>
}

function ConfigEditor({type,item,busy,onClose,onSave}){
const promo=type==="Promotions";
const defaults=promo?{
code:item?.code||"",
description:item?.description||"",
discount_type:item?.discount_type||"percentage",
discount_value:item?.discount_value??"",
min_order_amount:item?.min_order_amount??0,
max_discount_amount:item?.max_discount_amount??"",
usage_limit:item?.usage_limit??"",
per_user_limit:item?.per_user_limit??"",
is_active:item?.is_active??true
}:{
code:item?.code||"",
name:item?.name||"",
description:item?.description||"",
base_fee:item?.base_fee??0,
free_threshold:item?.free_threshold??"",
min_days:item?.min_days??3,
max_days:item?.max_days??7,
sort_order:item?.sort_order??0,
is_default:item?.is_default??false,
is_active:item?.is_active??true
};

const[v,setV]=useState(defaults);
const change=(k,x)=>setV(o=>({...o,[k]:x}));

const field=(k,label,kind="text",extra={})=><label className="editor-field">{label}<input type={kind} value={v[k]??""} onChange={e=>change(k,e.target.value)} {...extra}/></label>;

return <div className="modal-backdrop" onMouseDown={e=>e.target===e.currentTarget&&onClose()}>
<form className="editor-modal" onSubmit={e=>{e.preventDefault();onSave(v)}}>
<div className="modal-head">
<div><div className="eyebrow">AFRIVA / OPERATIONS</div><h2>{item?"Edit":"Create"} {promo?"Promotion":"Shipping method"}</h2></div>
<button type="button" className="icon-btn" onClick={onClose}>Ã—</button>
</div>

<div className="editor-grid">
{field("code","Code","text",{required:true,minLength:2,disabled:!!item})}

{promo?<>
<label className="editor-field">Discount type<select value={v.discount_type} onChange={e=>change("discount_type",e.target.value)}>
<option value="percentage">Percentage</option>
<option value="fixed">Fixed amount</option>
</select></label>
{field("discount_value","Discount value","number",{required:true,min:0.01,step:"0.01"})}
{field("min_order_amount","Minimum order amount","number",{min:0,step:"0.01"})}
{field("max_discount_amount","Maximum discount (optional)","number",{min:0,step:"0.01"})}
{field("usage_limit","Total usage limit","number",{min:1})}
{field("per_user_limit","Per-customer limit","number",{min:1})}
</>:<>
{field("name","Method name","text",{required:true,minLength:2})}
{field("base_fee","Base fee (PKR)","number",{required:true,min:0,step:"0.01"})}
{field("free_threshold","Free delivery threshold","number",{min:0,step:"0.01"})}
{field("min_days","Minimum days","number",{min:0,max:90})}
{field("max_days","Maximum days","number",{min:0,max:90})}
{field("sort_order","Sort order","number")}
</>}

{field("description","Description","text")}
<label className="check-field"><input type="checkbox" checked={!!v.is_active} onChange={e=>change("is_active",e.target.checked)}/> Active</label>
{!promo&&<label className="check-field"><input type="checkbox" checked={!!v.is_default} onChange={e=>change("is_default",e.target.checked)}/> Default shipping method</label>}
</div>

<div className="modal-actions">
<button type="button" className="secondary" onClick={onClose}>Cancel</button>
<button className="primary" disabled={busy}>{busy?"Savingâ€¦":"Save changes"}</button>
</div>
</form>
</div>
}

function VariantManager({product,onClose,onNotify,onRefresh}){
const[detail,setDetail]=useState(null);
const[colors,setColors]=useState([]);
const[sizes,setSizes]=useState([]);
const[busy,setBusy]=useState(false);
const[color,setColor]=useState("");
const[size,setSize]=useState("");
const[sku,setSku]=useState("");
const[stock,setStock]=useState(0);
const[error,setError]=useState("");

async function refresh(){
try{
const [d,c,z]=await Promise.all([
api(`/products/${product.id}`),
api("/products/colors"),
api("/products/sizes")
]);
setDetail(d);
setColors(c);
setSizes(z)
}catch(e){setError(e.message)}
}

useEffect(()=>{refresh()},[product.id]);

async function add(e){
e.preventDefault();
setBusy(true);
setError("");
try{
await api(`/products/${product.id}/variants`,{
method:"POST",
body:{
color_id:Number(color),
size_id:Number(size),
sku:sku||null,
stock_quantity:Number(stock)
}
});
setColor("");
setSize("");
setSku("");
setStock(0);
await refresh();
onRefresh();
onNotify("Product variant added")
}catch(e){setError(e.message)}
finally{setBusy(false)}
}

async function update(v){
const next=window.prompt(`Update stock for ${v.color.name} / ${v.size.name}:`,String(v.stock_quantity));
if(next===null)return;
const n=Number(next);
if(!Number.isInteger(n)||n<0){
setError("Stock must be a non-negative whole number");
return
}
try{
await api(`/products/${product.id}/variants/${v.id}`,{method:"PATCH",body:{stock_quantity:n}});
await refresh();
onRefresh();
onNotify("Variant stock updated")
}catch(e){setError(e.message)}
}

async function remove(v){
if(!window.confirm(`Delete ${v.color.name} / ${v.size.name} variant?`))return;
try{
await api(`/products/${product.id}/variants/${v.id}`,{method:"DELETE"});
await refresh();
onRefresh();
onNotify("Variant deleted")
}catch(e){setError(e.message)}
}

return <div className="modal-backdrop" onMouseDown={e=>e.target===e.currentTarget&&onClose()}>
<div className="editor-modal">
<div className="modal-head">
<div><div className="eyebrow">AFRIVA / INVENTORY</div><h2>Variants Â· {product.name}</h2></div>
<button className="icon-btn" onClick={onClose}>Ã—</button>
</div>

{error&&<div className="error">{error}</div>}

<form className="editor-grid" onSubmit={add}>
<label className="editor-field">Color<select required value={color} onChange={e=>setColor(e.target.value)}>
<option value="">Choose color</option>
{colors.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}
</select></label>

<label className="editor-field">Size<select required value={size} onChange={e=>setSize(e.target.value)}>
<option value="">Choose size</option>
{sizes.map(z=><option key={z.id} value={z.id}>{z.name}</option>)}
</select></label>

<label className="editor-field">SKU (optional)<input value={sku} onChange={e=>setSku(e.target.value)} maxLength={64}/></label>
<label className="editor-field">Stock quantity<input type="number" min="0" step="1" value={stock} onChange={e=>setStock(e.target.value)}/></label>

<div className="modal-actions"><button className="primary" disabled={busy||!color||!size}>{busy?"Addingâ€¦":"Add variant"}</button></div>
</form>

<div className="table-scroll">
<table>
<thead><tr><th>COLOR</th><th>SIZE</th><th>SKU</th><th>STOCK</th><th>ACTIONS</th></tr></thead>
<tbody>
{(detail?.variants||[]).map(v=><tr key={v.id}>
<td>{v.color?.name}</td><td>{v.size?.name}</td><td>{v.sku||"â€”"}</td><td>{v.stock_quantity}</td>
<td><div className="row-actions">
<button className="text-btn" onClick={()=>update(v)}>Edit stock</button>
<button className="text-btn danger-text" onClick={()=>remove(v)}>Delete</button>
</div></td>
</tr>)}
</tbody>
</table>
{detail&&!(detail.variants||[]).length&&<div className="empty">No variants created for this product.</div>}
</div>

<div className="modal-actions"><button className="secondary" onClick={onClose}>Close</button></div>
</div>
</div>
}

export default App;




