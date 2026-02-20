from flask import *
import sqlite3, hashlib, os
from werkzeug.utils import secure_filename






app = Flask(__name__)
app.secret_key = 'random string'
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = set(['jpeg', 'jpg', 'png', 'gif'])
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def getLoginDetails():
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        if 'email' not in session:
            loggedIn = False
            fullname = ''
            noOfItems = 0
        else:
            loggedIn = True
            cur.execute("SELECT userId, fullname FROM users WHERE email = ?", (session['email'], ))
            result = cur.fetchone()
            if result is not None:
                userId, fullname = result
                cur.execute("SELECT count(productId) FROM bill WHERE userId = ?", (userId, ))
                noOfItems = cur.fetchone()[0]
            else:
                userId, fullname = None, None
                noOfItems = 0
    conn.close()
    return (loggedIn, fullname, noOfItems)


@app.route("/")
def root():
    loggedIn, fullname, noOfItems = getLoginDetails()
    if not loggedIn:
        return render_template('login.html')
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute('SELECT productId, name, price, description, image, stock FROM products')
        itemData = cur.fetchall()
        cur.execute('SELECT categoryId, name FROM categories')
        categoryData = cur.fetchall()
    itemData = parse(itemData)   
    return render_template('home.html', itemData=itemData, loggedIn=loggedIn, firstName=fullname, noOfItems=noOfItems, categoryData=categoryData)







@app.route('/dashboard')
def dashboard():
    # Open database
    conn = sqlite3.connect('database.db')

    # Get total number of products
    cursor = conn.execute('SELECT COUNT(*) FROM products')
    total_products = cursor.fetchone()[0]

    # Get total number of inventory
    cursor = conn.execute('SELECT COUNT(*) FROM inventory')
    total_inventory = cursor.fetchone()[0]

    # Get total sales
    cursor = conn.execute('SELECT SUM(totalPrice) FROM invoices')
    total_sales = cursor.fetchone()[0]

    # Get list of invoices with full name of user
    cursor = conn.execute('SELECT invoices.invoiceId, users.fullname, invoices.totalPrice, invoices.date FROM invoices JOIN users ON invoices.userId = users.userId')

    # Build list of invoices
    invoices = []
    for row in cursor.fetchall():
        invoices.append({
            'invoiceId': row[0],
            'fullname': row[1],
            'totalPrice': row[2],
            'date': row[3]
        })

    # Close connection
    conn.close()

    # Render template with dashboard and invoices
    return render_template('dashboard.html', total_products=total_products, total_inventory=total_inventory, total_sales=total_sales, invoices=invoices)





@app.route("/add")
def admin():
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute("SELECT categoryId, name FROM categories")
        categories = cur.fetchall()
    conn.close()
    return render_template('add.html', categories=categories)

@app.route("/addItem", methods=["GET", "POST"])
def addItem():
    if request.method == "POST":
        name = request.form['name']
        price = float(request.form['price'])
        description = request.form['description']
        stock = int(request.form['stock'])
        categoryId = int(request.form['category'])

        #Uploading image procedure
        image = request.files['image']
        if image and allowed_file(image.filename):
            filename = secure_filename(image.filename)
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        imagename = filename
        with sqlite3.connect('database.db') as conn:
            try:
                cur = conn.cursor()
                cur.execute('''INSERT INTO products (name, price, description, image, stock, categoryId) VALUES (?, ?, ?, ?, ?, ?)''', (name, price, description, imagename, stock, categoryId))
                conn.commit()
                msg="added successfully"
            except:
                msg="error occured"
                conn.rollback()
        conn.close()
        print(msg)
        return redirect(url_for('root'))
# Edit product
@app.route('/editProduct')
def editProduct():
    productId = request.args.get('productId')
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute('SELECT * FROM products WHERE productId = ?', (productId,))
        productData = cur.fetchone()
        cur.execute('SELECT categoryId, name FROM categories')
        categories = cur.fetchall()
    conn.close()
    return render_template('editProduct.html', productData=productData, categories=categories)

