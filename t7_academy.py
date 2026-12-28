import os
import sys
import json
import sqlite3
import webbrowser
from threading import Timer
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.security import generate_password_hash, check_password_hash

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
    TEMPLATE_DIR = os.path.join(sys._MEIPASS, 'templates')
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')

DB_PATH = os.path.join(BASE_DIR, 't7_academy.db')
app = Flask(__name__, template_folder=TEMPLATE_DIR)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'staff'))
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reg_code TEXT,
            guardian_name TEXT,
            guardian_phone TEXT,
            guardian_id TEXT,
            player_name TEXT,
            player_phone TEXT,
            player_id TEXT,
            address TEXT,
            dob TEXT,
            reg_date TEXT,
            age TEXT,
            height TEXT,
            agreement TEXT,
            signature TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')

    c.execute('SELECT id FROM users WHERE username = ?', ('1072072950',))
    if not c.fetchone():
        c.execute('''
            INSERT INTO users (username, password_hash, full_name, role)
            VALUES (?, ?, ?, ?)
        ''', ('1072072950', generate_password_hash('Dit@123123'), 'مدير الأكاديمية (الأدمن)', 'admin'))

    default_config = {
        "academyName": "أكاديمية T7 لكرة القدم",
        "academySubtitle": "نظام تسجيل اللاعبين وإدارة العقود الإلكترونية",
        "welcomeTitle": "التسجيل في أكاديمية T7",
        "welcomeSubtitle": "يرجى تعبئة جميع الحقول المطلوبة بدقة ومراجعة عقد الاشتراك قبل الحفظ.",
        "contractTitle": "⚽ عقد اشتراك لاعب في أكاديمية T7 لكرة القدم",
        "season": "2027م",
        "firstFee": "150",
        "monthlyFee": "100",
        "contractStart": "01/01/2027م",
        "contractEnd": "31/12/2027م",
        "stampDataUrl": "",
        "clauses": [
            {"title": "المادة الأولى – مدة العقد", "body": "مدة هذا العقد سنة ميلادية واحدة، تبدأ بتاريخ 01/01/2027م وتنتهي بتاريخ 31/12/2027م، ولا يُجدد إلا بموافقة كتابية من الطرفين."},
            {"title": "المادة الثانية – التزامات اللاعب", "body": "يلتزم اللاعب بالحضور في مواعيد التدريبات والمباريات، واتباع تعليمات الجهازين الفني والإداري، واحترام الجميع، والمحافظة على الزي والمرافق والأدوات، والتحلي بالأخلاق والروح الرياضية، وإبلاغ الأكاديمية عن أي إصابة أو ظرف صحي."},
            {"title": "المادة الثالثة – التزامات الأكاديمية", "body": "تلتزم الأكاديمية بتوفير التدريب والإشراف الفني المناسب، وتهيئة بيئة تدريبية آمنة، ومتابعة مستوى اللاعب وتقييم تطوره، وإبلاغه أو ولي أمره بمواعيد الأنشطة والتغييرات المهمة."},
            {"title": "المادة الرابعة – الانضباط", "body": "عند مخالفة التعليمات، يجوز للأكاديمية توجيه تنبيه أو إنذار، أو اتخاذ إجراء انضباطي متناسب، بما في ذلك الإيقاف المؤقت أو إنهاء العقد في حالات المخالفات الجسيمة أو المتكررة."},
            {"title": "المادة الخامسة – الرسوم", "body": "قيمة الاشتراك: 150 ريال سعودي رسوم اشتراك للمرة الأولى، و100 ريال سعودي رسوم التجديد شهرياً. يتم السداد نقداً أو تحويل بنكي في بداية كل شهر ميلادي."},
            {"title": "المادة السادسة – إنهاء العقد", "body": "يجوز إنهاء العقد باتفاق كتابي بين الطرفين، أو عند إخلال أحدهما بالتزام جوهري وعدم معالجة الإخلال خلال مدة مناسبة بعد إشعار الطرف الآخر."},
            {"title": "المادة السابعة – أحكام عامة", "body": "يخضع العقد للأنظمة واللوائح المعمول بها في المملكة العربية السعودية، ولا يُعدّل إلا بملحق مكتوب وموقع من الطرفين."}
        ]
    }
    c.execute('INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)',
              ('academy_config', json.dumps(default_config, ensure_ascii=False)))
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    if user and check_password_hash(user['password_hash'], password):
        return jsonify({
            "success": True,
            "user": {"id": user['id'], "username": user['username'], "name": user['full_name'], "role": user['role']}
        })
    return jsonify({"success": False, "message": "بيانات الدخول غير صحيحة"}), 401

