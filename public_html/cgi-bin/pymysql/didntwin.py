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
        }}
        table {{
            border-collapse: collapse;
            width: 95%;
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
        /* Highlight rows where the user lost the auction */
        tr.lost-item {{
            background-color: #ffcccc; /* Even deeper red for a permanent loss */
        }}
        a {{
            color: #007bff;
            text-decoration: none;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Your Completed Lost Auctions</h1>
        <div>
            <a href="../add_item.html" style="color:white; margin-right: 20px;">Sell an Item</a>
            <a href="logout.cgi" style="color:white;">Logout</a>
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
        if not session_data or session_data['expires_at'] < datetime.datetime.now():
            print_html("Session Error", "Invalid or expired session. Please <a href='../login.html'>log in</a>.")
            sys.exit(0)

        user_id = session_data['user_id']

        # Extend session expiration
        new_expiry = datetime.datetime.now() + datetime.timedelta(minutes=5)
        cur.execute('UPDATE sessions SET expires_at = %s WHERE session_id = %s', (new_expiry, session_id))
        db.commit()

        # Fetch auctions where:
        # 1. The auction has ENDED (a.end_time < NOW())
        # 2. The user has placed a bid (checked in HAVING)
        # 3. The user's highest bid was NOT the current highest bid (checked in HAVING)
        cur.execute("""
            SELECT
                a.auction_id,
                i.item_name,
                i.description,
                a.starting_bid,
                COALESCE(MAX(b_all.bid_amount), a.starting_bid) AS final_winning_bid,
                MAX(CASE WHEN b_all.user_id = %s THEN b_all.bid_amount ELSE NULL END) AS user_max_bid,
                a.start_time,
                a.end_time,
                i.seller_id
            FROM auctions a
            JOIN items i ON a.item_id = i.item_id
            LEFT JOIN bids b_all ON a.auction_id = b_all.auction_id
            WHERE a.is_active = 1 AND a.end_time < NOW()
            GROUP BY a.auction_id, i.item_name, i.description, a.starting_bid, a.start_time, a.end_time, i.seller_id
            -- Filter condition: user must have bid AND their max bid must be less than the final winning bid
            HAVING user_max_bid IS NOT NULL AND user_max_bid < final_winning_bid
            ORDER BY a.end_time DESC
        """, (user_id,))
        auctions = cur.fetchall()

        if auctions:
            rows = ""
            for row in auctions:
                try:
                    # Highlight rows in red to indicate a permanent loss
                    highlight = "lost-item"

                    final_winning_bid = float(row['final_winning_bid'] or row['starting_bid'] or 0.0)
                    user_max_bid = float(row['user_max_bid'] or 0.0)

                    start_str = row['start_time'].strftime('%Y-%m-%d %H:%M') if row['start_time'] else "N/A"
                    end_str = row['end_time'].strftime('%Y-%m-%d %H:%M') if row['end_time'] else "N/A"

                    rows += f"""
                        <tr class="{highlight}">
                            <td>{html.escape(row['item_name'] or '')}</td>
                            <td>{html.escape(row['description'] or '')}</td>
                            <td>${user_max_bid:.2f}</td>
                            <td>${final_winning_bid:.2f}</td>
                            <td>{end_str}</td>
                            <td>LOST</td>
                        </tr>
                    """
                except Exception:
                    rows += f"<tr><td colspan='6'>Error displaying auction {row.get('auction_id')}</td></tr>"
                    sys.stderr.write(f"Error rendering row {row}\n")
                    traceback.print_exc()

            table = f"""
            <p>The following auctions have ended, and you were not the winning bidder.</p>
            <table>
                <tr>
                    <th>Item</th>
                    <th>Description</th>
                    <th>Your Highest Bid</th>
                    <th>Final Winning Bid</th>
                    <th>End Time</th>
                    <th>Status</th>
                </tr>
                {rows}
            </table>
            """
            print_html("Your Completed Lost Auctions", table)
        else:
            print_html("Your Completed Lost Auctions", "No completed auctions found where you lost the bid.")

except Exception:
    sys.stderr.write(traceback.format_exc())
    print_html("Error", "An unexpected error occurred.")

finally:
    if 'db' in locals():
        db.close()