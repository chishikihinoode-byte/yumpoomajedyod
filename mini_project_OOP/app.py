from flask import Flask,render_template, request, redirect, url_for, flash
import sqlite3
from flask import session

app = Flask(__name__)
app.secret_key = "supersecret123"
app.jinja_env.globals.update(session=session)

# ...existing code...

from flask import Flask,render_template, request, redirect, url_for, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "supersecret123"

# ...existing code...

# --- ระบบตะกร้าอาหาร ---
from flask import session

def get_cart():
    return session.get('cart', [])


@app.route('/order_bill/<int:bill_id>')
def order_bill(bill_id):
    conn = get_db_connection()
    bill = conn.execute('SELECT * FROM bills WHERE id=?', (bill_id,)).fetchone()
    conn.close()
    import json
    items = json.loads(bill['items']) if bill else []
    return render_template('frontend/order_bill.html', bill=bill, items=items)

@app.route('/order_success')
def order_success():
    return render_template('frontend/order_success.html')
from flask import Flask,render_template, request, redirect, url_for, flash
import sqlite3


app = Flask(__name__)
app.secret_key = "supersecret123"

def get_menu_items():
    conn = sqlite3.connect('yumpooma.db')
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM menus")
    items = cur.fetchall()
    conn.close()
    return items

# หน้าบ้าน
@app.route("/")
def index():
    return render_template("frontend/index.html")

@app.route("/menu")
def menu():
    menu_items = get_menu_items()
    return render_template("frontend/menu.html", menu_items=menu_items)

@app.route("/reservation", methods=['GET', 'POST'])
def reservation():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form.get('phone', '')
        date = request.form['date']
        time = request.form['time']
        table_no = request.form.get('table_no', None)
        people = request.form['people']

        # ตรวจสอบการจองซ้ำ
        from datetime import datetime, timedelta
        try:
            time_obj = datetime.strptime(f'{date} {time}', '%Y-%m-%d %H:%M')
        except Exception:
            flash('เวลาที่เลือกไม่ถูกต้อง', 'danger')
            return render_template("frontend/reservation.html")
        start_time = (time_obj - timedelta(minutes=30)).strftime('%H:%M')
        end_time = (time_obj + timedelta(hours=1)).strftime('%H:%M')
        conn = get_db_connection()
        # ค้นหาการจองโต๊ะเดียวกันในช่วงเวลาใกล้เคียง
        query = '''SELECT * FROM reservations WHERE date=? AND table_no=? AND ((time >= ? AND time < ?) OR (time > ? AND time <= ?))'''
        reservations = conn.execute(query, (date, table_no, start_time, time, time, end_time)).fetchall()
        if reservations:
            conn.close()
            # แจ้งเตือนเฉพาะหน้า user เท่านั้น
            return render_template("frontend/reservation.html", error_msg='มีคนจองโต๊ะนี้ในช่วงเวลานี้แล้ว กรุณาเลือกเวลาอื่น')
        # ถ้าไม่ซ้ำ ให้บันทึกการจอง
        conn.execute(
            'INSERT INTO reservations (name, phone, date, time, table_no, people) VALUES (?, ?, ?, ?, ?, ?)',
            (name, phone, date, time, table_no, people)
        )
        conn.commit()
        conn.close()
        flash('Reservation added successfully!', 'success')
        return redirect(url_for('reservation'))
    return render_template("frontend/reservation.html")

@app.route("/contact")
def contact():
    return render_template("frontend/contact.html")

# หลังบ้าน

def get_db_connection():
    conn = sqlite3.connect('yumpooma.db')
    conn.row_factory = sqlite3.Row
    return conn

# ระบบ Login Admin
from flask import session

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM admin WHERE username=? AND password=?', (username, password)).fetchone()
        conn.close()
        if user:
            session['admin_logged_in'] = True
            session['admin_username'] = username
            flash('Login successful!', 'success')
            return redirect(url_for('admin_menus'))
        else:
            flash('Invalid username or password', 'danger')
            return render_template('admin/login.html')
    return render_template('admin/login.html')

@app.route('/admin/menus')
def admin_menus():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    conn = get_db_connection()
    menus = conn.execute('SELECT * FROM menus').fetchall()
    conn.close()
    return render_template('admin/menu_manage.html', menus=menus)

@app.route('/admin/menus/add', methods=['GET', 'POST'])
def add_menu():
    import os
    from werkzeug.utils import secure_filename
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        description = request.form['description'] or None
        category = request.form['category']
        image_file = request.files.get('image')
        image_filename = None
        if image_file and image_file.filename:
            filename = secure_filename(image_file.filename)
            image_path = os.path.join('static', filename)
            image_file.save(image_path)
            image_filename = filename
        conn = get_db_connection()
        conn.execute('INSERT INTO menus (name, price, description, image, category) VALUES (?, ?, ?, ?, ?)',
                     (name, price, description, image_filename, category))
        conn.commit()
        conn.close()
        flash('Menu added successfully!', 'success')
        return redirect(url_for('admin_menus'))
    return render_template('admin/menu_add.html')