@app.route('/api/users', methods=['GET', 'POST'])
def manage_users():
    conn = get_db()
    if request.method == 'GET':
        rows = conn.execute('SELECT id, username, full_name AS name, role FROM users ORDER BY id ASC').fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])
    d = request.json or {}
    try:
        conn.execute('INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)',
                     (d['username'].strip(), generate_password_hash(d['password']), d['name'].strip(), d['role']))
        conn.commit()
        return jsonify({"success": True})
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "رقم الهوية / اسم المستخدم موجود مسبقاً"}), 400
    finally:
        conn.close()

@app.route('/api/users/<int:uid>', methods=['PUT', 'DELETE'])
def user_item(uid):
    conn = get_db()
    user = conn.execute('SELECT id, username, full_name, role FROM users WHERE id = ?', (uid,)).fetchone()
    if not user:
        conn.close()
        return jsonify({"success": False, "message": "المستخدم غير موجود"}), 404

    if request.method == 'PUT':
        d = request.json or {}
        new_username = (d.get('username') or user['username']).strip()
        new_name = (d.get('name') or d.get('full_name') or user['full_name']).strip()
        new_role = (d.get('role') or user['role']).strip()
        new_password = d.get('password') or ''

        if not new_username:
            conn.close()
            return jsonify({"success": False, "message": "اسم المستخدم مطلوب"}), 400

        if new_role not in ('admin', 'staff'):
            new_role = 'staff'

        if user['username'] == '1072072950' and new_role != 'admin':
            conn.close()
            return jsonify({"success": False, "message": "لا يمكن تغيير صلاحية الأدمن الرئيسي"}), 403

        try:
            if new_password.strip():
                conn.execute('''
                    UPDATE users
                    SET username = ?, password_hash = ?, full_name = ?, role = ?
                    WHERE id = ?
                ''', (new_username, generate_password_hash(new_password), new_name, new_role, uid))
            else:
                conn.execute('''
                    UPDATE users
                    SET username = ?, full_name = ?, role = ?
                    WHERE id = ?
                ''', (new_username, new_name, new_role, uid))
            conn.commit()
            conn.close()
            return jsonify({"success": True})
        except sqlite3.IntegrityError:
            conn.close()
            return jsonify({"success": False, "message": "رقم الهوية / اسم المستخدم مستخدم مسبقًا"}), 400

    if user['username'] == '1072072950':
        conn.close()
        return jsonify({"success": False, "message": "لا يمكن حذف الأدمن الرئيسي"}), 403

    conn.execute('DELETE FROM users WHERE id = ?', (uid,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/players', methods=['GET', 'POST'])
def manage_players():
    conn = get_db()
    if request.method == 'GET':
        rows = conn.execute('SELECT * FROM players ORDER BY id DESC').fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])
    d = request.json or {}
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO players (
            reg_code, guardian_name, guardian_phone, guardian_id,
            player_name, player_phone, player_id, address, dob,
            reg_date, age, height, agreement, signature
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        d.get('reg_code'), d.get('guardian_name'), d.get('guardian_phone'), d.get('guardian_id'),
        d.get('player_name'), d.get('player_phone'), d.get('player_id'), d.get('address'), d.get('dob'),
        d.get('reg_date'), d.get('age'), d.get('height'), d.get('agreement'), d.get('signature')
    ))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"success": True, "id": new_id})

@app.route('/api/players/<int:pid>', methods=['PUT', 'DELETE'])
def player_item(pid):
    conn = get_db()
    if request.method == 'PUT':
        d = request.json or {}
        conn.execute('''
            UPDATE players SET
                guardian_name=?, guardian_phone=?, guardian_id=?,
                player_name=?, player_phone=?, player_id=?,
                address=?, height=?, age=?, agreement=?
            WHERE id=?
        ''', (
            d.get('guardian_name'), d.get('guardian_phone'), d.get('guardian_id'),
            d.get('player_name'), d.get('player_phone'), d.get('player_id'),
            d.get('address'), d.get('height'), d.get('age'), d.get('agreement'), pid
        ))
        conn.commit()
        conn.close()
        return jsonify({"success": True})
    conn.execute('DELETE FROM players WHERE id = ?', (pid,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/settings', methods=['GET', 'POST'])
def manage_settings():
    conn = get_db()
    if request.method == 'GET':
        row = conn.execute('SELECT value FROM settings WHERE key = ?', ('academy_config',)).fetchone()
        conn.close()
        return jsonify(json.loads(row['value']) if row else {})
    payload = request.json or {}
    conn.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)',
                 ('academy_config', json.dumps(payload, ensure_ascii=False)))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/backup')
def backup_db():
    return send_file(DB_PATH, as_attachment=True, download_name='t7_academy_backup.db')

def open_browser():
    webbrowser.open_new("http://127.0.0.1:8785")

init_db()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8785))
    app.run(host='0.0.0.0', port=port, debug=False)
