
from fastapi import Request, HTTPException, Depends
from app.security import require_admin
from fastapi.responses import HTMLResponse, RedirectResponse
from app.database import db
from app.routers.users import session_user
import json


CSS = '''
<style>

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font: 15px system-ui, sans-serif;
    background: #f3f5fa;
    color: #182338;
}

aside {
    position: fixed;
    width: 230px;
    height: 100vh;
    background: #faf7ff;
    padding: 25px;
    border-right: 1px solid #e3d8ff;
    overflow-y: auto;
}

aside h2 {
    color: #7929df;
    margin-bottom: 30px;
}

aside a {
    display: block;
    padding: 14px;
    margin-bottom: 5px;
    color: #51456b;
    text-decoration: none;
    border-radius: 9px;
    transition: 0.2s;
}

aside a:hover {
    background: #ede4ff;
    color: #7929df;
}

main {
    margin-left: 230px;
    padding: 28px;
}

section, form {
    background: white;
    border: 1px solid #e4e7ef;
    border-radius: 14px;
    padding: 22px;
    margin-bottom: 18px;
    box-shadow: 0 3px 12px rgba(0,0,0,0.025);
}

section {
    scroll-margin-top: 20px;
}

button {
    background: #7929df;
    color: white;
    border: 0;
    border-radius: 8px;
    padding: 10px 16px;
    cursor: pointer;
    font-weight: 600;
    transition: 0.2s;
    margin: 3px;
}

button:hover:not(:disabled) {
    filter: brightness(0.90);
    transform: translateY(-1px);
}

button:disabled {
    cursor: not-allowed;
    opacity: 0.65;
}

/* Action buttons */

button.btn-approve {
    background: #16a34a;
    color: white;
}

button.btn-reject {
    background: #dc2626;
    color: white;
}

button.btn-block {
    background: #ea580c;
    color: white;
}

button.btn-unblock {
    background: #2563eb;
    color: white;
}

button.btn-approved {
    background: #dcfce7;
    color: #15803d;
    cursor: default;
    opacity: 1;
}

button.btn-rejected {
    background: #fee2e2;
    color: #b91c1c;
    cursor: default;
    opacity: 1;
}

button.btn-blocked {
    background: #fce7e7;
    color: #991b1b;
    cursor: default;
    opacity: 1;
}

button.btn-pending {
    background: #fef3c7;
    color: #b45309;
    cursor: default;
    opacity: 1;
}

/* Status badges */

.status {
    display: inline-flex;
    align-items: center;
    padding: 6px 12px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 700;
    text-transform: capitalize;
    white-space: nowrap;
}

.status-approved,
.status-active,
.status-paid {
    background: #dcfce7;
    color: #15803d;
}

.status-pending {
    background: #fef3c7;
    color: #b45309;
}

.status-rejected {
    background: #fee2e2;
    color: #dc2626;
}

.status-blocked {
    background: #fce7e7;
    color: #991b1b;
}

.status-available {
    background: #dbeafe;
    color: #1d4ed8;
}

.status-paused, .status-draft,
.status-archived {
    background: #e2e8f0;
    color: #475569;
}

/* Forms */

input, textarea {
    padding: 12px;
    border: 1px solid #ccd2df;
    border-radius: 8px;
    margin: 5px;
    max-width: 100%;
    outline: none;
    font: inherit;
}

input:focus,
textarea:focus {
    border-color: #7929df;
    box-shadow: 0 0 0 3px #7929df15;
}

/* Tables */

table {
    width: 100%;
    border-collapse: collapse;
}

td, th {
    padding: 14px 12px;
    text-align: left;
    border-bottom: 1px solid #eee;
}

th {
    background: #f8f9fc;
    color: #64748b;
    font-size: 12px;
    text-transform: uppercase;
}

tr:hover td {
    background: #faf8ff;
}

td:last-child {
    white-space: nowrap;
}

/* Dashboard cards */

.cards {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 15px;
}

.cards section {
    color: white;
    background: linear-gradient(120deg, #7460c7, #7929df);
}

.cards section:nth-child(2) {
    background: linear-gradient(120deg, #10a783, #22c55e);
}

.cards section:nth-child(3) {
    background: linear-gradient(120deg, #e8a23d, #f5c542);
}

.cards section:nth-child(4) {
    background: linear-gradient(120deg, #10b981, #078d8c);
}

.cards h2 {
    font-size: 30px;
    margin-bottom: 0;
}

.scroll {
    overflow: auto;
}

.empty-state {
    padding: 35px;
    text-align: center;
    color: #94a3b8;
}

/* Toast notifications */

#toast-container {
    position: fixed;
    top: 20px;
    right: 20px;
    z-index: 9999;
    max-width: calc(100vw - 40px);
}

.toast {
    padding: 15px 22px;
    margin-bottom: 10px;
    border-radius: 10px;
    color: white;
    box-shadow: 0 5px 20px #0002;
    animation: toast-in 0.25s ease;
    font-weight: 500;
}

.toast-success {
    background: #16a34a;
}

.toast-error {
    background: #dc2626;
}

.toast-info {
    background: #2563eb;
}

@keyframes toast-in {
    from {
        opacity: 0;
        transform: translateX(25px);
    }

    to {
        opacity: 1;
        transform: translateX(0);
    }
}

/* Login */

.login-card {
    max-width: 440px;
    margin: 10vh auto;
    padding: 35px;
}

.login-card input {
    width: 100%;
    margin: 8px 0;
}

.login-card button {
    width: 100%;
    margin: 15px 0;
}

.login-card h1 {
    text-align: center;
}

#msg {
    color: #dc2626;
}

/* Responsive */

@media(max-width: 1000px) {
    .cards {
        grid-template-columns: repeat(2, 1fr);
    }
}

@media(max-width: 700px) {
    aside {
        position: static;
        width: auto;
        height: auto;
    }

    main {
        margin: 0;
        padding: 15px;
    }

    .cards {
        grid-template-columns: repeat(2, 1fr);
    }

    section {
        padding: 15px;
    }

    .login-card {
        margin: 30px 15px;
    }
}

.toolbar{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:12px 0}.toolbar select{padding:12px;border:1px solid #ccd2df;border-radius:8px;font:inherit}.topbar{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:20px}.profilecard{padding:14px;background:#ede4ff;border-radius:12px;overflow-wrap:anywhere;margin-bottom:20px}.profilecard small{display:block;margin-top:5px}dialog{border:1px solid #ddd;border-radius:18px;padding:24px;width:min(850px,94vw);max-height:85vh;overflow:auto;color:inherit;background:white}dialog::backdrop{background:#18233888}.profilegrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}.profilegrid div{padding:12px;background:#f5f3fa;border-radius:9px;overflow-wrap:anywhere}.profilegrid small{display:block;color:#64748b;margin-bottom:5px}.dark{background:#111827;color:#e5e7eb}.dark aside,.dark section,.dark form,.dark dialog{background:#1f2937;border-color:#374151}.dark aside a,.dark th{color:#ddd6fe}.dark th,.dark tr:hover td,.dark .profilegrid div,.dark .profilecard{background:#293548}.dark td{border-color:#374151}.dark input,.dark select,.dark textarea{background:#111827;color:#e5e7eb;border-color:#475569}.dark aside a:hover{background:#374151}.walletgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}.walletgrid div{padding:18px;border:1px solid #ddd;border-radius:12px}.walletgrid strong{display:block;font-size:24px;margin-top:8px}@media(max-width:500px){.cards{grid-template-columns:1fr}.topbar{align-items:flex-start}}
</style>
'''


