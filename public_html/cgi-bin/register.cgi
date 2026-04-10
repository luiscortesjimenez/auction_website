#!/usr/bin/python3

import cgi
import pymysql.cursors
import html
import bcrypt

print("Content-type: text/html\n")

# get from data
form = cgi.FieldStorage()
email = form.getvalue('email')
password = form.getvalue('password')

def html_response(title, message, back_url="../register.html"):
    return f"""
    <!DOCTYPE html>
    <html lang = "en">
    <head>
        <meta charset="UTF-8">
        <title>{html.escape(title)}</title>
    </head>
    <body>
        <h1>{html.escape(message)}</h1>
        <a href="{html.escape(back_url)}">Back</a>
    </body>
    </html>"""

# hash password
salt = bcrypt.gensalt()
password_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

# connect to database
try:
    db_connection = pymysql.connect (host='YOUR_DB_HOST', 
                                     user='YOUR_DB_USER', 
                                     password='YOUR_DB_PASSWORD', 
                                     database='YOUR_DB_NAME', 
                                     cursorclass=pymysql.cursors.DictCursor)
    
    with db_connection.cursor() as db_command:
        check_query = 'SELECT email FROM users WHERE email = %s'
        db_command.execute(check_query, (email,))
        if db_command.fetchone():
            print(html_response('Registration Failed', 'An account with this email already exists'))
        else:
            insert_query = 'INSERT INTO users (email, password_hash) VALUES (%s, %s)'
            db_command.execute(insert_query, (email, password_hash))
            db_connection.commit()
            print(html_response('Registration Successful', 'Account created.', back_url='../login.html'))
        
except pymysql.MySQLError as e:
    print(html_response('Database Error', f'Database connection error: {str(e)}'))

finally: 
    if 'db_connection' in locals():
        db_connection.close()


