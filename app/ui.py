
from html import escape
from urllib.parse import urlencode


STYLE = '''
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Campaign Panel</title>

<style>

* {
    box-sizing: border-box;
}

:root {
    --primary: #635bff;
    --secondary: #9333ea;
    --background: #f5f7fc;
    --text: #172033;
    --muted: #64748b;
    --border: #e2e8f0;
}

body {
    margin: 0;
    font-family: "Segoe UI", Arial, sans-serif;
    background: var(--background);
    color: var(--text);
}

[hidden] {
    display: none !important;
}

a {
    color: var(--primary);
    text-decoration: none;
}

button, input, textarea {
    font: inherit;
}

button {
    cursor: pointer;
    border: none;
    transition: 0.2s;
}

button:hover {
    filter: brightness(0.94);
}

button:disabled {
    opacity: 0.6;
    cursor: wait;
}

.auth-wrapper {
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 30px 16px;
    background: linear-gradient(
        135deg, #312e81, #635bff, #9333ea
    );
}

.auth-card {
    width: 100%;
    max-width: 470px;
    background: white;
    padding: 35px;
    border-radius: 24px;
    box-shadow: 0 25px 80px #0003;
    animation: appear 0.4s ease;
}

@keyframes appear {
    from {
        opacity: 0;
        transform: translateY(15px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.logo {
    width: 58px;
    height: 58px;
    margin: auto;
    display: grid;
    place-items: center;
    border-radius: 17px;
    color: white;
    font-size: 24px;
    font-weight: bold;
    background: linear-gradient(
        135deg, #635bff, #9333ea
    );
}

.auth-title {
    text-align: center;
    margin-bottom: 25px;
}

.auth-title h1 {
    margin: 18px 0 8px;
    font-size: 28px;
}

.subtitle {
    color: var(--muted);
    font-size: 14px;
}

.field {
    margin-bottom: 17px;
}

label {
    display: block;
    font-size: 13px;
    font-weight: 600;
    margin-bottom: 7px;
}

input, textarea {
    width: 100%;
    padding: 13px 14px;
    border: 1px solid var(--border);
    border-radius: 10px;
    outline: none;
    background: #fafbff;
    color: var(--text);
    transition: 0.2s;
}

input:focus, textarea:focus {
    border-color: var(--primary);
    box-shadow: 0 0 0 3px #635bff18;
    background: white;
}

textarea {
    min-height: 110px;
    resize: vertical;
}

.password-wrapper {
    position: relative;
}

.password-wrapper input {
    padding-right: 65px;
}

.password-toggle {
    position: absolute;
    right: 12px;
    top: 50%;
    transform: translateY(-50%);
    background: transparent;
    color: var(--primary);
    font-size: 12px;
    font-weight: 600;
}

.primary-btn {
    background: linear-gradient(
        135deg, #635bff, #9333ea
    );
    color: white;
    border-radius: 10px;
    padding: 13px 20px;
    font-weight: 600;
}

.full-btn {
    width: 100%;
    margin-top: 5px;
}

.secondary-btn {
    background: #eef0ff;
    color: #5145cd;
    border-radius: 9px;
    padding: 11px 16px;
}

.danger-btn {
    background: #fff1f2;
    color: #e11d48;
    border-radius: 9px;
    padding: 10px 14px;
}

.auth-footer {
    text-align: center;
    margin-top: 22px;
    font-size: 14px;
    color: var(--muted);
}

.message {
    padding: 12px;
    margin-bottom: 16px;
    border-radius: 9px;
    font-size: 13px;
    overflow-wrap: anywhere;
}

.message:empty {
    display: none;
}

.error {
    background: #fef2f2;
    color: #b91c1c;
    border: 1px solid #fecaca;
}

.success {
    background: #ecfdf5;
    color: #047857;
    border: 1px solid #a7f3d0;
}

/* Dashboard */

.dashboard {
    min-height: 100vh;
}

.sidebar {
    width: 245px;
    position: fixed;
    top: 0;
    bottom: 0;
    left: 0;
    padding: 25px 16px;
    background: #17152d;
    color: white;
    overflow-y: auto;
}

.brand {
    font-size: 22px;
    font-weight: 700;
    padding: 10px;
    margin-bottom: 35px;
}

.brand span {
    color: #a5a0ff;
}

.nav-btn {
    display: block;
    width: 100%;
    text-align: left;
    padding: 14px;
    margin-bottom: 8px;
    border-radius: 10px;
    background: transparent;
    color: #c7c6d9;
    font-size: 14px;
}

.nav-btn:hover, .nav-btn.active {
    background: #635bff;
    color: white;
}

.content {
    margin-left: 245px;
    padding: 30px;
}

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
    margin-bottom: 25px;
}

.topbar h1 {
    margin: 0 0 6px;
}

.stats-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 18px;
    margin-bottom: 25px;
}

.stat-card, .card {
    background: white;
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 23px;
    box-shadow: 0 4px 15px #17203305;
}

.stat-card p {
    margin: 0;
    color: var(--muted);
    font-size: 14px;
}

.stat-card h2 {
    font-size: 32px;
    margin: 12px 0 0;
    color: var(--primary);
}

.card {
    margin-bottom: 22px;
}

.card h2 {
    margin-top: 0;
    font-size: 20px;
}

.form-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 15px;
}

.campaign-item {
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 18px;
    margin-bottom: 14px;
}

.campaign-item h3 {
    margin: 0 0 10px;
}

.campaign-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 15px;
}

.badge {
    display: inline-block;
    padding: 5px 10px;
    border-radius: 20px;
    font-size: 12px;
    background: #dcfce7;
    color: #15803d;
}

.badge.archived {
    background: #f1f5f9;
    color: #64748b;
}

pre {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    background: #17152d;
    color: #e2e8f0;
    padding: 18px;
    border-radius: 10px;
}

pre:empty {
    display: none;
}

.offer-card {
    max-width: 650px;
    margin: 40px auto;
    padding: 30px;
    background: white;
    border-radius: 20px;
}

.action {
    display: inline-block;
    background: var(--primary);
    color: white;
    padding: 14px 22px;
    border-radius: 10px;
}

@media(max-width: 768px) {

    .sidebar {
        position: relative;
        width: 100%;
    }

    .brand {
        margin-bottom: 10px;
    }

    .content {
        margin-left: 0;
        padding: 15px;
    }

    .stats-grid {
        grid-template-columns: 1fr;
    }

    .form-grid {
        grid-template-columns: 1fr;
    }

    .auth-card {
        padding: 25px;
    }

    .topbar {
        flex-wrap: wrap;
    }
}

</style>
'''


