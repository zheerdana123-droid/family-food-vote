from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from datetime import date
from urllib.parse import quote

app = Flask(__name__)
app.secret_key = 'family_secret_key_kurdish_food_v6'

MAX_VOTES_PER_DAY = 3

CATEGORIES = [
    "هەمووی",
    "برنج و پڵاو",
    "شلە و خورشت",
    "گۆشت",
    "خواردنی بە تەنیا",
    "ئەوانی تر",
]

def make_svg(title, bg1, bg2, emoji):
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='600' height='360' viewBox='0 0 600 360'>"
        f"<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
        f"<stop offset='0%' stop-color='{bg1}'/><stop offset='100%' stop-color='{bg2}'/></linearGradient></defs>"
        f"<rect width='600' height='360' rx='24' fill='url(#g)'/>"
        f"<circle cx='300' cy='145' r='78' fill='rgba(255,255,255,0.22)'/>"
        f"<text x='300' y='175' font-size='84' text-anchor='middle'>{emoji}</text>"
        f"<text x='300' y='295' font-size='36' font-family='Tahoma, Arial, sans-serif' font-weight='bold' fill='#ffffff' text-anchor='middle'>{title}</text>"
        f"</svg>"
    )
    return "data:image/svg+xml;utf8," + quote(svg)

RAW_FOODS = [
    # برنج و پڵاو
    ("برنج", "برنج و پڵاو", "🍚"),
    ("بریانی", "برنج و پڵاو", "🍛"),
    ("مەقلووبە", "برنج و پڵاو", "🍚"),
    ("پڵاو و سەلک", "برنج و پڵاو", "🥬"),

    # شلە و خورشت
    ("فاسۆڵیا", "شلە و خورشت", "🫘"),
    ("قەیسی", "شلە و خورشت", "🍑"),
    ("قیمە", "شلە و خورشت", "🍲"),
    ("خورشتی بامیه", "شلە و خورشت", "🥘"),
    ("خورشتی کەرەفس", "شلە و خورشت", "🌿"),
    ("خورشتی سەوزە", "شلە و خورشت", "🥬"),
    ("خورشتی لوبیا", "شلە و خورشت", "🫘"),
    ("خورشتی بادمجان", "شلە و خورشت", "🍆"),
    ("خورشتی کنگر", "شلە و خورشت", "🌱"),
    ("خورشتی سپیناخ", "شلە و خورشت", "🥗"),
    ("خورشتی نیسک", "شلە و خورشت", "🥣"),
    ("خورشتی ماش", "شلە و خورشت", "🥣"),
    ("شلەی ماش", "شلە و خورشت", "🥣"),
    ("شلەی نیسک", "شلە و خورشت", "🥣"),
    ("شۆربای مریشک", "شلە و خورشت", "🍜"),
    ("شۆربای گۆشت", "شلە و خورشت", "🍲"),
    ("ترخینە", "شلە و خورشت", "🥣"),
    ("کەشک", "شلە و خورشت", "🥛"),
    ("شێلم", "شلە و خورشت", "🥣"),

    # گۆشت
    ("گۆشتی حەیوان", "گۆشت", "🥩"),
    ("گۆشتی مریشک", "گۆشت", "🍗"),
    ("گۆشتی بەرخ", "گۆشت", "🍖"),
    ("گۆشتی گیسک", "گۆشت", "🥩"),

    # خواردنی بە تەنیا
    ("یاپراخ", "خواردنی بە تەنیا", "🥬"),
    ("دۆڵمە", "خواردنی بە تەنیا", "🫑"),
    ("کەباب", "خواردنی بە تەنیا", "🍢"),
    ("قەوزی", "خواردنی بە تەنیا", "🍖"),
    ("کوفتە", "خواردنی بە تەنیا", "🧆"),
    ("شامی", "خواردنی بە تەنیا", "🥙"),
    ("کفتە", "خواردنی بە تەنیا", "🍲"),
    ("کلانە", "خواردنی بە تەنیا", "🫓"),
    ("نانی ساج", "خواردنی بە تەنیا", "🥞"),
    ("کوکە", "خواردنی بە تەنیا", "🥯"),
    ("پەتاتە و هێلکە", "خواردنی بە تەنیا", "🍳"),
    ("پەتاتەی سوورکراو", "خواردنی بە تەنیا", "🍟"),
    ("مێرگ", "خواردنی بە تەنیا", "🍽️"),
    ("هێلکە و تەماتە", "خواردنی بە تەنیا", "🍅"),
    ("ماهی", "خواردنی بە تەنیا", "🐟"),
    ("فەلافل", "خواردنی بە تەنیا", "🧆"),
    ("کەشکەک", "خواردنی بە تەنیا", "🍲"),
    ("هەڵاو", "خواردنی بە تەنیا", "🫕"),
    ("شفتە", "خواردنی بە تەنیا", "🥩"),
    ("ساوەر", "خواردنی بە تەنیا", "🌾"),
    ("سەروپێ", "خواردنی بە تەنیا", "🍖"),

    # ئەوانی تر
    ("کلۆچە", "ئەوانی تر", "🥐"),
    ("نانی فەتیر", "ئەوانی تر", "🫓"),
    ("نانی تیری", "ئەوانی تر", "🥖"),
    ("دۆشاو و نان", "ئەوانی تر", "🍯"),
    ("ماستاو و کولیچە", "ئەوانی تر", "🥛"),
]

