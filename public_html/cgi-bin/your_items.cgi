#!/usr/bin/python3
import cgi
import html
import os
import pymysql.cursors
import http.cookies
import datetime
import sys
import traceback
def html_response(title, content):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{html.escape(title)}</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            background-color: #f0f0f0;
            margin: 0;
            padding: 0;
        }}
        /* --- HEADER STYLES (MODIFIED) --- */
        .header {{
            background-color: #363640;
            color: white;
            padding: 15px 50px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 1.5em; 
            font-weight: normal; 
        }}
        .header-nav {{
            display: flex;
            gap: 5px; 
        }}
        .header a {{
            text-decoration: none;
        }}
        .header button {{
            background-color: #2E88FF;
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
            background-color: #f15b3c;
        }}
        .header button.logout:hover {{
            background-color: #d14930;
        }}
        .header button h3 {{
            margin: 0;
            font-size: 1em;
            font-weight: normal;
        }}
        /* --- END HEADER STYLES --- */
        .content {{
            padding: 30px;
        }}
        table {{
            border-collapse: collapse;
            width: 80%;
            margin: 20px auto;
            background: white;
            border-radius: 8px;
            overflow: hidden;
        }}
        th, td {{
            border: 1px solid #ccc;
            padding: 12px;
            text-align: left;
        }}
        th {{
            background-color: #2E88FF;
            color: white;
        }}
        tr:nth-child(even) {{
            background-color: #f9f9f9;
        }}
        a {{
            color: #007bff;
            text-decoration: none;
        }}
        a:hover {{
            text-decoration: underline;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{html.escape(title)}</h1>
        <div class="header-nav">
            <a href="https://blue.cs.sonoma.edu/~computerscientists/cgi-bin/all_items.cgi">
                <button><h3>All Auctions / Bid</h3></button>
            </a>
            <a href="https://blue.cs.sonoma.edu/~computerscientists/add_item.html">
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
        {content}
    </div>
</body>
</html>"""
def print_html(title, content):
    print("Content-Type: text/html\n")
    print(html_response(title, content))
try:
    # Parse cookies
    cookies = http.cookies.SimpleCookie(os.environ.get('HTTP_COOKIE'))
    session_cookie = cookies.get('session_id')
    if not session_cookie:
        print_html("Session Error", "No session cookie found. Please <a href='../login.html'>log in</a>.")
        sys.exit(0)
    session_id = session_cookie.value
    # Connect to DB
    db = pymysql.connect(
        host='YOUR_DB_HOST',
        user='YOUR_DB_USER',
        password='YOUR_DB_PASSWORD',
        database='YOUR_DB_NAME',
        cursorclass=pymysql.cursors.DictCursor
    )
    with db.cursor() as cur:
        # Validate session
        cur.execute('SELECT user_id, expires_at FROM sessions WHERE session_id = %s', (session_id,))
        session_data = cur.fetchone()
        if not session_data:
            print_html("Session Error", "Invalid session. Please <a href='../login.html'>log in</a>.")
            sys.exit(0)
        # Check if session expired
        if session_data['expires_at'] < datetime.datetime.now():
            cur.execute('DELETE FROM sessions WHERE session_id = %s', (session_id,))
            db.commit()
            print_html("Session Expired", "Your session has expired. Please <a href='../login.html'>log in</a> again.")
            sys.exit(0)
        user_id = session_data['user_id']
        # Fetch items for this user
        cur.execute('SELECT item_name, description FROM items WHERE seller_id = %s', (user_id,))
        items = cur.fetchall()
        # Optionally refresh session expiry
        new_expiry = datetime.datetime.now() + datetime.timedelta(minutes=5)
        cur.execute('UPDATE sessions SET expires_at = %s WHERE session_id = %s', (new_expiry, session_id))
        db.commit()

        # Build HTML output
        if items:
            rows = "".join(
                f"<tr><td>{html.escape(row['item_name'] or '')}</td>"
                f"<td>{html.escape(row['description'] or '')}</td></tr>"
                for row in items
            )
            table = f"<table><tr><th>Item</th><th>Description</th></tr>{rows}</table>"
            print_html("Your Items", table)
        else:
            print_html("Your Items", "You have no items yet.")
except pymysql.MySQLError:
    sys.stderr.write(traceback.format_exc())
    print_html("Database Error", "A database error occurred. Please try again later.")
except Exception:
    sys.stderr.write(traceback.format_exc())
    print_html("Error", "An unexpected error occurred.")
finally:
    if 'db' in locals():
        db.close()