PAGE = STYLE + '''
<body>

<!-- LOGIN PAGE -->

<div class="auth-wrapper" id="loginPage" hidden>

    <div class="auth-card">

        <div class="logo">CP</div>

        <div class="auth-title">
            <h1>Welcome Back</h1>
            <p class="subtitle">
                Sign in to your Campaign Panel
            </p>
        </div>

        <div id="loginMessage" class="message"></div>

        <form id="loginForm">

            <div class="field">
                <label>Email Address</label>
                <input
                    id="loginEmail"
                    type="email"
                    placeholder="Enter your email"
                    autocomplete="email"
                    required
                >
            </div>

            <div class="field">
                <label>Password</label>

                <div class="password-wrapper">
                    <input
                        id="loginPassword"
                        type="password"
                        placeholder="Enter your password"
                        autocomplete="current-password"
                        required
                    >

                    <button
                        type="button"
                        class="password-toggle"
                        onclick="togglePassword('loginPassword', this)"
                    >Show</button>
                </div>
            </div>

            <button class="primary-btn full-btn">
                Sign In
            </button>

        </form>

        <div class="auth-footer">
            Don't have an account?
            <a href="/register">Create Account</a>
        </div>

    </div>

</div>


<!-- REGISTRATION PAGE -->

<div class="auth-wrapper" id="registerPage" hidden>

    <div class="auth-card">

        <div class="logo">CP</div>

        <div class="auth-title">
            <h1>Create Account</h1>
            <p class="subtitle">
                Start managing your campaigns today
            </p>
        </div>

        <div id="registerMessage" class="message"></div>

        <form id="registerForm">

            <div class="field">
                <label>Full Name</label>
                <input
                    id="fullName"
                    placeholder="Enter your full name"
                    minlength="2"
                    maxlength="100"
                    required
                >
            </div>

            <div class="field">
                <label>Email Address</label>
                <input
                    id="registerEmail"
                    type="email"
                    placeholder="example@gmail.com"
                    required
                >
            </div>

            <div class="field">
                <label>Phone Number</label>
                <input
                    id="phone"
                    type="tel"
                    minlength="10"
                    maxlength="20"
                    placeholder="+91 9876543210"
                    required
                >
            </div>

            <div class="field">
                <label>Telegram ID (Optional)</label>
                <input
                    id="telegram"
                    maxlength="30"
                    placeholder="@username"
                >
            </div>

            <div class="field">
                <label>Password</label>

                <div class="password-wrapper">

                    <input
                        id="registerPassword"
                        type="password"
                        minlength="10"
                        maxlength="128"
                        placeholder="Minimum 10 characters"
                        autocomplete="new-password"
                        required
                    >

                    <button
                        type="button"
                        class="password-toggle"
                        onclick="togglePassword('registerPassword', this)"
                    >Show</button>

                </div>
            </div>

            <div class="field">
                <label>Confirm Password</label>

                <div class="password-wrapper">

                    <input
                        id="confirmPassword"
                        type="password"
                        placeholder="Confirm your password"
                        autocomplete="new-password"
                        required
                    >

                    <button
                        type="button"
                        class="password-toggle"
                        onclick="togglePassword('confirmPassword', this)"
                    >Show</button>

                </div>
            </div>

            <button class="primary-btn full-btn">
                Create Account
            </button>

        </form>

        <div class="auth-footer">
            Already have an account?
            <a href="/login">Sign In</a>
        </div>

    </div>

</div>


<!-- DASHBOARD -->

<div class="dashboard" id="dashboard" hidden>

    <aside class="sidebar">

        <div class="brand">
            Campaign<span>Panel</span>
        </div>

        <button class="nav-btn active"
            onclick="navigate('overview', this)">
            Overview
        </button>

        <button class="nav-btn"
            onclick="navigate('createCampaign', this)">
            Create Campaign
        </button>

        <button class="nav-btn"
            onclick="navigate('campaignList', this)">
            My Campaigns
        </button>

        <button class="nav-btn"
            onclick="navigate('referralSection', this)">
            Referral Links
        </button>

        <button class="nav-btn"
            onclick="navigate('uploadSection', this)">
            File Uploads
        </button>

        <button class="nav-btn"
            onclick="window.open('/docs', '_blank')">
            API Documentation
        </button>

        <button class="nav-btn" onclick="location.href='/client/reports'">Reports</button>
        <button class="nav-btn" onclick="logout()">
            Logout
        </button>

    </aside>

    <main class="content">

        <div class="topbar">

            <div>
                <h1>Dashboard</h1>
                <span class="subtitle" id="welcome">
                    Manage your campaigns
                </span>
            </div>

            <button class="primary-btn"
                onclick="resetForm(); navigate('createCampaign')">
                + New Campaign
            </button>

        </div>

        <div id="status" class="message"></div>

        <!-- OVERVIEW -->

        <div id="overview" class="dashboard-section">

            <div class="stats-grid">

                <div class="stat-card">
                    <p>Total Campaigns</p>
                    <h2 id="totalCampaigns">0</h2>
                </div>

                <div class="stat-card">
                    <p>Active Campaigns</p>
                    <h2 id="activeCampaigns">0</h2>
                </div>

                <div class="stat-card">
                    <p>Archived Campaigns</p>
                    <h2 id="archivedCampaigns">0</h2>
                </div>

            </div>

            <div class="card">
                <h2>Campaign Management</h2>
                <p class="subtitle">
                    Create campaigns, generate referral links
                    and manage your uploaded files.
                </p>

                <button class="primary-btn"
                    onclick="navigate('campaignList')">
                    View Campaigns
                </button>
            </div>

        </div>


        <!-- CREATE CAMPAIGN -->

        <div id="createCampaign"
            class="dashboard-section" hidden>

            <div class="card">

                <h2>Create / Edit Campaign</h2>

                <form id="campaign">

                    <div class="form-grid">

                        <div class="field">
                            <label>Campaign Short Name</label>
                            <input name="slug"
                                placeholder="my-campaign"
                                required>
                        </div>

                        <div class="field">
                            <label>Campaign Name</label>
                            <input name="name"
                                placeholder="Campaign name"
                                required>
                        </div>

                    </div>

                    <div class="field">
                        <label>Tracking URL</label>
                        <input name="url" type="url"
                            placeholder="https://..."
                            required>
                    </div>

                    <div class="form-grid">

                        <div class="field">
                            <label>User Reward</label>
                            <input name="reward"
                                type="number" min="0"
                                step="any" required>
                        </div>

                        <div class="field">
                            <label>Referral Reward</label>
                            <input name="referral_reward"
                                type="number" min="0"
                                step="any" required>
                        </div>

                    </div>

                    <div class="field">
                        <label>Telegram Username</label>
                        <input name="telegram"
                            placeholder="@username">
                    </div>

                    <div class="field">
                        <label>Campaign Instructions</label>
                        <textarea name="steps"
                            placeholder="Up to 4 steps, one per line">
                        </textarea>
                    </div>

                    <button class="primary-btn">
                        Save Campaign
                    </button>

                    <button type="button"
                        class="secondary-btn"
                        onclick="resetForm()">
                        Reset
                    </button>

                </form>

            </div>

        </div>


        <!-- CAMPAIGN LIST -->

        <div id="campaignList"
            class="dashboard-section" hidden>

            <div class="card">
                <h2>Your Campaigns</h2>
                <div id="items"></div>
            </div>

        </div>


        <!-- REFERRAL SECTION -->

        <div id="referralSection"
            class="dashboard-section" hidden>

            <div class="card">

                <h2>Generate Referral Link</h2>

                <div class="field">
                    <label>Campaign Short Name</label>
                    <input id="refslug"
                        placeholder="Enter campaign short name">
                </div>

                <button class="primary-btn"
                    onclick="makeRef($('refslug').value)">
                    Generate Link
                </button>

            </div>

        </div>


        <!-- FILE UPLOAD -->

        <div id="uploadSection"
            class="dashboard-section" hidden>

            <div class="card">

                <h2>Upload File</h2>

                <div class="field">
                    <input type="file" id="file">
                </div>

                <button class="primary-btn" onclick="upload()">
                    Upload File
                </button>

            </div>

        </div>

        <pre id="output"></pre>

    </main>

</div>


<script>

const $ = id => document.getElementById(id);

let editing = null;


// API request handler

async function api(path, method = 'GET', data) {

    const opts = {
        method,
        credentials: 'same-origin'
    };

    if (data instanceof FormData) {

        opts.body = data;

    } else if (data !== undefined) {

        opts.headers = {
            'Content-Type': 'application/json'
        };

        opts.body = JSON.stringify(data);
    }

    const response = await fetch(path, opts);

    const result = await response.json().catch(() => ({}));

    if (!response.ok) {

        let detail = result.detail || 'Request failed';

        if (Array.isArray(detail)) {

            detail = detail.map(error => {

                const field = error.loc?.slice(1).join(' ') || '';

                return field + ': ' + error.msg;

            }).join(' | ');
        }

        throw new Error(detail);
    }

    return result;
}


// User friendly messages

function message(id, text, type = 'error') {

    $(id).textContent = text;
    $(id).className = 'message ' + type;
}


async function run(fn) {

    try {

        message('status', '');
        await fn();

    } catch (error) {

        message('status', error.message);
    }
}


// Password visibility

function togglePassword(id, button) {

    const input = $(id);

    input.type = input.type === 'password'
        ? 'text'
        : 'password';

    button.textContent = input.type === 'password'
        ? 'Show'
        : 'Hide';
}


// Page management

function showPage(id) {

    for (const page of [
        'loginPage',
        'registerPage',
        'dashboard'
    ]) {

        $(page).hidden = page !== id;
    }
}


function navigate(id, button) {

    document.querySelectorAll('.dashboard-section')
        .forEach(section => section.hidden = true);

    $(id).hidden = false;

    $('output').textContent = '';

    document.querySelectorAll('.nav-btn')
        .forEach(btn => btn.classList.remove('active'));

    if (button) {
        button.classList.add('active');
    }
}


// Registration

$('registerForm').onsubmit = async event => {

    event.preventDefault();

    const button = event.submitter;

    const data = {

        full_name: $('fullName').value.trim(),

        email: $('registerEmail').value.trim().toLowerCase(),

        phone: $('phone').value.trim(),

        telegram: $('telegram').value.trim(),

        password: $('registerPassword').value,

        confirm_password: $('confirmPassword').value
    };

    if (data.password !== data.confirm_password) {

        message(
            'registerMessage',
            'Passwords do not match.'
        );

        return;
    }

    if (data.password.length < 10) {

        message(
            'registerMessage',
            'Password must contain at least 10 characters.'
        );

        return;
    }

    button.disabled = true;
    button.textContent = 'Creating Account...';

    try {

        await api('/api/users/register', 'POST', data);

        message(
            'registerMessage',
            'Account created successfully! Redirecting to login...',
            'success'
        );

        setTimeout(() => {

            location.href = '/login';

        }, 1200);

    } catch (error) {

        message('registerMessage', error.message);

    } finally {

        button.disabled = false;
        button.textContent = 'Create Account';
    }
};


// Login

$('loginForm').onsubmit = async event => {

    event.preventDefault();

    const button = event.submitter;

    button.disabled = true;
    button.textContent = 'Signing In...';

    try {

        await api('/api/users/login', 'POST', {

            username: $('loginEmail').value.trim().toLowerCase(),

            password: $('loginPassword').value
        });

        location.href = '/dashboard';

    } catch (error) {

        message('loginMessage', error.message);

    } finally {

        button.disabled = false;
        button.textContent = 'Sign In';
    }
};


// Logout

async function logout() {

    try {

        await api('/api/users/logout', 'POST');

        location.href = '/login';

    } catch (error) {

        message('status', error.message);
    }
}


// Campaign reset

function resetForm() {

    editing = null;

    $('campaign').reset();

    $('campaign').elements.slug.readOnly = false;
}


// Campaign create/update

$('campaign').onsubmit = event => {

    event.preventDefault();

    run(async () => {

        const data = Object.fromEntries(
            new FormData(event.target)
        );

        data.reward = Number(data.reward);

        data.referral_reward = Number(data.referral_reward);

        data.steps = data.steps
            .split('\\n')
            .map(step => step.trim())
            .filter(Boolean);

        if (data.steps.length > 4) {
            throw new Error('Maximum 4 steps allowed.');
        }

        await api(

            '/api/campaigns' +
                (editing ? '/' + encodeURIComponent(editing) : ''),

            editing ? 'PUT' : 'POST',

            data
        );

        resetForm();

        await refresh();

        navigate('campaignList');

        message(
            'status',
            'Campaign saved successfully.',
            'success'
        );
    });
};


// Refresh dashboard

async function refresh() {

    const user = await api('/api/users/me');

    $('welcome').textContent =
        'Welcome, ' + (user.full_name || user.username || 'User');

    if (user.role === 'admin') { location.href='/admin/dashboard'; return; }
    const campaigns = await api('/api/campaigns');

    $('totalCampaigns').textContent = campaigns.length;

    $('activeCampaigns').textContent =
        campaigns.filter(c => c.active).length;

    $('archivedCampaigns').textContent =
        campaigns.filter(c => !c.active).length;

    const items = $('items');

    items.replaceChildren();

    if (!campaigns.length) {

        items.textContent = 'No campaigns created yet.';

        return;
    }

    for (const campaign of campaigns) {

        const div = document.createElement('div');

        div.className = 'campaign-item';

        const title = document.createElement('h3');

        title.textContent = campaign.name;

        div.append(title);
        const publicRef=document.createElement('a');
        publicRef.href='/refer/'+encodeURIComponent(campaign.slug);
        publicRef.textContent='Public Refer & Earn';
        publicRef.target='_blank'; publicRef.rel='noopener'; div.append(publicRef);

        const badge = document.createElement('span');

        badge.className = campaign.active
            ? 'badge'
            : 'badge archived';

        badge.textContent = campaign.active
            ? 'Active'
            : 'Archived';

        div.append(badge);

        const description = document.createElement('p');

        description.className = 'subtitle';

        description.textContent =
            'Short name: ' + campaign.slug +
            ' | User reward: ₹' + campaign.reward +
            ' | Referral reward: ₹' + campaign.referral_reward;

        div.append(description);

        const link = document.createElement('a');

        link.href = '/offer/' + encodeURIComponent(campaign.slug);

        link.target = '_blank';

        link.rel = 'noopener noreferrer';

        link.textContent = 'Open Campaign';

        div.append(link);

        const actions = document.createElement('div');

        actions.className = 'campaign-actions';

        const buttons = [

            ['Edit', () => {

                editing = campaign.slug;

                for (const key of [
                    'slug',
                    'name',
                    'url',
                    'reward',
                    'referral_reward',
                    'telegram',
                    'steps'
                ]) {

                    $('campaign').elements[key].value =
                        key === 'steps'
                            ? campaign[key].join('\\n')
                            : campaign[key];
                }

                $('campaign').elements.slug.readOnly = true;

                navigate('createCampaign');
            }],

            [campaign.active ? 'Archive' : 'Restore', () => {

                run(async () => {

                    await api(

                        '/api/campaigns/' +
                        encodeURIComponent(campaign.slug) +
                        (campaign.active ? '' : '/restore'),

                        campaign.active ? 'DELETE' : 'POST'
                    );

                    await refresh();
                });
            }],

            ['Referral Link', () => {

                navigate('referralSection');

                $('refslug').value = campaign.slug;

                makeRef(campaign.slug);
            }],

            ['Referral Checker', () => {

                run(async () => {

                    show(await api(
                        '/api/campaigns/' +
                        encodeURIComponent(campaign.slug) +
                        '/stats'
                    ));
                });
            }]
        ];

        for (const [label, fn] of buttons) {

            const button = document.createElement('button');

            button.className = 'secondary-btn';

            button.textContent = label;

            button.onclick = fn;

            actions.append(button);
        }

        div.append(actions);

        items.append(div);
    }
}


// Display API output

function show(data) {

    $('output').textContent =
        typeof data === 'string'
            ? data
            : JSON.stringify(data, null, 2);
}


// Referral link generation

function makeRef(slug) {

    run(async () => {

        if (!slug.trim()) {

            throw new Error('Enter campaign short name.');
        }

        const data = await api(

            '/api/campaigns/' +
            encodeURIComponent(slug.trim()) +
            '/referrals',

            'POST'
        );

        show(location.origin + data.link);

        message(
            'status',
            'Referral link generated successfully.',
            'success'
        );
    });
}


// File upload

function upload() {

    run(async () => {

        const file = $('file').files[0];

        if (!file) {

            throw new Error('Please select a file.');
        }

        const form = new FormData();

        form.append('file', file);

        show(await api('/api/uploads', 'POST', form));

        message(
            'status',
            'File uploaded successfully.',
            'success'
        );
    });
}


// Initialize application

async function initialize() {

    const path = location.pathname;

    if (path === '/register') {

        showPage('registerPage');

        return;
    }

    if (path === '/login') {

        showPage('loginPage');

        return;
    }

    try {

        await api('/api/users/me');

    } catch (error) {

        showPage('loginPage');

        return;
    }

    showPage('dashboard');

    await run(refresh);
}

initialize();

</script>

</body>
'''


# Public campaign offer page

def offer_page(c, refer):

    slug = escape(c["slug"])

    name = escape(c["name"])

    steps = "".join(
        "<li>" + escape(step) + "</li>"
        for step in c["steps"]
    )

    query = (
        "?" + urlencode({"refer": refer})
        if refer else ""
    )

    return STYLE + f"""
    <main class="offer-card">

        <div class="logo">CP</div>

        <h1>{name}</h1>

        <h2>Reward: ₹{c["reward"]}</h2>

        <p class="subtitle">
            Eligibility and payment require
            advertiser verification.
        </p>

        <h3>How to complete</h3>

        <ol>{steps}</ol>

        <form method="post" action="/offer/{slug}/start">
            <label>Mobile number</label>
            <input name="phone" pattern="[6-9][0-9]{{9}}" required>
            <input type="hidden" name="refer" value="{escape(refer or '')}">
            <p>Your number is stored for reward administration. It is not sent to the advertiser.</p>
            <button class="action">Continue to Offer</button>
        </form>
        <p><a href="/refer/{slug}">Refer & Earn</a></p>

        <p>
            <a href="/">Campaign Panel</a>
        </p>

    </main>
    """
