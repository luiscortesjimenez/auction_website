#!/usr/bin/python3

import cgi
import html
import os
import pymysql.cursors
import http.cookies
import datetime
import sys
import traceback

def html_response(title, content, is_logged_in=False):
    header_links = ""
    # --- MODIFIED: Added classes for button styling ---
    if is_logged_in:
        header_links = """
            <a href="https://blue.cs.sonoma.edu/~computerscientists/cgi-bin/all_items.cgi" class="blue-btn">All Auctions / Bid</a>
            <a href="../add_item.html" class="blue-btn">Sell Item / Start Auction</a>
            <a href="https://blue.cs.sonoma.edu/~computerscientists/cgi-bin/your_items.cgi" class="blue-btn">My Listings</a>
            <a href="https://blue.cs.sonoma.edu/~computerscientists/index.html" class="orange-btn">Logout</a>
        """
    else:
        # Assuming the image links are for the logged-in state. 
        # For the logged-out state, we revert to simple links (Login/Register), 
        # but with the new button styling for consistency.
        header_links = """
            <a href="../login.html" class="blue-btn">Login</a>
            <a href="../register.html" class="blue-btn">Register</a>
        """
    # --------------------------------------------------
  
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
        /* --- NEW: Style the h1 to look like 'Welcome' in the image --- */
        .header h1 {{
            font-size: 20px;
            font-weight: normal; 
            margin: 0;
        }}
        /* --- NEW: Styles for Button-like Links in Header --- */
        .header a {{
            color: white;
            text-decoration: none;
            padding: 8px 15px;
            border-radius: 4px;
            margin-left: 10px;
            font-size: 14px;
            border: 1px solid transparent; 
            transition: background-color 0.15s;
        }}
        .header a.blue-btn {{
            background-color: #2E88FF;
            border-color: #2E88FF;
        }}
        .header a.blue-btn:hover {{
            background-color: #1e79cf;
        }}
        .header a.orange-btn {{
            background-color: #f15b3c;
            border-color: #f15b3c;
        }}
        .header a.orange-btn:hover {{
            background-color: #d14930;
        }}
        /* --- END NEW STYLES --- */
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
        tr.my-item {{
            background-color: #d1ffd1;
        }}
        form {{
            margin: 0;
        }}
        input[type="number"] {{
            width: 80px;
            padding: 5px;
        }}
        input[type="submit"] {{
            background-color: #2E88FF;
            color: white;
            border: none;
            padding: 5px 10px;
            cursor: pointer;
            border-radius: 3px;
        }}
        input[type="submit"]:hover {{
            background-color: #1e79cf;
        }}
        /* Kept the original 'a' style for non-header links */
        a {{
            color: #007bff;
            text-decoration: none;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{html.escape(title)}</h1>
        <div>
            {header_links}
        </div>
    </div>
    <div class="content">
        {content}
    </div>
</body>
</html>"""

# ... (rest of your print_html, try/except/finally blocks remain unchanged)
# ...

def print_html(title, content, is_logged_in=False):
    print("Content-Type: text/html\n")
    print(html_response(title, content, is_logged_in))

try:
    # Parse cookies
    cookies = http.cookies.SimpleCookie(os.environ.get('HTTP_COOKIE'))
    session_cookie = cookies.get('session_id')
    
    user_id = None
    is_logged_in = False
    
    # Connect to DB
    db = pymysql.connect(
        host='YOUR_DB_HOST',
        user='YOUR_DB_USER',
        password='YOUR_DB_PASSWORD',
        database='YOUR_DB_NAME',
        cursorclass=pymysql.cursors.DictCursor
    )

    with db.cursor() as cur:
        # Check if user is logged in
        if session_cookie:
            session_id = session_cookie.value
            cur.execute('SELECT user_id, expires_at FROM sessions WHERE session_id = %s', (session_id,))
            session_data = cur.fetchone()
            
            if session_data and session_data['expires_at'] >= datetime.datetime.now():
                user_id = session_data['user_id']
                is_logged_in = True
              
                # Extend session expiration
                new_expiry = datetime.datetime.now() + datetime.timedelta(minutes=5)
                cur.execute('UPDATE sessions SET expires_at = %s WHERE session_id = %s', (new_expiry, session_id))
                db.commit()

        # Fetch all unexpired auctions ordered by end time (soonest first)
        cur.execute("""
            SELECT
                a.auction_id,
                i.item_name,
                i.description,
                a.starting_bid,
                COALESCE(MAX(b.bid_amount), a.starting_bid) AS current_bid,
                a.start_time,
                a.end_time,
                i.seller_id
            FROM auctions a
            JOIN items i ON a.item_id = i.item_id
            LEFT JOIN bids b ON a.auction_id = b.auction_id
            WHERE a.is_active = 1 AND a.end_time > NOW()
            GROUP BY a.auction_id, i.item_name, i.description, a.starting_bid, a.start_time, a.end_time, i.seller_id
            ORDER BY a.end_time ASC
        """)
        auctions = cur.fetchall()

        if auctions:
            rows = ""
            for row in auctions:
                try:
                    my_item = is_logged_in and (row['seller_id'] == user_id)
                    highlight = "my-item" if my_item else ""
                    bid_form = ""

                    # Ensure current_bid is numeric
                    current_bid = float(row['current_bid'] or row['starting_bid'] or 0.0)
                    min_bid = current_bid + 0.01

                    # Show bid button only if logged in and not own item
                    if is_logged_in and not my_item:
                        bid_form = f"""
                            <form action="place_bid.cgi" method="post">
                                <input type="hidden" name="auction_id" value="{row['auction_id']}">
                                <input type="number" name="bid_amount" step="0.01" min="{min_bid:.2f}" required>
                                <input type="submit" value="Bid">
                            </form>
                        """
                    elif my_item:
                        bid_form = "<em>Your item</em>"

                    # Safely format datetime
                    start_str = row['start_time'].strftime('%Y-%m-%d %H:%M') if row['start_time'] else "N/A"
                    end_str = row['end_time'].strftime('%Y-%m-%d %H:%M') if row['end_time'] else "N/A"

                    rows += f"""
                        <tr class="{highlight}">
                            <td>{html.escape(row['item_name'] or '')}</td>
                            <td>{html.escape(row['description'] or '')}</td>
                            <td>${current_bid:.2f}</td>
                            <td>{start_str}</td>
                            <td>{end_str}</td>
                            <td>{bid_form}</td>
                        </tr>
                    """
                except Exception:
                    rows += f"<tr><td colspan='6'>Error displaying auction {row.get('auction_id')}</td></tr>"
                    sys.stderr.write(f"Error rendering row {row}\n")
                    traceback.print_exc()

            table = f"""
            <table>
                <tr>
                    <th>Item</th>
                    <th>Description</th>
                    <th>Current Bid</th>
                    <th>Start</th>
                    <th>End</th>
                    <th>Action</th>
                </tr>
                {rows}
            </table>
            """
            # The title passed here needs to be "Welcome" to match the image, but the page content is "All Auctions"
            print_html("Welcome", table, is_logged_in)
        else:
            print_html("Welcome", "No active auctions available.", is_logged_in)

except Exception:
    sys.stderr.write(traceback.format_exc())
    print_html("Error", "An unexpected error occurred.", False)

finally:
    if 'db' in locals():
        db.close()
