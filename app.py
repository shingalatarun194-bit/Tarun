"""
Farm Intel - Flask backend.
REST APIs, auth, CRUD, admin logs. Uses queue for price history, stack for recent logs.
"""
import pymysql
from flask import Flask, request, jsonify, session, redirect, url_for, send_from_directory
from flask_cors import CORS
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from collections import deque
from datetime import datetime, date
from config import Config
import os

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config.from_object(Config)
CORS(app, supports_credentials=True)

# In-memory queue for recent price history (FIFO) - last N price updates
PRICE_HISTORY_QUEUE = deque(maxlen=100)

# In-memory stack for recent admin log entries (LIFO) before/supplementing DB
ADMIN_LOG_STACK = []


def get_db():
    """Return a new DB connection."""
    return pymysql.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB,
        port=Config.MYSQL_PORT,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )


def admin_log(action, entity_type=None, entity_id=None, details=None):
    """Write admin action to DB and push to in-memory stack."""
    admin_id = session.get('user_id')
    if not admin_id:
        return
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'INSERT INTO admin_logs (admin_id, action, entity_type, entity_id, details) VALUES (%s, %s, %s, %s, %s)',
                (admin_id, action, entity_type, entity_id, details)
            )
        conn.commit()
        # Push to stack (LIFO) for recent log access
        ADMIN_LOG_STACK.append({
            'action': action, 'entity_type': entity_type, 'entity_id': entity_id,
            'details': details, 'admin_id': admin_id, 'ts': datetime.now().isoformat()
        })
        if len(ADMIN_LOG_STACK) > 50:
            ADMIN_LOG_STACK.pop(0)  # keep last 50
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('user_id'):
            if request.is_json or request.headers.get('Accept') == 'application/json':
                return jsonify({'error': 'Login required'}), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('user_id'):
            if request.is_json or request.headers.get('Accept') == 'application/json':
                return jsonify({'error': 'Login required'}), 401
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            if request.is_json or request.headers.get('Accept') == 'application/json':
                return jsonify({'error': 'Admin access required'}), 403
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated


# ---------- Auth ----------
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    email = (data.get('email') or '').strip()
    password = data.get('password') or ''
    name = (data.get('name') or '').strip()
    role = (data.get('role') or 'farmer').lower()
    phone = (data.get('phone') or '').strip()
    if not email or not password or not name:
        return jsonify({'error': 'Email, password and name required'}), 400
    if role not in ('farmer', 'admin'):
        role = 'farmer'
    password_hash = generate_password_hash(password)
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'INSERT INTO users (email, password_hash, name, role, phone) VALUES (%s, %s, %s, %s, %s)',
                (email, password_hash, name, role, phone)
            )
        conn.commit()
        return jsonify({'message': 'Registered successfully'}), 201
    except pymysql.IntegrityError:
        conn.rollback()
        return jsonify({'error': 'Email already registered'}), 400
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = (data.get('email') or '').strip()
    password = data.get('password') or ''
    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT id, email, password_hash, name, role FROM users WHERE email = %s', (email,))
            row = cur.fetchone()
        if not row or not check_password_hash(row['password_hash'], password):
            return jsonify({'error': 'Invalid email or password'}), 401
        session.clear()
        session['user_id'] = row['id']
        session['email'] = row['email']
        session['name'] = row['name']
        session['role'] = row['role']
        return jsonify({
            'message': 'Logged in',
            'user': {'id': row['id'], 'email': row['email'], 'name': row['name'], 'role': row['role']}
        })
    finally:
        conn.close()


@app.route('/api/logout', methods=['POST', 'GET'])
def logout():
    session.clear()
    if request.is_json or request.headers.get('Accept') == 'application/json':
        return jsonify({'message': 'Logged out'})
    return redirect(url_for('home'))


@app.route('/api/me')
@login_required
def me():
    return jsonify({
        'id': session.get('user_id'),
        'email': session.get('email'),
        'name': session.get('name'),
        'role': session.get('role'),
    })


# ---------- Crops ----------
@app.route('/api/crops', methods=['GET'])
def list_crops():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM crops ORDER BY name')
            rows = cur.fetchall()
        for r in rows:
            if r.get('created_at'):
                r['created_at'] = r['created_at'].isoformat()
        return jsonify(rows)
    finally:
        conn.close()


