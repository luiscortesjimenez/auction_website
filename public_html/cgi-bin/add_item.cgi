#!/usr/bin/python3

import cgi
import html
import os
import pymysql.cursors
import http.cookies
import datetime
import sys
import traceback
import uuid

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
        .header {{
            background-color: #363640;
            color: white;
            padding: 15px 50px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .content {{
            padding: 30px;
            max-width: 600px;
            margin: auto;
            background: white;
            margin-top: 40px;
            border-radius: 8px;
            text-align: center;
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
        <a href="all_items.cgi" style="color:white;">Back to Auctions</a>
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

    form = cgi.FieldStorage()
    item_name = form.getvalue('item_name')
    description = form.getvalue('description')
    starting_bid = form.getvalue('starting_bid')
    start_time_str = form.getvalue('start_time')

    if not all([item_name, description, starting_bid, start_time_str]):
        print_html("Form Error", "All fields are required. Please go back and fill out the form.")
        sys.exit(0)

    start_time = datetime.datetime.strptime(start_time_str, "%Y-%m-%dT%H:%M")
    end_time = start_time + datetime.timedelta(days=7)  # 7-day auction

    with db.cursor() as cur:
        # Validate session
        cur.execute('SELECT user_id, expires_at FROM sessions WHERE session_id = %s', (session_id,))
        session_data = cur.fetchone()
        if not session_data or session_data['expires_at'] < datetime.datetime.now():
            print_html("Session Error", "Invalid or expired session. Please <a href='../login.html'>log in</a>.")
            sys.exit(0)

        user_id = session_data['user_id']

        # Insert item
        cur.execute(
            'INSERT INTO items (seller_id, item_name, description) VALUES (%s, %s, %s)',
            (user_id, item_name, description)
        )
        item_id = cur.lastrowid

        # Insert auction
        cur.execute(
            'INSERT INTO auctions (item_id, starting_bid, start_time, end_time, is_active) VALUES (%s, %s, %s, %s, %s)',
            (item_id, starting_bid, start_time, end_time, 1)
        )

        db.commit()

    print_html("Auction Created", f"Your item <strong>{html.escape(item_name)}</strong> has been listed for auction! It will end on {end_time.strftime('%Y-%m-%d %H:%M')}.")

except pymysql.MySQLError:
    sys.stderr.write(traceback.format_exc())
    print_html("Database Error", "A database error occurred. Please try again later.")

except Exception:
    sys.stderr.write(traceback.format_exc())
    print_html("Error", "An unexpected error occurred.")

finally:
    if 'db' in locals():
        db.close()

