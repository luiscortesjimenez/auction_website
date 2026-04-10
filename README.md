### Auction Website

Full-stack online auction platform built with Python CGI and MySQL. Users can register accounts, list items for sale, browse active auctions, and place competitive bids — all through a clean web interface.

---

### Features
- **User Registration & Login** — accounts with bcrypt-hashed passwords
- **Session Authentication** — cookie-based sessions with auto-expiring 5-minute windows
- **List Items for Auction** — sellers set a name, description, starting bid, and start time; auctions auto-expire after 7 days
- **Place Bids** — validates login status, auction expiry, minimum bid, and prevents self-bidding
- **View Listings** — browse all active auctions, see your own listed items, and track current bids

### Tech Stack
- **Frontend:** HTML, CSS
- **Backend:** Python 3 (CGI)
- **Database:** MySQL (via PyMySQL)
- **Auth:** bcrypt, UUID session tokens

### Project Structure
```
public_html/
├── index.html            # Landing page
├── login.html            # Login form
├── register.html         # Registration form
├── add_item.html         # Sell an item form
├── currentbids.html      # Current bids view
├── selling.html          # Selling dashboard
├── purchases.html        # Purchase history
├── transactions.html     # Transaction history
├── didntwin.html         # Lost auction view
└── cgi-bin/
    ├── login.cgi         # Handles authentication
    ├── register.cgi      # Handles registration
    ├── all_items.cgi     # Lists all active auctions
    ├── add_item.cgi      # Creates new item + auction
    ├── place_bid.cgi     # Processes bids
    ├── your_items.cgi    # Shows user's listed items
    └── pymysql/          # Bundled PyMySQL library
```

### Setup
1. Set up a MySQL database and create the required tables (`users`, `items`, `auctions`, `bids`, `sessions`).
2. Update the database credentials in each `.cgi` file (look for `YOUR_DB_HOST`, `YOUR_DB_USER`, `YOUR_DB_PASSWORD`, `YOUR_DB_NAME`).
3. Deploy the `public_html/` directory to a CGI-enabled web server.