JS = '''
<script>

async function api(url, method = 'GET', body) {

    const response = await fetch(url, {
        method: method,
        credentials: 'same-origin',
        headers: {
            'Content-Type': 'application/json'
        },
        body: body === undefined
            ? undefined
            : JSON.stringify(body)
    });

    const data = await response.json();

    if (!response.ok) {
        throw Error(
            typeof data.detail === 'string'
                ? data.detail
                : JSON.stringify(data.detail || data)
        );
    }

    return data;
}


function el(tag, text) {

    const element = document.createElement(tag);

    element.textContent = text ?? '';

    return element;
}


function toast(message, type = 'success') {

    let container = document.getElementById('toast-container');

    if (!container) {

        container = document.createElement('div');
        container.id = 'toast-container';

        document.body.append(container);
    }

    const notification = el('div', message);

    notification.className = 'toast toast-' + type;

    container.append(notification);

    setTimeout(() => notification.remove(), 3500);
}


function statusBadge(status) {

    const value = String(status || 'unknown').toLowerCase();

    const badge = el('span', value);

    badge.className = 'status status-' + value;

    return badge;
}


function table(id, rows, keys, actions) {

    const root = document.getElementById(id);

    if (!root) return;

    root.replaceChildren();

    if (!rows || rows.length === 0) {

        const empty = el('div', 'No records found');

        empty.className = 'empty-state';

        root.append(empty);

        return;
    }

    const t = el('table');
    const h = el('tr');

    keys.forEach(key => {

        h.append(
            el('th', key.replaceAll('_', ' '))
        );
    });

    if(actions) h.append(el('th', 'Action'));

    t.append(h);

    rows.forEach(row => {

        const tr = el('tr');

        keys.forEach(key => {

            const td = el('td');

            if (key === 'status') {

                td.append(statusBadge(row[key]));

            } else if (key === 'active') {

                td.append(
                    statusBadge(
                        row[key] ? 'active' : 'archived'
                    )
                );

            } else {

                td.textContent = row[key] ?? '';
            }

            tr.append(td);
        });

        const actionCell = el('td');

        if (actions) {
            actions(row, actionCell);
        }

        if(actions) tr.append(actionCell);

        t.append(tr);
    });

    root.append(t);
}


function btn(
    root,
    label,
    fn,
    cssClass = '',
    disabled = false
) {

    const button = el('button', label);

    button.type = 'button';
    button.className = cssClass;
    button.disabled = disabled;

    button.onclick = async () => {

        if (disabled || !fn) return;

        const originalText = button.textContent;

        const buttons = Array.from(
            root.querySelectorAll('button')
        );

        const previousStates = buttons.map(
            item => item.disabled
        );

        buttons.forEach(item => {
            item.disabled = true;
        });

        button.textContent = 'Processing...';

        try {

            await fn();

        } catch (error) {

            toast(error.message, 'error');

        } finally {

            button.textContent = originalText;

            buttons.forEach((item, index) => {

                item.disabled = previousStates[index];

            });
        }
    };

    root.append(button, ' ');
}


async function logout() {

    try {

        await api('/api/users/logout', 'POST');

        location.href = '/login';

    } catch (error) {

        toast(error.message, 'error');
    }
}


const enc = encodeURIComponent;
const money = n => '₹' + (Number(n || 0)/100).toFixed(2);
function setText(id,value){const node=document.getElementById(id);if(node)node.textContent=value;}
function toggleTheme(){const dark=document.body.classList.toggle('dark');localStorage.setItem('affiliate-theme',dark?'dark':'light');}
async function loadIdentity(){try{const p=await api('/api/users/me');setText('profileName',p.full_name);setText('profileEmail',p.email);setText('profileRole',p.role);}catch(e){toast(e.message,'error');}}
async function showProfile(username){
 const p=await api('/api/admin/user-profile/'+enc(username));
 const dialog=document.getElementById('profileDialog');const root=document.getElementById('profileDetails');root.replaceChildren();
 const fields=['full_name','email','phone','telegram','country','company','experience','traffic_sources','campaign_types','website','description','terms_accepted','status','created_at','last_login','approved_by','approved_at','rejected_by','rejected_at','blocked_by','blocked_at'];
 for(const key of fields){const item=el('div');item.append(el('small',key.replaceAll('_',' ')),el('strong',Array.isArray(p[key])?p[key].join(', ')||'—':typeof p[key]==='boolean'?(p[key]?'Yes':'No'):p[key]||'—'));root.append(item);}
 table('profileHistory',p.activity_logs||[],['created_at','performed_by','action','old_status','new_status','description']);
 table('profileOffers',p.offer_requests||[],['slug','campaign_name','status']);
 if(!dialog.open)dialog.showModal();
}
async function copyTracking(url){if(navigator.clipboard&&window.isSecureContext){try{await navigator.clipboard.writeText(url);toast('Tracking link copied');return;}catch(e){}}window.prompt('Copy your tracking link:',url);}


</script>
'''