@app.route("/updateProduct/<int:product_id>", methods=["POST"])
def updateProduct(product_id):
    name = request.form['name']
    price = request.form['price']
    description = request.form['description']
    stock = request.form['stock']
    category_id = request.form['category']
    image = request.files.get('image')

    with sqlite3.connect('database.db') as conn:
        try:
            cur = conn.cursor()
            cur.execute('SELECT image FROM products WHERE productId = ?', (product_id,))
            current_image = cur.fetchone()[0]
            if image:
                filename = secure_filename(image.filename)
                image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                os.remove(os.path.join(app.config['UPLOAD_FOLDER'], current_image))
            else:
                filename = current_image
            cur.execute('UPDATE products SET name=?, price=?, description=?, image=?, stock=?, categoryId=? WHERE productId = ?',
                        (name, price, description, filename, stock, category_id, product_id))
            conn.commit()
            msg = "Updated successfully"
        except:
            conn.rollback()
            msg = "Error occurred"
    conn.close()
    print(msg)
    return redirect(url_for('root'))


# Remove Product

@app.route("/remove")
def remove():
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute('SELECT productId, name, price, description, image, stock FROM products')
        data = cur.fetchall()
    conn.close()
    return render_template('remove.html', data=data)

@app.route("/removeItem")
def removeItem():
    productId = request.args.get('productId')
    with sqlite3.connect('database.db') as conn:
        try:
            cur = conn.cursor()
            cur.execute('DELETE FROM products WHERE productID = ?', (productId, ))
            conn.commit()
            msg = "Deleted successsfully"
        except:
            conn.rollback()
            msg = "Error occured"
    conn.close()
    print(msg)
    return redirect(url_for('root'))


# Inventory##########################################################################################################################################
@app.route("/inventory")
def inventory():
    loggedIn, fullname, noOfItems = getLoginDetails()
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute('SELECT inventoryId, name, price, description, image, stock, unit FROM inventory')
        itemData = cur.fetchall()
    itemData = parse(itemData)   
    return render_template('inventory.html', itemData=itemData, loggedIn=loggedIn, fullname=fullname, noOfItems=noOfItems)

@app.route("/addInv")
def addInv():
    
    return render_template('addInventory.html')

@app.route("/addInventory", methods=["GET", "POST"])
def addInventory():
    if request.method == "POST":
        name = request.form['name']
        price = float(request.form['price'])
        description = request.form['description']
        stock = int(request.form['stock'])
        unit = request.form['unit']

        # Uploading image procedure
        image = request.files['image']
        if image and allowed_file(image.filename):
            filename = secure_filename(image.filename)
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        imagename = filename

        with sqlite3.connect('database.db') as conn:
            try:
                cur = conn.cursor()
                cur.execute('''INSERT INTO inventory (name, price, description, image, stock, unit)
                                VALUES (?, ?, ?, ?, ?, ?)''', (name, price, description, imagename, stock, unit))
                conn.commit()
                msg = "added successfully"
            except:
                msg = "error occured"
                conn.rollback()
        
        conn.close()
        print(msg)
        return redirect(url_for('inventory'))
    
# Function to render the remove.html page
@app.route("/removeInv")
def removeInv():
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute('SELECT inventoryId, name, price, description, image, stock, unit FROM inventory')
        data = cur.fetchall()
    conn.close()
    return render_template('removeInventory.html', data=data)

# Function to remove an item from the inventory
@app.route("/removeInventory")
def removeInventory():
    inventoryId = request.args.get('inventoryId')
    with sqlite3.connect('database.db') as conn:
        try:
            cur = conn.cursor()
            cur.execute('DELETE FROM inventory WHERE inventoryId = ?', (inventoryId, ))
            
            conn.commit()
            msg = "Deleted successfully"
        except:
            conn.rollback()
            msg = "Error occurred"
    conn.close()
    print(msg)
    return redirect(url_for('inventory'))

