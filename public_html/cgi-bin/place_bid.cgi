#!/usr/bin/python3

import cgi
import html
import os
import pymysql.cursors
import http.cookies
import datetime
import sys
import traceback

def html_page(title, message):
    print("Content-Type: text/html\n")
    print(f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>{html.escape(title)}</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                background-color: #f0f0f0;
                margin: 0;
                padding: 40px;
            }}
            .container {{
                background: white;
                padding: 20px 30px;
                border-radius: 8px;
                max-width: 500px;
                margin: auto;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            }}
            h2 {{
                color: #363640;
            }}
            a {{
                display: inline-block;
                margin-top: 20px;
                text-decoration: none;
                color: #2E88FF;
            }}
            a:hover {{
                text-decoration: underline;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h2>{html.escape(title)}</h2>
            <p>{html.escape(message)}</p>
            <a href="all_items.cgi">⬅ Back to Auctions</a>
        </div>
    </body>
    </html>
    """)

try:
    # Parse form data
    form = cgi.FieldStorage()
    auction_id = form.getvalue('auction_id')
    bid_amount = form.getvalue('bid_amount')

    if not auction_id or not bid_amount:
        html_page("Error", "Invalid form submission. Please go back and try again.")
        sys.exit(0)

    bid_amount = float(bid_amount)

    # Parse session cookie
    cookies = http.cookies.SimpleCookie(os.environ.get('HTTP_COOKIE'))
    session_cookie = cookies.get('session_id')
    if not session_cookie:
        html_page("Session Error", "Please log in before placing a bid.")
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
        cur.execute("SELECT user_id, expires_at FROM sessions WHERE session_id = %s", (session_id,))
        session_data = cur.fetchone()
        if not session_data or session_data['expires_at'] < datetime.datetime.now():
            html_page("Session Error", "Your session has expired. Please log in again.")
            sys.exit(0)

        user_id = session_data['user_id']

        # Extend session expiry
        new_expiry = datetime.datetime.now() + datetime.timedelta(minutes=5)
        cur.execute("UPDATE sessions SET expires_at = %s WHERE session_id = %s", (new_expiry, session_id))
        db.commit()

        # Fetch auction and seller info
        cur.execute("""
            SELECT a.auction_id, a.starting_bid, a.is_active, a.end_time, i.seller_id
            FROM auctions a
            JOIN items i ON a.item_id = i.item_id
            WHERE a.auction_id = %s
        """, (auction_id,))
        auction = cur.fetchone()

        if not auction:
            html_page("Error", "Auction not found.")
            sys.exit(0)

        if auction['seller_id'] == user_id:
            html_page("Error", "You cannot bid on your own auction.")
            sys.exit(0)

        if not auction['is_active'] or auction['end_time'] < datetime.datetime.now():
            html_page("Error", "This auction has ended.")
            sys.exit(0)

        # Get current highest bid
        cur.execute("SELECT MAX(bid_amount) AS highest FROM bids WHERE auction_id = %s", (auction_id,))
        result = cur.fetchone()
        highest = result['highest'] or auction['starting_bid']

        if bid_amount <= highest:
            html_page("Error", f"Your bid must be higher than the current highest bid (${highest:.2f}).")
            sys.exit(0)

        # Record the bid
        cur.execute("""
            INSERT INTO bids (auction_id, bidder_id, bid_amount, bid_time)
            VALUES (%s, %s, %s, NOW())
        """, (auction_id, user_id, bid_amount))
        db.commit()

        html_page("Bid Placed Successfully", f"Your bid of ${bid_amount:.2f} has been recorded!")

except Exception:
    sys.stderr.write(traceback.format_exc())
    html_page("Error", "An unexpected error occurred while processing your bid. Please try again later.")

finally:
    if 'db' in locals():
        db.close()