@app.route('/api/crops/<int:id>', methods=['GET'])
def get_crop(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM crops WHERE id = %s', (id,))
            row = cur.fetchone()
            if not row:
                return jsonify({'error': 'Not found'}), 404
            cur.execute(
                'SELECT f.id, f.name, f.type, f.npk_ratio FROM fertilizers f '
                'JOIN crop_fertilizer cf ON f.id = cf.fertilizer_id WHERE cf.crop_id = %s',
                (id,)
            )
            row['fertilizers'] = cur.fetchall()
            if row.get('created_at'):
                row['created_at'] = row['created_at'].isoformat()
        return jsonify(row)
    finally:
        conn.close()


@app.route('/api/crops', methods=['POST'])
@admin_required
def create_crop():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Name required'}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'INSERT INTO crops (name, description, season, growing_period_days, water_requirements) '
                'VALUES (%s, %s, %s, %s, %s)',
                (name, data.get('description'), data.get('season'), data.get('growing_period_days'), data.get('water_requirements'))
            )
            cid = cur.lastrowid
            for fid in (data.get('fertilizer_ids') or []):
                cur.execute('INSERT INTO crop_fertilizer (crop_id, fertilizer_id) VALUES (%s, %s)', (cid, fid))
        conn.commit()
        admin_log('CREATE', 'crop', cid, f'Crop: {name}')
        return jsonify({'id': cid, 'message': 'Created'}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


@app.route('/api/crops/<int:id>', methods=['PUT'])
@admin_required
def update_crop(id):
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Name required'}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'UPDATE crops SET name=%s, description=%s, season=%s, growing_period_days=%s, water_requirements=%s WHERE id=%s',
                (name, data.get('description'), data.get('season'), data.get('growing_period_days'), data.get('water_requirements'), id)
            )
            if cur.rowcount == 0:
                return jsonify({'error': 'Not found'}), 404
            cur.execute('DELETE FROM crop_fertilizer WHERE crop_id = %s', (id,))
            for fid in (data.get('fertilizer_ids') or []):
                cur.execute('INSERT INTO crop_fertilizer (crop_id, fertilizer_id) VALUES (%s, %s)', (id, fid))
        conn.commit()
        admin_log('UPDATE', 'crop', id, f'Crop: {name}')
        return jsonify({'message': 'Updated'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


@app.route('/api/crops/<int:id>', methods=['DELETE'])
@admin_required
def delete_crop(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('DELETE FROM crops WHERE id = %s', (id,))
            if cur.rowcount == 0:
                return jsonify({'error': 'Not found'}), 404
        conn.commit()
        admin_log('DELETE', 'crop', id, None)
        return jsonify({'message': 'Deleted'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


# ---------- Fertilizers ----------
@app.route('/api/fertilizers', methods=['GET'])
def list_fertilizers():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM fertilizers ORDER BY name')
            rows = cur.fetchall()
        for r in rows:
            if r.get('created_at'):
                r['created_at'] = r['created_at'].isoformat()
        return jsonify(rows)
    finally:
        conn.close()


@app.route('/api/fertilizers/<int:id>', methods=['GET'])
def get_fertilizer(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM fertilizers WHERE id = %s', (id,))
            row = cur.fetchone()
            if not row:
                return jsonify({'error': 'Not found'}), 404
            if row.get('created_at'):
                row['created_at'] = row['created_at'].isoformat()
        return jsonify(row)
    finally:
        conn.close()


@app.route('/api/fertilizers', methods=['POST'])
@admin_required
def create_fertilizer():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Name required'}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'INSERT INTO fertilizers (name, type, npk_ratio, usage_instructions) VALUES (%s, %s, %s, %s)',
                (name, data.get('type'), data.get('npk_ratio'), data.get('usage_instructions'))
            )
            fid = cur.lastrowid
        conn.commit()
        admin_log('CREATE', 'fertilizer', fid, f'Fertilizer: {name}')
        return jsonify({'id': fid, 'message': 'Created'}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


@app.route('/api/fertilizers/<int:id>', methods=['PUT'])
@admin_required
def update_fertilizer(id):
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Name required'}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'UPDATE fertilizers SET name=%s, type=%s, npk_ratio=%s, usage_instructions=%s WHERE id=%s',
                (name, data.get('type'), data.get('npk_ratio'), data.get('usage_instructions'), id)
            )
            if cur.rowcount == 0:
                return jsonify({'error': 'Not found'}), 404
        conn.commit()
        admin_log('UPDATE', 'fertilizer', id, f'Fertilizer: {name}')
        return jsonify({'message': 'Updated'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


@app.route('/api/fertilizers/<int:id>', methods=['DELETE'])
@admin_required
def delete_fertilizer(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('DELETE FROM fertilizers WHERE id = %s', (id,))
            if cur.rowcount == 0:
                return jsonify({'error': 'Not found'}), 404
        conn.commit()
        admin_log('DELETE', 'fertilizer', id, None)
        return jsonify({'message': 'Deleted'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


# ---------- Schemes ----------
@app.route('/api/schemes', methods=['GET'])
def list_schemes():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM schemes ORDER BY name')
            rows = cur.fetchall()
        for r in rows:
            for k in ('deadline', 'created_at'):
                if r.get(k):
                    r[k] = r[k].isoformat() if hasattr(r[k], 'isoformat') else str(r[k])
        return jsonify(rows)
    finally:
        conn.close()


@app.route('/api/schemes/<int:id>', methods=['GET'])
def get_scheme(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM schemes WHERE id = %s', (id,))
            row = cur.fetchone()
            if not row:
                return jsonify({'error': 'Not found'}), 404
            for k in ('deadline', 'created_at'):
                if row.get(k):
                    row[k] = row[k].isoformat() if hasattr(row[k], 'isoformat') else str(row[k])
        return jsonify(row)
    finally:
        conn.close()


@app.route('/api/schemes', methods=['POST'])
@admin_required
def create_scheme():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Name required'}), 400
    deadline = data.get('deadline')
    if deadline:
        try:
            deadline = datetime.strptime(deadline[:10], '%Y-%m-%d').date()
        except Exception:
            deadline = None
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'INSERT INTO schemes (name, description, eligibility, benefits, deadline, link) VALUES (%s, %s, %s, %s, %s, %s)',
                (name, data.get('description'), data.get('eligibility'), data.get('benefits'), deadline, data.get('link'))
            )
            sid = cur.lastrowid
        conn.commit()
        admin_log('CREATE', 'scheme', sid, f'Scheme: {name}')
        return jsonify({'id': sid, 'message': 'Created'}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


@app.route('/api/schemes/<int:id>', methods=['PUT'])
@admin_required
def update_scheme(id):
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Name required'}), 400
    deadline = data.get('deadline')
    if deadline:
        try:
            deadline = datetime.strptime(deadline[:10], '%Y-%m-%d').date()
        except Exception:
            deadline = None
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'UPDATE schemes SET name=%s, description=%s, eligibility=%s, benefits=%s, deadline=%s, link=%s WHERE id=%s',
                (name, data.get('description'), data.get('eligibility'), data.get('benefits'), deadline, data.get('link'), id)
            )
            if cur.rowcount == 0:
                return jsonify({'error': 'Not found'}), 404
        conn.commit()
        admin_log('UPDATE', 'scheme', id, f'Scheme: {name}')
        return jsonify({'message': 'Updated'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


@app.route('/api/schemes/<int:id>', methods=['DELETE'])
@admin_required
def delete_scheme(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('DELETE FROM schemes WHERE id = %s', (id,))
            if cur.rowcount == 0:
                return jsonify({'error': 'Not found'}), 404
        conn.commit()
        admin_log('DELETE', 'scheme', id, None)
        return jsonify({'message': 'Deleted'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


# ---------- Market prices (with queue for history) ----------
@app.route('/api/market-prices', methods=['GET'])
def list_market_prices():
    crop_id = request.args.get('crop_id', type=int)
    limit = request.args.get('limit', type=int) or 50
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if crop_id:
                cur.execute(
                    'SELECT mp.*, c.name as crop_name FROM market_prices mp JOIN crops c ON mp.crop_id = c.id '
                    'WHERE mp.crop_id = %s ORDER BY mp.record_date DESC, mp.id DESC LIMIT %s',
                    (crop_id, limit)
                )
            else:
                cur.execute(
                    'SELECT mp.*, c.name as crop_name FROM market_prices mp JOIN crops c ON mp.crop_id = c.id '
                    'ORDER BY mp.record_date DESC, mp.id DESC LIMIT %s',
                    (limit,)
                )
            rows = cur.fetchall()
        # Build list for response; also feed queue (FIFO) for price history
        result = []
        for r in rows:
            if r.get('record_date'):
                r['record_date'] = r['record_date'].isoformat() if hasattr(r['record_date'], 'isoformat') else str(r['record_date'])
            if r.get('created_at'):
                r['created_at'] = r['created_at'].isoformat()
            result.append(r)
        # Queue: add recent prices to in-memory queue (FIFO)
        for r in result[:20]:
            PRICE_HISTORY_QUEUE.append({'id': r['id'], 'crop_name': r.get('crop_name'), 'price_per_kg': r['price_per_kg'], 'record_date': r.get('record_date')})
        return jsonify(result)
    finally:
        conn.close()


@app.route('/api/market-prices/history', methods=['GET'])
def price_history_queue():
    """Return in-memory price history from queue (FIFO)."""
    return jsonify(list(PRICE_HISTORY_QUEUE))


@app.route('/api/market-prices/<int:id>', methods=['GET'])
def get_market_price(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT mp.*, c.name as crop_name FROM market_prices mp JOIN crops c ON mp.crop_id = c.id WHERE mp.id = %s', (id,))
            row = cur.fetchone()
            if not row:
                return jsonify({'error': 'Not found'}), 404
            for k in ('record_date', 'created_at'):
                if row.get(k):
                    row[k] = row[k].isoformat() if hasattr(row[k], 'isoformat') else str(row[k])
        return jsonify(row)
    finally:
        conn.close()


@app.route('/api/market-prices', methods=['POST'])
@admin_required
def create_market_price():
    data = request.get_json() or {}
    crop_id = data.get('crop_id')
    price_per_kg = data.get('price_per_kg')
    record_date = data.get('record_date') or date.today().isoformat()
    if not crop_id or price_per_kg is None:
        return jsonify({'error': 'crop_id and price_per_kg required'}), 400
    try:
        record_date = datetime.strptime(record_date[:10], '%Y-%m-%d').date()
    except Exception:
        record_date = date.today()
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'INSERT INTO market_prices (crop_id, market_name, price_per_kg, record_date, source) VALUES (%s, %s, %s, %s, %s)',
                (crop_id, data.get('market_name') or 'Local', float(price_per_kg), record_date, data.get('source'))
            )
            mid = cur.lastrowid
        conn.commit()
        PRICE_HISTORY_QUEUE.append({'id': mid, 'crop_id': crop_id, 'price_per_kg': float(price_per_kg), 'record_date': record_date.isoformat()})
        admin_log('CREATE', 'market_price', mid, f'Price: {price_per_kg} for crop_id {crop_id}')
        return jsonify({'id': mid, 'message': 'Created'}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


@app.route('/api/market-prices/<int:id>', methods=['PUT'])
@admin_required
def update_market_price(id):
    data = request.get_json() or {}
    record_date = data.get('record_date')
    if record_date:
        try:
            record_date = datetime.strptime(record_date[:10], '%Y-%m-%d').date()
        except Exception:
            record_date = None
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'UPDATE market_prices SET market_name=%s, price_per_kg=%s, record_date=COALESCE(%s,record_date), source=%s WHERE id=%s',
                (data.get('market_name'), data.get('price_per_kg'), record_date, data.get('source'), id)
            )
            if cur.rowcount == 0:
                return jsonify({'error': 'Not found'}), 404
        conn.commit()
        admin_log('UPDATE', 'market_price', id, None)
        return jsonify({'message': 'Updated'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


@app.route('/api/market-prices/<int:id>', methods=['DELETE'])
@admin_required
def delete_market_price(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('DELETE FROM market_prices WHERE id = %s', (id,))
            if cur.rowcount == 0:
                return jsonify({'error': 'Not found'}), 404
        conn.commit()
        admin_log('DELETE', 'market_price', id, None)
        return jsonify({'message': 'Deleted'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


# ---------- Agro services ----------
@app.route('/api/agro-services', methods=['GET'])
def list_agro_services():
    district = request.args.get('district', '').strip()
    stype = request.args.get('type', '').strip()
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if district and stype:
                cur.execute('SELECT * FROM agro_services WHERE district LIKE %s AND type LIKE %s ORDER BY name', (f'%{district}%', f'%{stype}%'))
            elif district:
                cur.execute('SELECT * FROM agro_services WHERE district LIKE %s ORDER BY name', (f'%{district}%',))
            elif stype:
                cur.execute('SELECT * FROM agro_services WHERE type LIKE %s ORDER BY name', (f'%{stype}%',))
            else:
                cur.execute('SELECT * FROM agro_services ORDER BY name')
            rows = cur.fetchall()
        for r in rows:
            if r.get('created_at'):
                r['created_at'] = r['created_at'].isoformat()
        return jsonify(rows)
    finally:
        conn.close()


@app.route('/api/agro-services/<int:id>', methods=['GET'])
def get_agro_service(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM agro_services WHERE id = %s', (id,))
            row = cur.fetchone()
            if not row:
                return jsonify({'error': 'Not found'}), 404
            if row.get('created_at'):
                row['created_at'] = row['created_at'].isoformat()
        return jsonify(row)
    finally:
        conn.close()


@app.route('/api/agro-services', methods=['POST'])
@admin_required
def create_agro_service():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Name required'}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'INSERT INTO agro_services (name, type, contact_person, phone, address, district) VALUES (%s, %s, %s, %s, %s, %s)',
                (name, data.get('type'), data.get('contact_person'), data.get('phone'), data.get('address'), data.get('district'))
            )
            aid = cur.lastrowid
        conn.commit()
        admin_log('CREATE', 'agro_service', aid, f'Service: {name}')
        return jsonify({'id': aid, 'message': 'Created'}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


@app.route('/api/agro-services/<int:id>', methods=['PUT'])
@admin_required
def update_agro_service(id):
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Name required'}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'UPDATE agro_services SET name=%s, type=%s, contact_person=%s, phone=%s, address=%s, district=%s WHERE id=%s',
                (name, data.get('type'), data.get('contact_person'), data.get('phone'), data.get('address'), data.get('district'), id)
            )
            if cur.rowcount == 0:
                return jsonify({'error': 'Not found'}), 404
        conn.commit()
        admin_log('UPDATE', 'agro_service', id, f'Service: {name}')
        return jsonify({'message': 'Updated'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


@app.route('/api/agro-services/<int:id>', methods=['DELETE'])
@admin_required
def delete_agro_service(id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute('DELETE FROM agro_services WHERE id = %s', (id,))
            if cur.rowcount == 0:
                return jsonify({'error': 'Not found'}), 404
        conn.commit()
        admin_log('DELETE', 'agro_service', id, None)
        return jsonify({'message': 'Deleted'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()


# ---------- Admin logs (DB + stack) ----------
@app.route('/api/admin/logs', methods=['GET'])
@admin_required
def get_admin_logs():
    limit = request.args.get('limit', type=int) or 100
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'SELECT al.*, u.name as admin_name FROM admin_logs al JOIN users u ON al.admin_id = u.id ORDER BY al.created_at DESC LIMIT %s',
                (limit,)
            )
            rows = cur.fetchall()
        for r in rows:
            if r.get('created_at'):
                r['created_at'] = r['created_at'].isoformat()
        return jsonify(rows)
    finally:
        conn.close()


@app.route('/api/admin/logs/stack', methods=['GET'])
@admin_required
def get_admin_log_stack():
    """Recent logs from in-memory stack (LIFO)."""
    return jsonify(list(reversed(ADMIN_LOG_STACK)))


# ---------- Serve frontend pages ----------
@app.route('/')
def home():
    return send_from_directory('templates', 'home.html')


@app.route('/about')
def about():
    return send_from_directory('templates', 'about.html')


@app.route('/contact')
def contact():
    return send_from_directory('templates', 'contact.html')


@app.route('/search')
def search():
    return send_from_directory('templates', 'search.html')


@app.route('/login')
def login_page():
    return send_from_directory('templates', 'login.html')


@app.route('/register')
def register_page():
    return send_from_directory('templates', 'register.html')


@app.route('/dashboard')
@login_required
def farmer_dashboard():
    if session.get('role') == 'admin':
        return send_from_directory('templates', 'admin_dashboard.html')
    return send_from_directory('templates', 'farmer_dashboard.html')


if __name__ == '__main__':
    app.run(debug=True, port=5000)
