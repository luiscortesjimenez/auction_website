#!/usr/bin/python3

import cgi
import pymysql.cursors
import html
import bcrypt
import http.cookies
import uuid
import datetime

# get form data
form = cgi.FieldStorage()
email = form.getvalue('email')
password = form.getvalue('password')

def html_response(title, message):
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>{html.escape(title)}</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 0;
                padding: 0;
                background-color: #f0f0f0;
            }}
            .header {{
                background-color: #363640;
                color: white;
                padding: 15px 50px;
                display: flex;
                justify-content: space-between; /* Space title and button group */
                align-items: center;
                box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
            }}
            .header h1 {{
                margin: 0;
                font-size: 1.5em; /* Matches "Welcome" size */
                font-weight: normal; /* "Welcome" in image is not bold */
            }}
            /* --- NEW: Button Container Styling --- */
            .header-nav {{
                display: flex;
                gap: 5px; /* Small space between buttons */
            }}
            .header a {{
                text-decoration: none;
            }}
            .header button {{
                background-color: #2E88FF; /* Blue color */
                color: white;
                border: none;
                padding: 8px 15px;
                text-align: center;
                text-decoration: none;
                display: inline-block;
                font-size: 14px;
                margin: 0;
                cursor: pointer;
                border-radius: 4px;
                transition: background-color 0.3s ease;
            }}
            .header button:hover {{
                background-color: #1e79cf;
            }}
            .header button.logout {{
                background-color: #f15b3c; /* Orange/Red color for Logout */
            }}
            .header button.logout:hover {{
                background-color: #d14930;
            }}
            .header button h3 {{
                margin: 0;
                font-size: 1em;
                font-weight: normal;
            }}
            /* --- END HEADER STYLING --- */
            .content {{
                padding: 50px;
            }}
            .content h1 {{
                color: #333;
                font-size: 2em;
                margin-top: 0;
            }}
            .content .back-link {{
                display: block;
                margin-top: 20px;
                color: #363640;
                text-decoration: none;
                font-weight: bold;
                transition: color 0.3s ease;
            }}
            .content .back-link:hover {{
                color: #007bff;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Welcome</h1>
            <div class="header-nav">
                <a href="https://blue.cs.sonoma.edu/~computerscientists/cgi-bin/all_items.cgi">
                    <button><h3>All Auctions / Bid</h3></button>
                </a>
                <a href="../add_item.html">
                    <button><h3>Sell Item / Start Auction</h3></button>
                </a>
                <a href="https://blue.cs.sonoma.edu/~computerscientists/cgi-bin/your_items.cgi">
                    <button><h3>My Listings</h3></button>
                </a>
                <a href="https://blue.cs.sonoma.edu/~computerscientists/index.html">
                    <button class="logout"><h3>Logout</h3></button>
                </a>
            </div>
        </div>
        <div class="content">
            <h1>{html.escape(message)}</h1>
            <a href="../login.html" class="back-link">Back to Login</a>
        </div>
    </body>
    </html>"""

def print_headers(title, message, cookie=None):
    """Prints proper CGI headers followed by HTML body."""
    if cookie:
        print("Content-Type: text/html")
        print(cookie.output())
    else:
        print("Content-Type: text/html")
    print()
    print(html_response(title, message))


# connect to database
try:
    db_connection = pymysql.connect (host = 'YOUR_DB_HOST',
                                     user = 'YOUR_DB_USER',
                                     password = 'YOUR_DB_PASSWORD',
                                     database = 'YOUR_DB_NAME',
                                     cursorclass = pymysql.cursors.DictCursor)

    with db_connection.cursor() as db_command:
        check_query = 'SELECT user_id, password_hash FROM users WHERE email = %s'
        db_command.execute(check_query, (email,))
        result = db_command.fetchone()
        
        if result:
            stored_hash = result['password_hash']
            if bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                session_id = str(uuid.uuid4())
                now = datetime.datetime.now()
                expires_at = now + datetime.timedelta(minutes=5)

                # Save session to database
                insert_query = 'INSERT INTO sessions (session_id, user_id, created_at, expires_at) VALUES (%s, %s, %s, %s)'
                db_command.execute(insert_query, (session_id, result['user_id'], now, expires_at))
                db_connection.commit()

                # Set session cookie
                cookie = http.cookies.SimpleCookie()
                cookie['session_id'] = session_id
                cookie['session_id']['path'] = '/'
                cookie['session_id']['httponly'] = True

                print_headers('Login Successful', 'Welcome', cookie)                   
            else:
                # This logic is for the "Incorrect password" message but uses the same header
                print_headers('Login Failed', 'Incorrect password.')
        else:
            # This logic is for the "User not found." message, matching the image content
            print_headers('Login Failed', 'User not found.')

except pymysql.MySQLError as e:
    print_headers('Database Error', f'Database connection error: {str(e)}')

finally: 
    if 'db_connection' in locals():
        db_connection.close()