@app.route('/editInventory')
def editInventory():
    inventoryId = request.args.get('inventoryId')
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute('SELECT * FROM inventory WHERE inventoryId = ?', (inventoryId,))
        inventoryData = cur.fetchone()
    conn.close()
    return render_template('editInventory.html', inventoryData=inventoryData)

@app.route("/updateInventory/<int:inventory_id>", methods=["POST"])
def updateInventory(inventory_id):
    name = request.form['name']
    price = request.form['price']
    description = request.form['description']
    stock = request.form['stock']
    unit = request.form['unit']
    image = request.files.get('image')

    with sqlite3.connect('database.db') as conn:
        try:
            cur = conn.cursor()
            cur.execute('SELECT image FROM inventory WHERE inventoryId = ?', (inventory_id,))
            current_image = cur.fetchone()[0]
            if image:
                filename = secure_filename(image.filename)
                image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                os.remove(os.path.join(app.config['UPLOAD_FOLDER'], current_image))
            else:
                filename = current_image
            cur.execute('UPDATE inventory SET name=?, price=?, description=?, image=?, stock=?, unit=? WHERE inventoryId = ?',
                        (name, price, description, filename, stock, unit, inventory_id))
            conn.commit()
            msg = "Updated successfully"
        except:
            conn.rollback()
            msg = "Error occurred"
    conn.close()
    print(msg)
    return redirect(url_for('inventory'))



@app.route("/displayCategory")
def displayCategory():
    loggedIn, firstName, noOfItems = getLoginDetails()
    categoryId = request.args.get("categoryId")
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute("SELECT products.productId, products.name, products.price, products.image, categories.name FROM products, categories WHERE products.categoryId = categories.categoryId AND categories.categoryId = ?", (categoryId, ))
        data = cur.fetchall()
    conn.close()
    if not data:
        # There are no items in this category
        categoryName = ""
        message = "There are no items in this category."
        return render_template('home.html', message=message, loggedIn=loggedIn, firstName=firstName, noOfItems=noOfItems, categoryName=categoryName)
    else:
        categoryName = data[0][4]
        data = parse(data)
        return render_template('displayCategory.html', data=data, loggedIn=loggedIn, firstName=firstName, noOfItems=noOfItems, categoryName=categoryName)













@app.route("/loginForm")
def loginForm():
    if 'email' in session:
        return redirect(url_for('root'))
    else:
        return render_template('login.html', error='')