def login_page(role):

    role_json = json.dumps(role)

    register_link = (
        '<a href="/register">Create user account</a>'
        if role == "user"
        else '<a href="/login">Back to user login</a>'
    )

    return CSS + JS + f'''

    <form class="login-card" id="login">

        <h1>{role.title()} Login</h1>

        <p style="text-align:center;color:#64748b">
            Sign in to your secure account
        </p>

        <input
            type="email"
            id="email"
            placeholder="Email address"
            required
        >

        <input
            type="password"
            id="pw"
            placeholder="Password"
            required
        >

        <button id="loginButton">Sign in</button>

        <p id="msg"></p>

        {register_link}

    </form>

    <script>

    document.getElementById('login').onsubmit = async e => {{

        e.preventDefault();

        const button = document.getElementById('loginButton');

        button.disabled = true;
        button.textContent = 'Signing in...';

        try {{

            const data = await api(
                '/api/users/login',
                'POST',
                {{
                    username: document.getElementById('email').value,
                    password: document.getElementById('pw').value
                }}
            );

            if (data.role !== {role_json}) {{

                await api('/api/users/logout', 'POST');

                throw Error('Use the correct role login page');
            }}

            if (data.status !== 'approved') {{

                location.href = '/pending';

            }} else {{

                location.href = {role_json} === 'user'
                    ? '/dashboard'
                    : '/' + {role_json} + '/dashboard';
            }}

        }} catch (error) {{

            document.getElementById('msg').textContent =
                error.message;

        }} finally {{

            button.disabled = false;
            button.textContent = 'Sign in';
        }}
    }};

    </script>
    '''