PALETTES = [
    ("#ea580c", "#9a3412"),
    ("#15803d", "#14532d"),
    ("#0f766e", "#134e4a"),
    ("#b45309", "#78350f"),
    ("#dc2626", "#7f1d1d"),
    ("#ca8a04", "#713f12"),
]

DEFAULT_FOODS = []
for i, (name, cat, emoji) in enumerate(RAW_FOODS):
    c1, c2 = PALETTES[i % len(PALETTES)]
    desc = f"کۆمەڵەی {cat} — {name}."
    DEFAULT_FOODS.append((name, cat, make_svg(name, c1, c2, emoji), desc))

def get_db():
    conn = sqlite3.connect('food.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('''CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS foods (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, category TEXT, image TEXT, description TEXT)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS votes (id INTEGER PRIMARY KEY AUTOINCREMENT, user_name TEXT, food_id INTEGER, vote_date TEXT)''')

    count = conn.execute('SELECT COUNT(*) FROM foods').fetchone()[0]
    if count == 0:
        conn.executemany(
            'INSERT INTO foods (name, category, image, description) VALUES (?, ?, ?, ?)',
            DEFAULT_FOODS
        )
    conn.commit()
    conn.close()

init_db()

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        name = request.form['name'].strip()
        if name:
            conn = get_db()
            conn.execute('INSERT OR IGNORE INTO users (name) VALUES (?)', (name,))
            conn.commit()
            conn.close()
            session['user'] = name
            return redirect(url_for('index'))
    return render_template('login.html')

@app.route('/home')
def index():
    if 'user' not in session:
        return redirect(url_for('login'))

    selected_cat = request.args.get('cat', 'هەمووی')
    if selected_cat not in CATEGORIES:
        selected_cat = 'هەمووی'

    today = str(date.today())
    user_name = session['user']
    conn = get_db()

    if selected_cat == 'هەمووی':
        foods = conn.execute('SELECT * FROM foods ORDER BY id ASC').fetchall()
    else:
        foods = conn.execute('SELECT * FROM foods WHERE category = ? ORDER BY id ASC', (selected_cat,)).fetchall()

    votes = conn.execute('''
        SELECT foods.id, foods.name, COUNT(votes.id) as vote_count
        FROM votes
        JOIN foods ON votes.food_id = foods.id
        WHERE votes.vote_date = ?
        GROUP BY foods.id
        ORDER BY vote_count DESC, foods.id ASC
    ''', (today,)).fetchall()

    vote_logs = conn.execute('''
        SELECT votes.user_name, GROUP_CONCAT(foods.name, ' + ') AS combo_foods
        FROM votes
        JOIN foods ON votes.food_id = foods.id
        WHERE votes.vote_date = ?
        GROUP BY votes.user_name
        ORDER BY MAX(votes.id) DESC
    ''', (today,)).fetchall()

    my_rows = conn.execute('''
        SELECT food_id FROM votes WHERE user_name = ? AND vote_date = ?
    ''', (user_name, today)).fetchall()
    my_vote_ids = [r['food_id'] for r in my_rows]

    conn.close()
    return render_template(
        'index.html',
        user=user_name,
        categories=CATEGORIES,
        selected_cat=selected_cat,
        foods=foods,
        votes=votes,
        vote_logs=vote_logs,
        my_vote_ids=my_vote_ids,
        max_votes=MAX_VOTES_PER_DAY,
        today=today
    )

@app.route('/vote/<int:food_id>')
def vote(food_id):
    if 'user' not in session:
        return redirect(url_for('login'))

    cat = request.args.get('cat', 'هەمووی')
    today = str(date.today())
    user_name = session['user']
    conn = get_db()

    existing = conn.execute(
        'SELECT id FROM votes WHERE user_name = ? AND food_id = ? AND vote_date = ?',
        (user_name, food_id, today)
    ).fetchone()

    if existing:
        conn.execute('DELETE FROM votes WHERE id = ?', (existing['id'],))
    else:
        current_count = conn.execute(
            'SELECT COUNT(*) FROM votes WHERE user_name = ? AND vote_date = ?',
            (user_name, today)
        ).fetchone()[0]
        if current_count >= MAX_VOTES_PER_DAY:
            oldest = conn.execute(
                'SELECT id FROM votes WHERE user_name = ? AND vote_date = ? ORDER BY id ASC LIMIT 1',
                (user_name, today)
            ).fetchone()
            if oldest:
                conn.execute('DELETE FROM votes WHERE id = ?', (oldest['id'],))
        conn.execute(
            'INSERT INTO votes (user_name, food_id, vote_date) VALUES (?, ?, ?)',
            (user_name, food_id, today)
        )

    conn.commit()
    conn.close()
    return redirect(url_for('index', cat=cat))

@app.route('/add', methods=['GET', 'POST'])
def add_food():
    if 'user' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name'].strip()
        category = request.form['category'].strip()
        image = request.form['image'].strip() or make_svg(name, "#ea580c", "#7c2d12", "🍽️")
        description = request.form['description'].strip()
        conn = get_db()
        conn.execute(
            'INSERT INTO foods (name, category, image, description) VALUES (?, ?, ?, ?)',
            (name, category, image, description)
        )
        conn.commit()
        conn.close()
        return redirect(url_for('index', cat=category))
    return render_template('add_food.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)