import secrets
from html import escape
from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import HTMLResponse
from app.database import db
from app.routers.campaigns import public
from app.routers.offers import phone_number
from app.ui import STYLE
router=APIRouter()
@router.get('/refer/{slug}',response_class=HTMLResponse)
def page(slug:str):
    c=public(slug)
    return STYLE+f'<main class="offer-card"><h1>Refer & Earn: {escape(c["name"])}</h1><form method="post"><label>Mobile number</label><input name="phone" required pattern="[6-9][0-9]{{9}}"><p>Use your own number. Rewards require verified conversions.</p><button class="action">Generate referral link</button></form></main>'
@router.post('/refer/{slug}',response_class=HTMLResponse)
def generate(slug:str,phone:str=Form(...)):
    public(slug); phone=phone_number(phone)
    with db() as c:
        c.execute('INSERT OR IGNORE INTO referrals(code,slug,created_by) VALUES (?,?,?)',(secrets.token_urlsafe(24),slug,'public:'+phone))
        code=c.execute('SELECT code FROM referrals WHERE slug=? AND created_by=?',(slug,'public:'+phone)).fetchone()[0]
    link=f'/offer/{slug}?refer={code}'
    return STYLE+f'''<main class="offer-card"><h1>Your referral link</h1><input id="link" readonly value="{escape(link)}"><button onclick="navigator.clipboard.writeText(new URL(document.getElementById('link').value,location.origin).href)">Copy link</button><p><a href="{escape(link)}">Open offer</a></p></main>'''