@app.route("/login", methods = ['POST', 'GET'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        if is_valid(email, password):
            session['email'] = email
            return redirect(url_for('root'))
        else:
            error = 'Invalid UserId / Password'
            return render_template('login.html', error=error)

@app.route("/productDescription")
def productDescription():
    loggedIn, firstName, noOfItems = getLoginDetails()
    productId = request.args.get('productId')
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute('SELECT productId, name, price, description, image, stock FROM products WHERE productId = ?', (productId, ))
        productData = cur.fetchone()
    conn.close()
    return render_template("productDescription.html", data=productData, loggedIn = loggedIn, firstName = firstName, noOfItems = noOfItems)
@app.route("/inventoryDescription")
def inventoryDescription():
    loggedIn, firstName, noOfItems = getLoginDetails()
    inventoryId = request.args.get('inventoryId')
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute('SELECT inventoryId, name, price, description, image, stock, unit FROM inventory WHERE inventoryId = ?', (inventoryId, ))
        inventoryData = cur.fetchone()
    conn.close()
    return render_template("inventoryDescription.html", data=inventoryData, loggedIn = loggedIn, firstName = firstName, noOfItems = noOfItems)


@app.route("/addToCart")
def addToCart():
    if 'email' not in session:
        return redirect(url_for('loginForm'))
    else:
        productId = int(request.args.get('productId'))
        with sqlite3.connect('database.db') as conn:
            cur = conn.cursor()
            cur.execute("SELECT userId FROM users WHERE email = ?", (session['email'], ))
            result = cur.fetchone()
            if result:
                userId = result[0]
                try:
                    cur.execute("SELECT * FROM bill WHERE userId = ? AND productId = ?", (userId, productId))
                    row = cur.fetchone()
                    if row:
                        # If the row already exists, update the quantity column
                        cur.execute("UPDATE bill SET quantity = quantity + 1 WHERE userId = ? AND productId = ?", (userId, productId))
                    else:
                        # Otherwise, insert a new row with quantity 1
                        cur.execute("INSERT INTO bill (userId, productId, quantity) VALUES (?, ?, ?)", (userId, productId, 1))
                    conn.commit()
                    msg = "Added successfully"
                except:
                    conn.rollback()
                    msg = "Error occurred"
            else:
                msg = "User not found"
        conn.close()
        return redirect(url_for('root'))

@app.route("/bill")
def bill():
    if 'email' not in session:
        return redirect(url_for('loginForm'))
    loggedIn, fullname, noOfItems = getLoginDetails()
    email = session['email']
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute("SELECT userId FROM users WHERE email = ?", (email, ))
        userId = cur.fetchone()
        if userId is None:
            # Handle the case where no rows were found
            return render_template("login.html", message="User not found")
        userId = userId[0]
        cur.execute("SELECT products.productId, products.name, products.price, products.image, bill.quantity FROM products INNER JOIN bill ON products.productId = bill.productId WHERE bill.userId = ?", (userId,))
        products = cur.fetchall()
    totalPrice = 0
    for row in products:
        totalPrice += row[2] * row[4]
    return render_template("bill.html", products=products, totalPrice=totalPrice, loggedIn=loggedIn, fullname=fullname, noOfItems=noOfItems)

@app.route("/forgotPassword", methods=["GET", "POST"])
def forgotPassword():
    if request.method == "POST":
        email = request.form.get("email")
        new_password = request.form.get("new_password")
        confirm_password = request.form.get("confirm_password")

        if new_password != confirm_password:
            flash("Passwords do not match. Please try again.", "error")
        else:
            # Update user password in the database
            with sqlite3.connect('database.db') as con:
                try:
                    cur = con.cursor()
                    cur.execute('UPDATE users SET password=? WHERE email=?', (hashlib.md5(new_password.encode()).hexdigest(), email))
                    con.commit()
                    flash("Your password has been updated successfully.", "info")
                except:
                    con.rollback()
                    flash("Sorry, we could not update your password. Please try again.", "error")
            con.close()
    return render_template("forgotPassword.html")














@app.route("/removeFromCart")
def removeFromCart():
    if 'email' not in session:
        return redirect(url_for('loginForm'))
    email = session['email']
    productId = int(request.args.get('productId'))
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute("SELECT userId FROM users WHERE email = ?", (email, ))
        userId = cur.fetchone()[0]
        try:
            cur.execute("DELETE FROM bill WHERE userId = ? AND productId = ?", (userId, productId))
            conn.commit()
            msg = "removed successfully"
        except:
            conn.rollback()
            msg = "error occured"
    conn.close()
    return redirect(url_for('root'))

@app.route("/logout")
def logout():
    session.pop('email', None)
    return render_template("login.html")

def is_valid(email, password):
    con = sqlite3.connect('database.db')
    cur = con.cursor()
    cur.execute('SELECT email, password FROM users')
    data = cur.fetchall()
    for row in data:
        if row[0] == email and row[1] == hashlib.md5(password.encode()).hexdigest():
            return True
    return False

@app.route("/register", methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # Parse form data
        fullname = request.form['fullname']
        phone = request.form['phone']
        email = request.form['email']
        password = request.form['password']

        # Check if any field is empty
        if not fullname or not phone or not email or not password:
            msg = "Please fill all the fields"
            return render_template("register.html", error=msg)

        # Check if phone number is 10 digits
        if len(phone) != 10:
            msg = "Please enter a valid 10-digit phone number"
            return render_template("register.html", error=msg)

        # Check if password is at least 8 digits
        if len(password) < 8:
            msg = "Password should be at least 8 characters long"
            return render_template("register.html", error=msg)

        # Insert data into database
        with sqlite3.connect('database.db') as con:
            try:
                cur = con.cursor()
                cur.execute('INSERT INTO users (password, email, fullname, phone) VALUES (?, ?, ?, ?)',
                            (hashlib.md5(password.encode()).hexdigest(), email, fullname, phone))
                con.commit()
                msg = "Registered Successfully"
                return render_template("login.html", error=msg)
            except:
                con.rollback()
                msg = "Error occured"
                return render_template("register.html", error=msg)

    return render_template("register.html")


@app.route("/generateInvoice", methods=["POST"])
def generateInvoice():
    if 'email' not in session:
        return redirect(url_for('loginForm'))
    else:
        email = session['email']
        with sqlite3.connect('database.db') as conn:
            cur = conn.cursor()
            cur.execute("SELECT userId FROM users WHERE email = ?", (email, ))
            userId = cur.fetchone()[0]
            cur.execute("SELECT products.productId, products.name, products.price, products.stock, bill.quantity FROM products INNER JOIN bill ON products.productId = bill.productId WHERE bill.userId = ?", (userId,))
            products = cur.fetchall()
            if not products:  # Check if bill is empty
                flash("Your bill is empty.")
                return redirect(url_for('bill'))
            totalPrice = 0
            cur.execute("INSERT INTO invoices (userId, totalPrice) VALUES (?, ?)", (userId, totalPrice))
            invoiceId = cur.lastrowid
            for row in products:
                # Retrieve the quantity from the form data
                quantity = int(request.form.get('quantity-{}'.format(row[0]), 0))
                totalPrice += row[2] * quantity
                cur.execute("UPDATE products SET stock = ? WHERE productId = ?", (row[3] - quantity, row[0]))
                cur.execute("INSERT INTO invoiceItems (invoiceId, productId, quantity, price) VALUES (?, ?, ?, ?)", (invoiceId, row[0], quantity, row[2]))
            cur.execute("DELETE FROM bill WHERE userId = ?", (userId,))
            cur.execute("UPDATE invoices SET totalPrice = ? WHERE invoiceId = ?", (totalPrice, invoiceId))
            conn.commit()
        conn.close()
        return redirect(url_for('invoice', invoiceId=invoiceId))



@app.route("/invoice/<int:invoiceId>")
def invoice(invoiceId):
    if 'email' not in session:
        return redirect(url_for('loginForm'))
    else:
        email = session['email']
        with sqlite3.connect('database.db') as conn:
            cur = conn.cursor()
            cur.execute("SELECT userId FROM users WHERE email = ?", (email, ))
            userId = cur.fetchone()[0]
            cur.execute("SELECT * FROM invoices WHERE invoiceId = ? AND userId = ?", (invoiceId, userId))
            invoice = cur.fetchone()
            if invoice is None:
                # Handle the case where no rows were found
                return render_template("login.html", message="Invoice not found")
            cur.execute("SELECT products.name, invoiceItems.quantity, invoiceItems.price FROM products INNER JOIN invoiceItems ON products.productId = invoiceItems.productId WHERE invoiceItems.invoiceId = ?", (invoiceId,))
            items = cur.fetchall()
        totalPrice = invoice[2]
        return render_template("invoice.html", items=items, totalPrice=totalPrice)





    




    





@app.route("/registerationForm")
def registrationForm():
    return render_template("register.html")

def allowed_file(filename):
    return '.' in filename and \
            filename.rsplit('.', 1)[1] in ALLOWED_EXTENSIONS

def parse(data):
    ans = []
    i = 0
    while i < len(data):
        curr = []
        for j in range(7):
            if i >= len(data):
                break
            curr.append(data[i])
            i += 1
        ans.append(curr)
    return ans

if __name__ == '__main__':
    app.run(debug=True)