def shell(role, body, script):

    if role == "user":

        links = [
            ("Dashboard", "#top"),
            ("Offers", "#offers"),
            ("Reports", "#reports"),
            ("Wallet", "#wallet")
        ]

    else:

        links = [
            ("Dashboard", "#top"),
            ("Users", "#users"),
            ("Campaigns", "#campaigns"),
            ("Campaign Studio", "/campaign-studio"),
            ("Offer requests", "#requests"),
            ("Conversions", "#conversions"),
            ("Payments", "#payments"), ("Activity", "#activity")
        ]

    if role == "superadmin":

        links.insert(1, ("Admins", "#admins"))

    navigation = "".join(
        f'<a href="{url}">{name}</a>'
        for name, url in links
    )

    return (
        CSS
        + JS
        + '<aside>'
        + '<h2>AffiliatePanel</h2><div class="profilecard"><strong id="profileName">Loading...</strong><small id="profileEmail"></small><small id="profileRole"></small></div>'
        + navigation
        + '<button onclick="logout()">Logout</button>'
        + '</aside>'
        + '<main id="top"><header class="topbar"><span>Workspace / Dashboard</span><div><button onclick="toggleTheme()">Toggle theme</button><button onclick="load().catch(e=>toast(e.message,\'error\'))">Refresh</button></div></header>'
        + body
        + '</main>'
        + '<script>'
        + script
        + "\nif(localStorage.getItem('affiliate-theme')==='dark')document.body.classList.add('dark');loadIdentity();\n"
        + '</script>'
    )


