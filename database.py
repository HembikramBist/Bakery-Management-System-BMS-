import sqlite3

#Open database
conn = sqlite3.connect('database.db')

#Create table
conn.execute('''CREATE TABLE users 
		(userId INTEGER PRIMARY KEY, 
		password TEXT,
		email TEXT,
		fullname TEXT,
		phone TEXT
		)''')

conn.execute('''CREATE TABLE products
		(productId INTEGER PRIMARY KEY,
		name TEXT,
		price REAL,
		description TEXT,
		image TEXT,
		stock INTEGER,
		categoryId INTEGER,
		FOREIGN KEY(categoryId) REFERENCES categories(categoryId)
		)''')



conn.execute('''CREATE TABLE bill
	(userId INTEGER,
	productId INTEGER, 
    quantity INTEGER,
    FOREIGN KEY(userId) REFERENCES users(userId),
	FOREIGN KEY(productId) REFERENCES products(productId)
	)''')

conn.execute('''CREATE TABLE inventory
             (inventoryId INTEGER PRIMARY KEY,
              name TEXT,
              price REAL,
              description TEXT,
              image TEXT,
              stock INTEGER,
              unit INTEGER
             )''')

conn.execute('''CREATE TABLE categories
		(categoryId INTEGER PRIMARY KEY,
		name TEXT
		)''')
conn.execute("DROP TABLE IF EXISTS invoices")
conn.execute('''CREATE TABLE invoices (
                    invoiceId INTEGER PRIMARY KEY AUTOINCREMENT,
                    userId INTEGER NOT NULL,
                    totalPrice REAL NOT NULL,
                    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (userId) REFERENCES users(userId)
                )''')
conn.execute("DROP TABLE IF EXISTS invoiceItems")
conn.execute('''CREATE TABLE invoiceItems (
                    invoiceItemId INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoiceId INTEGER NOT NULL,
                    productId INTEGER NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    FOREIGN KEY (invoiceId) REFERENCES invoices(invoiceId),
                    FOREIGN KEY (productId) REFERENCES products(productId)
                )''')

conn.execute("INSERT INTO categories (name) VALUES ('Cake')")
conn.execute("INSERT INTO categories (name) VALUES ('Donut')")
conn.execute("INSERT INTO categories (name) VALUES ('Pastries')")



# commit changes and close connection
conn.commit()
conn.close()