@app.route('/admin/menus/edit/<int:id>', methods=['GET', 'POST'])
def edit_menu(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    conn = get_db_connection()
    menu = conn.execute('SELECT * FROM menus WHERE id = ?', (id,)).fetchone()
    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        description = request.form['description'] or None
        image = request.form['image'] or None
        category = request.form['category']
        conn.execute('UPDATE menus SET name=?, price=?, description=?, image=?, category=? WHERE id=?',
                     (name, price, description, image, category, id))
        conn.commit()
        conn.close()
        flash('Menu updated successfully!', 'success')
        return redirect(url_for('admin_menus'))
    conn.close()
    return render_template('admin/menu_edit.html', menu=menu)

@app.route('/admin/menus/delete/<int:id>')
def delete_menu(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    conn = get_db_connection()
    conn.execute('DELETE FROM menus WHERE id=?', (id,))
    conn.commit()
    conn.close()
    flash('Menu deleted successfully!', 'success')
    return redirect(url_for('admin_menus'))

@app.route('/admin/reservations')
def admin_reservations():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    conn = get_db_connection()
    reservations = conn.execute('SELECT * FROM reservations').fetchall()
    conn.close()
    return render_template('admin/reservations.html', reservations=reservations)

@app.route('/admin/reservations/delete/<int:id>')
def delete_reservation(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    conn = get_db_connection()
    conn.execute('DELETE FROM reservations WHERE id=?', (id,))
    conn.commit()
    conn.close()
    flash('Reservation deleted successfully!', 'success')
    return redirect(url_for('admin_reservations'))
       

# รายงานยอดขายรายวัน/รายเดือน
from datetime import datetime
@app.route('/admin/sales_report')
def sales_report():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    conn = get_db_connection()
    # รายวัน
    today = datetime.now().strftime('%Y-%m-%d')
    daily = conn.execute('SELECT SUM(total_price) as total, SUM(quantity) as qty FROM sales WHERE sale_date = ?', (today,)).fetchone()
    # รายเดือน (แยกแต่ละเดือน)
    rows = conn.execute('SELECT strftime("%Y", sale_date) as year, strftime("%m", sale_date) as month, SUM(total_price) as total, SUM(quantity) as qty FROM sales GROUP BY year, month ORDER BY year DESC, month DESC').fetchall()
    monthly_list = []
    for r in rows:
        year_thai = int(r['year']) + 543 if r['year'] else ''
        monthly_list.append({
            'month': r['month'],
            'year_thai': year_thai,
            'qty': r['qty'],
            'total': r['total']
        })
    conn.close()
    return render_template('admin/sales_report.html', daily=daily, monthly_list=monthly_list)


# --- ระบบตะกร้าอาหาร ---
from flask import session

def get_cart():
    return session.get('cart', [])

@app.route('/cart')
def cart():
    cart = get_cart()
    # คำนวณยอดรวมแต่ละรายการ
    for item in cart:
        item['total'] = item['price'] * item['quantity']
    return render_template('frontend/cart.html', cart=cart)

@app.route('/cart/add/<int:menu_id>', methods=['POST'])
def cart_add(menu_id):
    conn = get_db_connection()
    menu = conn.execute('SELECT * FROM menus WHERE id=?', (menu_id,)).fetchone()
    conn.close()
    if not menu:
        flash('ไม่พบเมนู', 'danger')
        return redirect(url_for('menu'))
    cart = session.get('cart', [])
    # ตรวจสอบว่ามีเมนูนี้ในตะกร้าแล้วหรือยัง
    for item in cart:
        if item['id'] == menu_id:
            item['quantity'] += 1
            break
    else:
        cart.append({
            'id': menu_id,
            'name': menu['name'],
            'price': menu['price'],
            'quantity': 1
        })
    session['cart'] = cart
    flash('เพิ่มเมนูเข้าตะกร้าแล้ว', 'success')
    return redirect(url_for('menu'))

@app.route('/cart/update/<int:menu_id>', methods=['POST'])
def cart_update(menu_id):
    action = request.form.get('action')
    cart = session.get('cart', [])
    for item in cart:
        if item['id'] == menu_id:
            if action == 'increase':
                item['quantity'] += 1
            elif action == 'decrease' and item['quantity'] > 1:
                item['quantity'] -= 1
            break
    session['cart'] = cart
    return redirect(url_for('cart'))

@app.route('/cart/remove/<int:menu_id>', methods=['POST'])
def cart_remove(menu_id):
    cart = session.get('cart', [])
    cart = [item for item in cart if item['id'] != menu_id]
    session['cart'] = cart
    return redirect(url_for('cart'))

@app.route('/cart/confirm', methods=['POST'])
def cart_confirm():
    cart = session.get('cart', [])
    table_no = request.form.get('table_no')
    if not cart or not table_no:
        flash('กรุณาเลือกเลขโต๊ะและตรวจสอบรายการอาหาร', 'danger')
        return redirect(url_for('cart'))
    import json
    from datetime import datetime
    bill_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    total = sum(item['price'] * item['quantity'] for item in cart)
    items_json = json.dumps(cart, ensure_ascii=False)
    conn = get_db_connection()
    # บันทึกบิล
    conn.execute('INSERT INTO bills (table_no, bill_time, items, total) VALUES (?, ?, ?, ?)',
                 (table_no, bill_time, items_json, total))
    # บันทึกยอดขายแต่ละเมนู
    sale_date = bill_time[:10]
    for item in cart:
        conn.execute('INSERT INTO sales (sale_date, menu_id, quantity, total_price) VALUES (?, ?, ?, ?)',
                     (sale_date, item['id'], item['quantity'], item['price'] * item['quantity']))
    conn.commit()
    conn.close()
    session['cart'] = []
    flash('สั่งอาหารสำเร็จ!', 'success')
    return redirect(url_for('cart'))

def init_db():
    conn = sqlite3.connect('yumpooma.db')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS bills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_no INTEGER,
            bill_time TEXT,
            items TEXT,
            total REAL
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_date TEXT,
            menu_id INTEGER,
            quantity INTEGER,
            total_price REAL
        )
    ''')
    conn.commit()
    conn.close()

if __name__ =="__main__":
    init_db()
    app.run(debug=True)