def dashboard(request: Request, role):

    login_url = (
        "/login"
        if role == "user"
        else "/" + role + "/login"
    )

    try:

        user = session_user(request)

    except HTTPException:

        return RedirectResponse(login_url, 303)

    with db() as c:

        r = c.execute(
            "SELECT role,status FROM users WHERE username=?",
            (user,)
        ).fetchone()

    if not r or r["role"] != role:

        return RedirectResponse(login_url, 303)

    if r["status"] != "approved":

        return RedirectResponse("/pending", 303)

    # =========================================
    # USER DASHBOARD
    # =========================================

    if role == "user":

        body = '''

        <h1>Affiliate Dashboard</h1>

        <p style="color:#64748b">
            Welcome to your affiliate partner dashboard
        </p>

        <div class="cards">

            <section>
                Conversion Rate
                <h2 id="cr">0%</h2>
            </section>

            <section>
                Verified Conversions
                <h2 id="cv">0</h2>
            </section>

            <section>
                Tracked Clicks
                <h2 id="cl">0</h2>
            </section>

            <section>
                Pending Referral Rewards
                <h2 id="bal">₹0.00</h2>
            </section>

        </div>

        <section id="offers">

            <h2>Available Offers</h2>

            <div class="scroll" id="offerlist"></div>

        </section>

        <section id="reports">

            <h2>Approved Offers / Reports</h2>

            <div class="scroll" id="reportlist"></div>

        </section>

        <section id="wallet">

            <h2>My Wallet</h2>

            <div class="walletgrid"><div>Pending payout<strong id="walletPending">—</strong></div><div>Paid rewards<strong id="walletPaid">—</strong></div><div>Reported earnings<strong id="walletEarnings">—</strong></div></div><p>Pending rewards are not a confirmed withdrawable balance.</p>

        </section>

        '''

        script = '''

        async function load() {

            const s = await api('/api/affiliate/stats');

            const o = await api('/api/affiliate/offers');

            const clicks = s.offers.reduce(
                (a, r) => a + Number(r.clicks || 0), 0
            );

            const conversions = s.offers.reduce(
                (a, r) => a + Number(r.conversions || 0), 0
            );

            document.getElementById('cl').textContent =
                clicks;

            document.getElementById('cv').textContent =
                conversions;

            document.getElementById('cr').textContent =
                (clicks ? 100 * conversions / clicks : 0)
                .toFixed(1) + '%';

            document.getElementById('bal').textContent =
                money(s.balance_paise);
            setText('walletPending',money(s.balance_paise));
            setText('walletPaid',money(s.paid_paise));
            setText('walletEarnings',money(s.total_earnings_paise));

            table(
                'offerlist',
                o,
                ['slug', 'name', 'referral_reward', 'status'],
                (r, t) => {

                    if (r.status === 'available') {

                        btn(
                            t,
                            'Request access',
                            async () => {

                                await api(
                                    '/api/affiliate/offers/'
                                    + enc(r.slug)
                                    + '/request',
                                    'POST'
                                );

                                toast('Offer request submitted');

                                await load();
                            }
                        );
                    }

                    if (r.status === 'pending') {

                        btn(
                            t,
                            'Pending approval',
                            null,
                            'btn-pending',
                            true
                        );
                    }

                    if (r.status === 'approved') {

                        btn(
                            t,
                            'Copy link',
                            async () => {

                                const data = await api(
                                    '/api/affiliate/offers/'
                                    + enc(r.slug)
                                    + '/link',
                                    'POST'
                                );

                                const link = new URL(
                                    data.link,
                                    location.origin
                                ).href;

                                await copyTracking(link);
                            },
                            'btn-approve'
                        );
                    }

                    if (r.status === 'rejected') {

                        btn(
                            t,
                            'Rejected',
                            null,
                            'btn-rejected',
                            true
                        );
                    }
                }
            );

            table(
                'reportlist',
                s.offers,
                [
                    'slug',
                    'name',
                    'clicks',
                    'conversions',
                    'referral_reward', 'conversion_rate', 'earnings'
                ]
            );
        }

        load().catch(error => toast(error.message, 'error'));

        '''

        return shell(role, body, script)

    # =========================================
    # ADMIN / SUPER ADMIN DASHBOARD
    # =========================================

    heading = (
        "Super Admin"
        if role == "superadmin"
        else "Admin"
    )

    body = f"<h1>{heading} Dashboard</h1>"

    if role == "superadmin":

        body += '''

        <section id="admins">

            <h2>Manage Admins</h2>

            <form id="newadmin">

                <input
                    id="ae"
                    type="email"
                    required
                    placeholder="Admin email"
                >

                <input
                    id="ap"
                    type="password"
                    minlength="12"
                    required
                    placeholder="Admin password"
                >

                <button>Create Admin</button>

            </form>

            <div class="scroll" id="alist"></div>

        </section>

        '''

    body += '''

    <div class="cards">

        <section>
            Total Users
            <h2 id="totalUsers">0</h2>
        </section>

        <section>
            Approved Users
            <h2 id="approvedUsers">0</h2>
        </section>

        <section>
            Pending Users
            <h2 id="pendingUsers">0</h2>
        </section>

        <section>
            Total Campaigns
            <h2 id="totalCampaigns">0</h2>
        </section>

    </div>

    <section id="users">

        <h2>User Approvals</h2>

        <p style="color:#64748b">
            Approve, reject or block registered users.
        </p>

        <button onclick="load().catch(e=>toast(e.message,'error'))">
            Refresh Users
        </button>

        <div class="toolbar"><input id="userSearch" placeholder="Search name, email, phone, company"><select id="userFilter"><option value="">All statuses</option><option>pending</option><option>approved</option><option>rejected</option><option>blocked</option></select></div><div class="scroll" id="ulist"></div>
        <dialog id="profileDialog"><div class="topbar"><h2>Affiliate profile</h2><button onclick="this.closest('dialog').close()">Close</button></div><div class="profilegrid" id="profileDetails"></div><h3>Activity history</h3><div class="scroll" id="profileHistory"></div><h3>Offer requests</h3><div class="scroll" id="profileOffers"></div></dialog>

    </section>

    <section id="campaigns">

        <h2>Campaigns</h2>

        <div class="toolbar">
            <p>Create and manage advanced campaigns, targeting, caps and events.</p>
            <a href="/campaign-studio" style="display:inline-block;background:#7929df;color:white;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:600">Open Campaign Studio</a>
        </div>

        <div class="scroll" id="clist"></div>

    </section>

    <section id="requests">

        <h2>Offer Requests</h2>

        <div class="scroll" id="rlist"></div>

    </section>

    <section id="conversions">

        <h2>Conversions</h2>

        <div class="scroll" id="vlist"></div>

    </section>

    <section id="payments">

        <h2>Payments</h2>

        <div class="scroll" id="plist"></div>

    </section><section id="activity"><h2>Recent administrator activity</h2><div class="scroll" id="activitylist"></div></section>

    '''

    script = '''

    async function load() {

        const d = await api('/api/admin/overview');

        const clients = d.clients || [];
        try {table('activitylist',await api('/api/admin/activity'),['created_at','performed_by','username','action','description']);}catch(e){toast(e.message,'error');}

        const campaigns = d.campaigns || [];

        // Dashboard statistics

        document.getElementById('totalUsers').textContent =
            clients.length;

        document.getElementById('approvedUsers').textContent =
            clients.filter(
                r => r.status === 'approved'
            ).length;

        document.getElementById('pendingUsers').textContent =
            clients.filter(
                r => r.status === 'pending'
            ).length;

        document.getElementById('totalCampaigns').textContent =
            campaigns.length;


        // =====================================
        // USER APPROVALS
        // =====================================

        window.cachedClients=clients;
        renderUsers();
        function unusedMarker(){}
        /* USER_RENDER_START */
        function renderUsers(){
        const q=document.getElementById('userSearch').value.trim().toLowerCase();
        const filter=document.getElementById('userFilter').value;
        const filtered=clients.map(r=>({...r,status:r.blocked?'blocked':r.status})).filter(r=>(!filter||r.status===filter)&&[r.username,r.full_name,r.phone,r.company].some(v=>String(v||'').toLowerCase().includes(q)));
        table(
            'ulist',
            filtered,
            ['full_name','username','country','company','status','created_at'],
            (r, t) => {

                btn(t,'View Profile',()=>showProfile(r.username));
                async function updateStatus(status) {
                    const reason=prompt('Optional reason for '+status+':','');
                    if(reason===null)return;

                    await api(
                        '/api/affiliate/users/'
                        + enc(r.username)
                        + '/status?status='
                        + enc(status) + '&reason=' + enc(reason),
                        'POST'
                    );

                    toast('User status updated: ' + status);

                    await load();
                }

                if (r.status === 'approved') {

                    btn(
                        t,
                        '✓ Approved',
                        null,
                        'btn-approved',
                        true
                    );

                } else {

                    btn(
                        t,
                        r.status === 'blocked'
                            ? 'Unblock & Approve'
                            : 'Approve',
                        () => updateStatus('approved'),
                        r.status === 'blocked'
                            ? 'btn-unblock'
                            : 'btn-approve'
                    );
                }

                if (r.status === 'rejected') {

                    btn(
                        t,
                        'Rejected',
                        null,
                        'btn-rejected',
                        true
                    );

                } else {

                    btn(
                        t,
                        'Reject',
                        async () => {

                            if (confirm('Reject this user?')) {

                                await updateStatus('rejected');
                            }
                        },
                        'btn-reject'
                    );
                }

                if (r.status === 'blocked') {

                    btn(
                        t,
                        'Blocked',
                        null,
                        'btn-blocked',
                        true
                    );

                } else {

                    btn(
                        t,
                        'Block',
                        async () => {

                            if (confirm('Block this user?')) {

                                await updateStatus('blocked');
                            }
                        },
                        'btn-block'
                    );
                }
            }
        );


        }
        document.getElementById('userSearch').oninput=renderUsers;
        document.getElementById('userFilter').onchange=renderUsers;
        // =====================================
        // CAMPAIGN MANAGEMENT
        // =====================================

        try {
            const campaignRows = await api('/api/campaigns');
            table('clist', campaignRows.map(r => ({...r, status:r.campaign_status || (r.active ? 'active' : 'archived')})),
                ['slug','name','advertiser','campaign_type','referral_reward','status'],
                (r,t) => {
                    btn(t,'Manage',async()=>{location.href='/campaign-studio';});
                    btn(t,r.status==='archived'?'Restore':'Archive',async()=>{
                        if(!confirm('Change campaign status?'))return;
                        await api('/api/campaigns/'+enc(r.slug)+(r.status==='archived'?'/restore':''),r.status==='archived'?'POST':'DELETE');
                        toast('Campaign status updated');await load();
                    },r.status==='archived'?'btn-approve':'btn-block');
                });
        } catch(error) {toast(error.message,'error');}

        // =====================================
        // OFFER APPROVALS
        // =====================================

        const requests = await api(
            '/api/affiliate/requests'
        );

        table(
            'rlist',
            requests,
            ['username', 'slug', 'status'],
            (r, t) => {

                async function review(approve) {

                    await api(
                        '/api/affiliate/requests/'
                        + enc(r.slug)
                        + '/'
                        + enc(r.username)
                        + '?approve='
                        + approve,
                        'POST'
                    );

                    toast(
                        approve
                            ? 'Offer access approved'
                            : 'Offer access rejected'
                    );

                    await load();
                }

                if (r.status === 'approved') {

                    btn(
                        t,
                        '✓ Approved',
                        null,
                        'btn-approved',
                        true
                    );

                } else {

                    btn(
                        t,
                        'Approve',
                        () => review(true),
                        'btn-approve'
                    );
                }

                if (r.status === 'rejected') {

                    btn(
                        t,
                        'Rejected',
                        null,
                        'btn-rejected',
                        true
                    );

                } else {

                    btn(
                        t,
                        'Reject',
                        () => review(false),
                        'btn-reject'
                    );
                }
            }
        );


        // =====================================
        // CONVERSION APPROVALS
        // =====================================

        table(
            'vlist',
            d.conversions || [],
            ['slug', 'external_id', 'status'],
            (r, t) => {

                if (r.status === 'pending') {

                    [true, false].forEach(approve => {

                        btn(
                            t,
                            approve ? 'Approve' : 'Reject',
                            async () => {

                                await api(
                                    '/api/conversions/'
                                    + enc(r.token)
                                    + '/review?approve='
                                    + approve,
                                    'POST'
                                );

                                toast(
                                    approve
                                        ? 'Conversion approved'
                                        : 'Conversion rejected'
                                );

                                await load();
                            },
                            approve
                                ? 'btn-approve'
                                : 'btn-reject'
                        );
                    });

                } else if (r.status === 'approved') {

                    btn(
                        t,
                        '✓ Approved',
                        null,
                        'btn-approved',
                        true
                    );

                } else if (r.status === 'rejected') {

                    btn(
                        t,
                        'Rejected',
                        null,
                        'btn-rejected',
                        true
                    );
                }
            }
        );


        // =====================================
        // PAYMENT MANAGEMENT
        // =====================================

        table(
            'plist',
            d.payouts || [],
            ['kind', 'amount_paise', 'status'],
            (r, t) => {

                if (r.status === 'pending') {

                    btn(
                        t,
                        'Mark Paid',
                        async () => {

                            const reference = prompt(
                                'Enter actual payment reference'
                            );

                            if (!reference || !reference.trim()) {
                                return;
                            }

                            await api(
                                '/api/payments/'
                                + enc(r.token)
                                + '/'
                                + enc(r.kind)
                                + '/paid',
                                'POST',
                                {
                                    reference: reference.trim()
                                }
                            );

                            toast('Payment marked as paid');

                            await load();
                        },
                        'btn-approve'
                    );

                } else if (r.status === 'paid') {

                    btn(
                        t,
                        '✓ Paid',
                        null,
                        'btn-approved',
                        true
                    );
                }
            }
        );


        // =====================================
        // SUPER ADMIN: MANAGE ADMINS
        // =====================================

        if (document.getElementById('alist')) {

            const admins = await api(
                '/api/affiliate/admins'
            );

            table(
                'alist',
                admins,
                ['username', 'status'],
                (r, t) => {

                    const approved =
                        r.status === 'approved';

                    btn(
                        t,
                        approved ? 'Block' : 'Unblock',
                        async () => {

                            if (!confirm(
                                approved
                                    ? 'Block this admin?'
                                    : 'Unblock this admin?'
                            )) return;

                            await api(
                                '/api/affiliate/admins/'
                                + enc(r.username)
                                + '/status?approved='
                                + !approved,
                                'POST'
                            );

                            toast(
                                approved
                                    ? 'Admin blocked'
                                    : 'Admin unblocked'
                            );

                            await load();
                        },
                        approved
                            ? 'btn-block'
                            : 'btn-unblock'
                    );
                }
            );
        }
    }


    // =========================================
    // CREATE ADMIN
    // =========================================

    if (document.getElementById('newadmin')) {

        document.getElementById('newadmin').onsubmit =
            async e => {

                e.preventDefault();

                const form = e.currentTarget;

                const button = form.querySelector('button');

                button.disabled = true;
                button.textContent = 'Creating...';

                try {

                    await api(
                        '/api/affiliate/admins',
                        'POST',
                        {
                            email: document.getElementById('ae').value,
                            password: document.getElementById('ap').value
                        }
                    );

                    toast('Admin created successfully');

                    form.reset();

                    await load();

                } catch (error) {

                    toast(error.message, 'error');

                } finally {

                    button.disabled = false;
                    button.textContent = 'Create Admin';
                }
            };
    }


    load().catch(error => toast(error.message, 'error'));

    '''

    return shell(role, body, script)


def campaign_studio_page(user=Depends(require_admin)):
    from app.campaign_studio import campaign_studio
    return HTMLResponse(campaign_studio())
