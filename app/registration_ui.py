
def registration_page():

    return r'''
<!DOCTYPE html>
<html lang="en">
<head>

<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<title>Affiliate Registration</title>

<style>

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: system-ui, sans-serif;
    background: #f4f3fa;
    color: #172033;
}

.container {
    max-width: 1150px;
    margin: 45px auto;
    display: grid;
    grid-template-columns: 340px 1fr;
    background: white;
    border-radius: 22px;
    overflow: hidden;
    box-shadow: 0 15px 60px #29204412;
}

.sidebar {
    background: linear-gradient(150deg, #48169c, #7929df, #9b65ee);
    padding: 40px 30px;
    color: white;
}

.brand {
    font-size: 27px;
    font-weight: 800;
    margin-bottom: 60px;
}

.sidebar h1 {
    font-size: 36px;
    line-height: 1.2;
}

.sidebar p {
    line-height: 1.8;
    color: #eee4ff;
}

.feature {
    background: #ffffff15;
    border: 1px solid #ffffff20;
    border-radius: 12px;
    padding: 17px;
    margin-top: 15px;
}

.content {
    padding: 40px;
}

h1 {
    margin-top: 0;
}

.subtitle {
    color: #64748b;
    font-size: 14px;
    margin-bottom: 30px;
}

.section-title {
    font-size: 17px;
    font-weight: 700;
    padding-bottom: 12px;
    border-bottom: 1px solid #e8e5ef;
    margin-top: 30px;
    margin-bottom: 20px;
}

.grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 20px;
}

.field {
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.full {
    grid-column: 1 / -1;
}

label {
    font-size: 13px;
    font-weight: 600;
    color: #344054;
}

.required {
    color: #dc2626;
}

input, select, textarea {
    width: 100%;
    padding: 13px 14px;
    border: 1px solid #d9dce7;
    border-radius: 9px;
    background: #fcfcfe;
    font: inherit;
    outline: none;
    transition: 0.2s;
}

input:focus, select:focus, textarea:focus {
    border-color: #7929df;
    box-shadow: 0 0 0 4px #7929df12;
}

textarea {
    resize: vertical;
    min-height: 90px;
}

.options {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
}

.option {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 11px 15px;
    border: 1px solid #e0dce9;
    border-radius: 8px;
    cursor: pointer;
    font-weight: 500;
}

.option:has(input:checked) {
    background: #f3eaff;
    border-color: #7929df;
    color: #7929df;
}

input[type="checkbox"],
input[type="radio"] {
    width: 16px;
    height: 16px;
    accent-color: #7929df;
    cursor: pointer;
}

.password-box {
    position: relative;
}

.password-box input {
    padding-right: 65px;
}

.show-password {
    position: absolute;
    right: 12px;
    top: 14px;
    color: #7929df;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    border: none;
    background: transparent;
}

.strength {
    height: 5px;
    background: #e5e7eb;
    border-radius: 10px;
    overflow: hidden;
}

#strengthBar {
    height: 100%;
    width: 0%;
    transition: 0.3s;
}

#strengthText {
    font-size: 12px;
    color: #64748b;
}

.notice {
    padding: 15px;
    border: 1px solid #ddd0fa;
    border-radius: 10px;
    background: #f7f2ff;
    color: #6842a5;
    font-size: 13px;
    line-height: 1.6;
    margin: 22px 0;
}

.submit-btn {
    width: 100%;
    padding: 16px;
    background: linear-gradient(120deg, #6824cf, #9339ec);
    color: white;
    border: none;
    border-radius: 10px;
    font-size: 15px;
    font-weight: 700;
    cursor: pointer;
    transition: 0.2s;
}

.submit-btn:hover {
    box-shadow: 0 6px 20px #7929df40;
}

.submit-btn:disabled {
    opacity: 0.6;
    cursor: not-allowed;
}

.login-link {
    text-align: center;
    margin-top: 22px;
    font-size: 14px;
    color: #64748b;
}

a {
    color: #7929df;
    text-decoration: none;
    font-weight: 600;
}

.message {
    display: none;
    padding: 15px;
    margin: 15px 0;
    border-radius: 9px;
    font-size: 14px;
}

.error {
    display: block;
    background: #fee2e2;
    color: #b91c1c;
}

.success {
    display: block;
    background: #dcfce7;
    color: #15803d;
}

@media(max-width: 850px) {

    .container {
        grid-template-columns: 1fr;
        margin: 15px;
    }

    .sidebar {
        padding: 25px;
    }

    .brand {
        margin-bottom: 20px;
    }

    .sidebar h1 {
        font-size: 27px;
    }

    .feature {
        display: none;
    }

    .content {
        padding: 25px;
    }
}

@media(max-width: 500px) {

    .grid {
        grid-template-columns: 1fr;
    }

    .content {
        padding: 20px;
    }
}

</style>

</head>

<body>

<div class="container">

    <div class="sidebar">

        <div class="brand">AffiliatePanel</div>

        <h1>Grow Your Affiliate Business.</h1>

        <p>
            Join our performance marketing platform
            and discover new earning opportunities.
        </p>

        <div class="feature">
            &#10003; Premium Affiliate Campaigns
        </div>

        <div class="feature">
            &#10003; Performance Tracking
        </div>

        <div class="feature">
            &#10003; Real-time Reports
        </div>

        <div class="feature">
            &#10003; Dedicated Account Management
        </div>

    </div>

    <div class="content">

        <h1>Create Affiliate Account</h1>

        <p class="subtitle">
            Complete your profile to join our affiliate network.
        </p>

        <form id="registerForm">

            <div class="section-title">
                01. Personal Information
            </div>

            <div class="grid">

                <div class="field">

                    <label>
                        Full Name <span class="required">*</span>
                    </label>

                    <input
                        id="full_name" minlength="2" maxlength="100"
                        placeholder="Enter full name"
                        autocomplete="name"
                        required
                    >

                </div>

                <div class="field">

                    <label>
                        Email Address <span class="required">*</span>
                    </label>

                    <input
                        type="email"
                        id="email"
                        placeholder="you@example.com"
                        autocomplete="email"
                        required
                    >

                </div>

                <div class="field">

                    <label>
                        Mobile Number <span class="required">*</span>
                    </label>

                    <input
                        type="tel"
                        id="phone"
                        placeholder="+91 Mobile number"
                        autocomplete="tel"
                        required
                    >

                </div>

                <div class="field">

                    <label>Telegram Username</label>

                    <input
                        id="telegram" maxlength="30"
                        placeholder="@username"
                    >

                </div>

                <div class="field">

                    <label>Country</label>

                    <select id="country">

                        <option value="India">India</option>
                        <option value="USA">United States</option>
                        <option value="UK">United Kingdom</option>
                        <option value="Canada">Canada</option>
                        <option value="UAE">UAE</option>
                        <option value="Other">Other</option>

                    </select>

                </div>

                <div class="field">

                    <label>Company Name (Optional)</label>

                    <input
                        id="company" maxlength="150"
                        placeholder="Your company name"
                    >

                </div>

            </div>

            <div class="section-title">
                02. Affiliate Information
            </div>

            <div class="grid">

                <div class="field full">

                    <label>Affiliate Marketing Experience</label>

                    <select id="experience">

                        <option value="beginner">
                            Beginner
                        </option>

                        <option value="0-6 months">
                            0 - 6 Months
                        </option>

                        <option value="6-12 months">
                            6 - 12 Months
                        </option>

                        <option value="1-2 years">
                            1 - 2 Years
                        </option>

                        <option value="2+ years">
                            More than 2 Years
                        </option>

                    </select>

                </div>

                <div class="field full">

                    <label>Traffic Sources</label>

                    <div class="options">

                        <label class="option">
                            <input type="checkbox"
                                   name="traffic"
                                   value="Social Media">
                            Social Media
                        </label>

                        <label class="option">
                            <input type="checkbox"
                                   name="traffic"
                                   value="Google Ads">
                            Google Ads
                        </label>

                        <label class="option">
                            <input type="checkbox"
                                   name="traffic"
                                   value="Facebook Ads">
                            Facebook Ads
                        </label>

                        <label class="option">
                            <input type="checkbox"
                                   name="traffic"
                                   value="Organic">
                            Organic
                        </label>

                        <label class="option">
                            <input type="checkbox"
                                   name="traffic"
                                   value="Email">
                            Email Marketing
                        </label>

                        <label class="option">
                            <input type="checkbox"
                                   name="traffic"
                                   value="Other">
                            Other
                        </label>

                    </div>

                </div>

                <div class="field full">

                    <label>Preferred Campaign Types</label>

                    <div class="options">

                        <label class="option">
                            <input type="checkbox"
                                   name="campaign_type"
                                   value="CPI">
                            CPI
                        </label>

                        <label class="option">
                            <input type="checkbox"
                                   name="campaign_type"
                                   value="CPA">
                            CPA
                        </label>

                        <label class="option">
                            <input type="checkbox"
                                   name="campaign_type"
                                   value="CPL">
                            CPL
                        </label>

                        <label class="option">
                            <input type="checkbox"
                                   name="campaign_type"
                                   value="CPS">
                            CPS
                        </label>

                        <label class="option">
                            <input type="checkbox"
                                   name="campaign_type"
                                   value="CPC">
                            CPC
                        </label>

                    </div>

                </div>

                <div class="field full">

                    <label>Website / Social Media URL</label>

                    <input
                        type="url"
                        id="website"
                        placeholder="https://example.com"
                    >

                </div>

                <div class="field full">

                    <label>Tell us about your traffic</label>

                    <textarea
                        id="description" maxlength="2000"
                        placeholder="Describe how you promote campaigns..."
                    ></textarea>

                </div>

            </div>

            <div class="section-title">
                03. Account Security
            </div>

            <div class="grid">

                <div class="field">

                    <label>
                        Password <span class="required">*</span>
                    </label>

                    <div class="password-box">

                        <input
                            type="password"
                            id="password"
                            minlength="10" maxlength="128"
                            autocomplete="new-password"
                            placeholder="Create password"
                            required
                        >

                        <button
                            type="button"
                            class="show-password"
                            onclick="togglePassword('password', this)"
                        >Show</button>

                    </div>

                    <div class="strength">
                        <div id="strengthBar"></div>
                    </div>

                    <span id="strengthText">
                        Minimum 10 characters
                    </span>

                </div>

                <div class="field">

                    <label>
                        Confirm Password
                        <span class="required">*</span>
                    </label>

                    <div class="password-box">

                        <input
                            type="password"
                            id="confirm_password" minlength="10" maxlength="128"
                            autocomplete="new-password"
                            placeholder="Confirm password"
                            required
                        >

                        <button
                            type="button"
                            class="show-password"
                            onclick="togglePassword('confirm_password', this)"
                        >Show</button>

                    </div>

                </div>

            </div>

            <div class="notice">

                Your account will be reviewed by an administrator.
                You can access affiliate campaigns after approval.

            </div>

            <label class="option">

                <input
                    type="checkbox"
                    id="terms"
                    required
                >

                I confirm that my registration details are accurate.

            </label>

            <div id="message" class="message"></div>

            <br>

            <button
                type="submit"
                class="submit-btn"
                id="submitButton"
            >
                Create Affiliate Account
            </button>

        </form>

        <div class="login-link">

            Already have an account?

            <a href="/login">Sign In</a>

        </div>

    </div>

</div>

<script>

const $ = id => document.getElementById(id);


function togglePassword(id, button) {

    const field = $(id);

    const hidden = field.type === 'password';

    field.type = hidden ? 'text' : 'password';

    button.textContent = hidden ? 'Hide' : 'Show';
}


$('password').addEventListener('input', function() {

    const value = this.value;

    let score = 0;

    if (value.length >= 10) score++;
    if (/[A-Z]/.test(value)) score++;
    if (/[a-z]/.test(value)) score++;
    if (/[0-9]/.test(value)) score++;
    if (/[^A-Za-z0-9]/.test(value)) score++;

    const colors = [
        '#e5e7eb',
        '#dc2626',
        '#ef4444',
        '#f59e0b',
        '#22c55e',
        '#15803d'
    ];

    const labels = [
        'Enter password',
        'Very weak',
        'Weak',
        'Medium',
        'Strong',
        'Very strong'
    ];

    $('strengthBar').style.width = (score * 20) + '%';

    $('strengthBar').style.background = colors[score];

    $('strengthText').textContent = value.length < 10 ? 'Minimum 10 characters' : labels[score];
});


function showMessage(text, type) {

    $('message').textContent = text;

    $('message').className = 'message ' + type;
}


$('registerForm').addEventListener('submit', async function(e) {

    e.preventDefault();

    if ($('password').value !== $('confirm_password').value) {

        showMessage('Passwords do not match.', 'error');

        return;
    }

    if ($('password').value.length < 10) {
        showMessage('Password must contain at least 10 characters.', 'error');
        return;
    }

    const button = $('submitButton');

    button.disabled = true;

    button.textContent = 'Creating account...';

    const payload = {

        full_name: $('full_name').value.trim(),

        email: $('email').value.trim(),

        phone: $('phone').value.trim(),

        telegram: $('telegram').value.trim(),

        password: $('password').value,

        country: $('country').value,
        company: $('company').value.trim(),
        experience: $('experience').value,
        traffic_sources: Array.from(document.querySelectorAll('input[name="traffic"]:checked'), el => el.value),
        campaign_types: Array.from(document.querySelectorAll('input[name="campaign_type"]:checked'), el => el.value),
        website: $('website').value.trim() || null,
        description: $('description').value.trim(),
        terms_accepted: $('terms').checked,
        confirm_password: $('confirm_password').value

    };

    try {

        const response = await fetch('/api/users/register', {

            method: 'POST',

            headers: {
                'Content-Type': 'application/json'
            },

            body: JSON.stringify(payload)

        });

        const data = await response.json();

        if (!response.ok) {

            throw new Error(

                typeof data.detail === 'string'

                    ? data.detail

                    : (Array.isArray(data.detail)
                        ? data.detail.map(item => `${item.loc?.slice(1).join('.') || 'Field'}: ${item.msg}`).join(' | ')
                        : 'Registration failed')

            );
        }

        showMessage(
            'Registration successful! Your account requires admin approval.',
            'success'
        );

        setTimeout(() => {

            location.href = '/login';

        }, 2000);

    } catch (error) {

        showMessage(error.message, 'error');

        button.disabled = false;

        button.textContent = 'Create Affiliate Account';
    }
});

</script>

</body>

</html>
'''
