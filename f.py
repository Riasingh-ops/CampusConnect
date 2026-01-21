from flask import Flask, render_template, request, redirect, url_for, session, flash, abort   # Flask ke basic imports
from flask_mysqldb import MySQL  # MySQL connection ke liye
from werkzeug.utils import secure_filename  # File upload me filename safe banane ke liye
from werkzeug.security import generate_password_hash, check_password_hash  # Password hashing ke liye
import os
import uuid

import MySQLdb.cursors  # MySQL cursor for dict fetch

from flask_login import login_required, current_user  # User session management (abhi unused lag raha)

app = Flask(__name__)
app.secret_key = 'your_secret_key123'  # Flask session ke liye secret key, zaroori hota hai

# MySQL configuration details
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'Bau#80021'
app.config['MYSQL_DB'] = 'campus'

mysql = MySQL(app)  # MySQL instance create kiya Flask app se

# Home page route
@app.route('/')
def index():
    return render_template("index.html")  # index.html render karta hai

# Signup route - GET page load and POST form submit dono handle karta hai
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']  # form se username
        email = request.form['email']  # email
        college_name = request.form['college_name'].strip().lower()  # college name ko lower case me trim karke le rahe

        password = request.form['password']
        confirm_password = request.form['confirm_password']

        # Password confirmation check
        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return render_template('signup.html')

        # Sirf "m.m.mahila college" wale students ko allow karte hain signup
        if college_name != 'm.m.mahila college': 
            flash('Only students of M.M.Mahila College can sign up.', 'danger')
            return render_template('signup.html')  
        
        hashed_password = generate_password_hash(password)  # password ko hash karte hain

        cursor = mysql.connection.cursor()
        # Check karte hain username ya email already exist karta hai kya
        cursor.execute("SELECT * FROM users WHERE username = %s OR email = %s", (username, email))
        existing_user = cursor.fetchone()

        if existing_user:
            flash('Username or Email already exists!', 'warning')
            cursor.close()
            return render_template('signup.html')

        # Naya user insert karte hain database me
        cursor.execute(
            "INSERT INTO users (username, email, password, agreed_terms, is_admin, college_name) VALUES (%s, %s, %s, %s, %s, %s)",
            (username, email, hashed_password, True, False, college_name)
        )
        mysql.connection.commit()
        cursor.close()

        flash("Signup successful. Please login.", "success")
        return redirect(url_for('login'))

    # GET method me signup form render karte hain
    return render_template('signup.html')

# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        cursor = mysql.connection.cursor()
        # User ko username se fetch karte hain
        cursor.execute("SELECT id, username, email, password, agreed_terms, is_admin FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()

        # Agar admin user hai to manually check karte hain
        if username == 'admin' and password == 'admin123':
            session['admin_logged_in'] = True
            session['user_role'] = 'admin'
            session['is_admin'] = True
            return redirect(url_for('admin_dashboard'))

        # Normal user password check
        if user and check_password_hash(user[3], password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            return redirect(url_for('home'))
        else:
            flash('Invalid username or password.', 'danger')

    return render_template('login.html')
 
# Home page after login
@app.route("/home")
def home():
    if 'username' in session:
        return render_template('home.html', user=session['username'])
    else:
        return redirect(url_for('login'))

'''# File upload settings
UPLOAD_FOLDER = os.path.join('static', 'uploads')  # Folder jahan images save hongi
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}  # Allowed image formats
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)  # Folder agar exist nahi karta to create karte hain

# Check karte hain file allowed type ki hai ya nahi
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
'''
# Sell route - item upload karne ka form GET and POST dono handle karta hai




# UPLOAD FOLDER PATH SET KARO
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static/uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Allowed file check function
def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/sell', methods=['GET', 'POST'])
def sell():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor()

    if request.method == 'GET':
        cursor.execute("SELECT id, name FROM categories")
        categories = cursor.fetchall()
        cursor.close()
        return render_template('sell.html', categories=categories)

    # POST request handling
    title = request.form['title']
    category_id = int(request.form['category'])
    description = request.form['description']
    price = request.form['price']
    condition = request.form['condition']
    email = request.form['email']
    address = request.form['address']
    status = request.form['status']
    department_name = request.form['department_name']
    phone_number = request.form['phone_number']
    name = request.form['name']

    # Image handling
    image = request.files.get('image')
    if not image or image.filename == '':
        return "Please upload an image", 400

    if not allowed_file(image.filename):
        return "Invalid image format", 400

    filename = str(uuid.uuid4()) + "_" + secure_filename(image.filename)
    image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

    try:
        image.save(image_path)
    except Exception as e:
        print("Image save error:", e)
        return f"Image upload failed: {str(e)}", 500

    # Insert into database
    cursor.execute("""
        INSERT INTO items
        (title, category_id, description, image, user_id, price, item_condition, email, address, status, phone_number, department_name, name)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (title, category_id, description, filename, session['user_id'], price, condition, email, address, status, phone_number, department_name, name))

    mysql.connection.commit()
    cursor.close()
    return redirect(url_for('dashboard'))
'''@app.route('/sell', methods=['GET', 'POST'])
def sell():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor()

    if request.method == 'GET':
        cursor.execute("SELECT id, name FROM categories")  # Categories fetch karte hain dropdown ke liye
        categories = cursor.fetchall()
        cursor.close()
        return render_template('sell.html', categories=categories)

    # POST request ke liye form data fetch karte hain
    title = request.form['title']
    category_id = int(request.form['category'])
    description = request.form['description']
    price = request.form['price']
    condition = request.form['condition']
    email = request.form['email']
    address = request.form['address']
    status = request.form['status']
    image = request.files['image']
    department_name = request.form['department_name']
    phone_number = request.form['phone_number']
    name = request.form['name']

    # Image upload validation
    if not image or image.filename == '':
        return "Please upload an image", 400

    if not allowed_file(image.filename):
        return "Invalid image format", 400

    filename = secure_filename(image.filename)  # Filename safe banate hain
    image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    image.save(image_path)  # Image save karte hain server pe

    # Item ko database me insert karte hain
    cursor.execute("""
        INSERT INTO items
        (title, category_id, description, image, user_id, price, item_condition, email, address, status, phone_number, department_name, name)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (title, category_id, description, filename, session['user_id'], price, condition, email, address, status, phone_number, department_name, name))

    mysql.connection.commit()
    cursor.close()
    return redirect(url_for('dashboard'))
'''
# Admin dashboard - sirf admin users ke liye
'''@app.route('/admin_dashboard')
def admin_dashboard():
    # Admin session check
    if 'admin_logged_in' not in session or session.get('user_role') != 'admin':
        abort(403)  # Forbidden access agar admin nahi hai to

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

    # Total users excluding admin count
    cursor.execute("SELECT COUNT(*) as total_users FROM users WHERE is_admin = FALSE")
    total_users = cursor.fetchone()['total_users']

    # Total items count
    cursor.execute("SELECT COUNT(*) as total_items FROM items")
    total_items = cursor.fetchone()['total_items']

    # Sabhi users except admin fetch karte hain
    cursor.execute("SELECT * FROM users WHERE is_admin = FALSE")
    users = cursor.fetchall()

    # Categories fetch karte hain
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()

    # Sabhi items users aur categories ke saath join karke fetch karte hain latest first order me
    cursor.execute("""
        SELECT items.*, users.username, categories.name AS category_name
        FROM items
        JOIN users ON items.user_id = users.id
        JOIN categories ON items.category_id = categories.id
        ORDER BY items.id DESC
    """)
    items = cursor.fetchall()
    # Contact messages fetch karo (latest first)
    cursor.execute("SELECT * FROM contact ORDER BY submitted_at DESC")
contacts = cursor.fetchall()


cursor.close()
    

    # Admin dashboard template render karte hain saare data ke saath
    return render_template('admin_dashboard.html',
                           users=users,
                           categories=categories,
                           items=items,
                           total_users=total_users,
                           total_items=total_items)'''
# Admin dashboard - sirf admin users ke liye
@app.route('/admin_dashboard')
def admin_dashboard():
    # Admin session check
    if 'admin_logged_in' not in session or session.get('user_role') != 'admin':
        abort(403)  # Forbidden access agar admin nahi hai to

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

    # Total users excluding admin count
    cursor.execute("SELECT COUNT(*) as total_users FROM users WHERE is_admin = FALSE")
    total_users = cursor.fetchone()['total_users']

    # Total items count
    cursor.execute("SELECT COUNT(*) as total_items FROM items")
    total_items = cursor.fetchone()['total_items']

    # Sabhi users except admin fetch ke liye
    cursor.execute("SELECT * FROM users WHERE is_admin = FALSE")
    users = cursor.fetchall()

    # Categories fetch ke liye
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()

    # Sabhi items users aur categories ko fetch krane ke liye
    cursor.execute("""
        SELECT items.*, users.username, categories.name AS category_name
        FROM items
        JOIN users ON items.user_id = users.id
        JOIN categories ON items.category_id = categories.id
        ORDER BY items.id DESC
    """)
    items = cursor.fetchall()

    #  Contact messages fetch ke liye
    cursor.execute("SELECT * FROM contact ORDER BY submitted_at DESC")
    contacts = cursor.fetchall()

    cursor.close()

    return render_template('admin_dashboard.html',
                           users=users,
                           categories=categories,
                           items=items,
                           total_users=total_users,
                           total_items=total_items,
                           contacts=contacts)  # feedback pass kiya


# Admin delete user route
@app.route('/admin/delete_user/<int:user_id>')
def delete_user(user_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
    mysql.connection.commit()
    cursor.close()
    return redirect(url_for('admin_dashboard'))

# Admin view user ka items
@app.route('/admin/user/<int:user_id>',methods=['POST'])
def view_user_items(user_id):
    if not session.get('is_admin'):
        abort(403)

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM items WHERE user_id = %s", (user_id,))
    items = cursor.fetchall()
    cursor.close()
    return render_template('view_user_items.html', items=items)

# Admin delete item
@app.route('/admin/delete/<int:item_id>', methods=['POST'])
def admin_delete_item(item_id):
    if 'admin_logged_in' not in session:
        return redirect('/login')

    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM items WHERE id = %s", (item_id,))
    mysql.connection.commit()
    cursor.close()
    return redirect('/admin_dashboard')
#feedback 
@app.route('/admin/contact-messages')
def view_contact_messages():
    if session.get('role') != 'admin':
        abort(403)

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute("SELECT * FROM contact ORDER BY submitted_at DESC")
    contact_data = cursor.fetchall()
    cursor.close()

    # passing as 'contacts' to avoid confusion
    return render_template('admin_dashboard.html', contacts=contact_data)

# Buy category-wise items route (generic)
@app.route('/buy/<category>')
def buy_category(category):
    cursor = mysql.connection.cursor()
    query = "SELECT * FROM items WHERE category = %s AND is_public = TRUE"
    cursor.execute(query, (category,))
    items = cursor.fetchall()
    cursor.close()
    return render_template('category.html', items=items, category=category)

# User dashboard - logged in user ke items dikhaata hai
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM items WHERE user_id = %s", (session['user_id'],))
    items = cursor.fetchall()
    cursor.close()
    return render_template('dashboard.html', items=items)

# User delete item - sirf apna item delete kar sakta hai
@app.route('/delete_item/<int:item_id>')
def delete_item(item_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM items WHERE id = %s AND user_id = %s", (item_id, session['user_id']))
    mysql.connection.commit()
    cursor.close()
    return redirect(url_for('dashboard'))

'''# Admin delete user route
@app.route('/admin/delete_user/<int:user_id>')
def delete_user(user_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
    mysql.connection.commit()
    cursor.close()
    return redirect(url_for('admin_dashboard'))

# Admin view user ke items
@app.route('/admin/user/<int:user_id>',methods=['POST'])
def view_user_items(user_id):
    if not session.get('is_admin'):
        abort(403)

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM items WHERE user_id = %s", (user_id,))
    items = cursor.fetchall()
    cursor.close()
    return render_template('view_user_items.html', items=items)

# Admin delete item
@app.route('/admin/delete/<int:item_id>', methods=['POST'])
def admin_delete_item(item_id):
    if 'admin_logged_in' not in session:
        return redirect('/login')

    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM items WHERE id = %s", (item_id,))
    mysql.connection.commit()
    cursor.close()
    return redirect('/admin_dashboard')

@app.route('/admin/contact-messages')
def view_contact_messages():
    if session.get('role') != 'admin':
        abort(403)

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute("SELECT * FROM contact ORDER BY submitted_at DESC")
    contact_data = cursor.fetchall()
    cursor.close()

    # passing as 'contacts' to avoid confusion
    return render_template('admin_dashboard.html', contacts=contact_data)
'''


# Blog pages
@app.route("/blog1")
def blog1():
    return render_template('blog1.html')

@app.route("/blog2")
def blog2():
    return render_template('blog2.html')

@app.route("/blog3")
def blog3():
    return render_template('blog3.html')

# About page
@app.route("/about")
def about():
    return render_template('about.html')

# Category specific routes to fetch items and render their pages

@app.route('/book')
def book():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id FROM categories WHERE name = 'Books'")
    category_row = cursor.fetchone()
    if not category_row:
        flash("Books category not found!", "danger")
        return redirect(url_for('home'))
    category_id = category_row[0]
    cursor.execute("SELECT * FROM items WHERE category_id = %s AND is_public = TRUE", (category_id,))
    items = cursor.fetchall()
    cursor.close()
    return render_template('book.html', items=items)

@app.route("/stationery")
def stationery():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id FROM categories WHERE name = 'stationery'")
    category_row = cursor.fetchone()
    if not category_row:
        flash("stationery category not found!", "danger")
        return redirect(url_for('home'))
    category_id = category_row[0]
    cursor.execute("SELECT * FROM items WHERE category_id = %s AND is_public = TRUE", (category_id,))
    items = cursor.fetchall()
    cursor.close()
    return render_template('stationery.html', items=items)

@app.route("/clothes")
def clothes():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id FROM categories WHERE name = 'clothing'")
    category_row = cursor.fetchone()
    if not category_row:
        flash("clothes category not found!", "danger")
        return redirect(url_for('home'))
    category_id = category_row[0]
    cursor.execute("SELECT * FROM items WHERE category_id = %s AND is_public = TRUE", (category_id,))
    items = cursor.fetchall()
    cursor.close()
    return render_template('clothes.html', items=items)
  
@app.route("/hostel")
def hostel():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id FROM categories WHERE name = 'hostel'")
    category_row = cursor.fetchone()
    if not category_row:
        flash("hostel category not found!", "danger")
        return redirect(url_for('home'))
    category_id = category_row[0]
    cursor.execute("SELECT * FROM items WHERE category_id = %s AND is_public = TRUE", (category_id,))
    items = cursor.fetchall()
    cursor.close()
    return render_template('hostel.html', items=items)

@app.route("/event")
def event():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id FROM categories WHERE name = 'event'")
    category_row = cursor.fetchone()
    if not category_row:
        flash("event category not found!", "danger")
        return redirect(url_for('home'))
    category_id = category_row[0]
    cursor.execute("SELECT * FROM items WHERE category_id = %s AND is_public = TRUE", (category_id,))
    items = cursor.fetchall()
    cursor.close()
    return render_template('event.html', items=items)

@app.route("/electronic")
def electronic():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id FROM categories WHERE name = 'electronics'")
    category_row = cursor.fetchone()
    if not category_row:
        flash("electronic category not found!", "danger")
        return redirect(url_for('home'))
    category_id = category_row[0]
    cursor.execute("SELECT * FROM items WHERE category_id = %s AND is_public = TRUE", (category_id,))
    items = cursor.fetchall()
    cursor.close()
    return render_template('electronic.html', items=items)

@app.route("/note")
def note():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id FROM categories WHERE name = 'note'")
    category_row = cursor.fetchone()
    if not category_row:
        flash("note category not found!", "danger")
        return redirect(url_for('home'))
    category_id = category_row[0]
    cursor.execute("SELECT * FROM items WHERE category_id = %s AND is_public = TRUE", (category_id,))
    items = cursor.fetchall()
    cursor.close()
    return render_template('note.html', items=items)

# Contact form route
@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        rating = request.form['rating']
        message = request.form['message']

        # Feedback save karte hain database me
        cursor = mysql.connection.cursor()
        cursor.execute("INSERT INTO contact (name, email, rating, message) VALUES (%s, %s, %s, %s)",
                       (name, email, rating, message))
        mysql.connection.commit()
        cursor.close()

        flash('Thank you for your feedback!', 'success')
        return redirect('/home')

    return render_template('contact.html')

# User account page
@app.route("/account")
def account():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id, username, email FROM users WHERE id = %s", (session['user_id'],))
    user = cursor.fetchone()
    cursor.close()

    if user:
        user_data = {
            'id': user[0],
            'username': user[1],
            'email': user[2]
        }
        return render_template("account.html", user=user_data)
    else:
        flash("User not found", "danger")
        return redirect(url_for('login'))

# User profile page
@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id, username, email FROM users WHERE id = %s", (session['user_id'],))
    user_data = cursor.fetchone()
    cursor.close()

    if user_data:
        user = {
            'id': user_data[0],
            'username': user_data[1],
            'email': user_data[2]
        }
        return render_template('profile.html', user=user)
    else:
        flash("User not found", "danger")
        return redirect(url_for('login'))
    
# Logout route
@app.route('/logout')
def logout():
    '''user_id = session.get('user_id')
   if user_id:
        cursor = mysql.connection.cursor()
        cursor.execute("UPDATE users SET is_logged_in = FALSE WHERE id = %s", (user_id,))
        mysql.connection.commit()
        cursor.close()'''

    session.clear()  # session clear kar diya logout karte waqt
    flash('Logged out successfully!', 'info')
    return redirect(url_for('login'))

# Run the app
if __name__ == "__main__":
    app.run(debug=True)   # Debug mode on rakha development ke liye
