# Stars, Strings & Cards

My own readings shop. Pendulum yes or no readings, tarot card readings,
and in-depth astrology charts. Pick a reading, tell me what you want to
know, pay, and I send your reading back to you.

Readings are spiritual guidance and for entertainment. They are not
guaranteed predictions.

**Built by Melanie Kennon.**

## Packages and prices

Pendulum (yes or no questions):
- 1 question — $5
- 3 questions — $12
- 5 questions — $18
- Each extra question — $4

Tarot:
- Single card — $10
- 3-card spread — $25
- Full spread (Celtic Cross) — $45

Astrology:
- Natal chart — $35
- In-depth chart + Word document + chart image — $60
- Compatibility chart (two people) — $50
- Year-ahead chart (solar return) — $45
- Love & relationships chart — $40
- Career & life purpose chart — $40
- Saturn return chart — $45

Extra:
- Detailed Word document report — $10 (add it to any reading)

## How to run it

1. Open the folder in PyCharm.
2. In the Terminal, run: pip install -r requirements.txt
3. Then run: python3 app.py
4. Open http://127.0.0.1:5000 in your browser.

## Logins

Only Melanie can log in as admin:

- Admin: admin@starsstringsandcards.com. The password is set in Render,
  in the service settings under Environment, as ADMIN_PASSWORD. It is
  not written anywhere in this repo. Change it there any time and
  redeploy, and the new password works right away.
- SECRET_KEY is set in Render the same way. It signs the login sessions,
  so changing it logs everyone out.

Clients sign up with their own email and password. There is no demo
login on the live site.

To run it on your own computer with the demo logins for testing, set
ALLOW_DEMO_LOGINS=1 and ADMIN_PASSWORD=admin123 before you start it.

The admin can see all orders, mark them paid or complete, and download
a Word document for each order to write the reading in. Reviews start
empty. Clients can leave a review, and it only shows on the site once
Melanie approves it.

## How Stripe payments work

Stripe is free to set up. They take a small cut of each payment, and
the rest goes to your bank.

The shop is already connected to Stripe. The Payment Link is saved in
config.py on the line that says STRIPE_PAYMENT_LINK. The Pay button on
each order sends buyers straight to Stripe to pay you.

The link lets the buyer type in their own amount, because every
reading costs something different. The amount starts at $5.00, and the
pay page tells the buyer to change it to their exact order total
before they pay. The lowest they can pay is $5.00 and the most is
$200.00.

To change the link later, paste a new Payment Link between the quotes
on the STRIPE_PAYMENT_LINK line in config.py, save the file, and
restart the app with python3 app.py.

Money from Stripe goes to the bank account you add in the Stripe
dashboard, under Payouts. Until you add one, the money sits in your
Stripe balance.

## The name

The name is in one place: config.py, on the line that says
BRAND_NAME = "Stars, Strings & Cards". Change it there and it
changes everywhere in the app.

## Keeping orders forever (Turso)

On Render's free plan the local database file can be wiped when the
site restarts, so the live shop should use a Turso database instead.
The code already does this by itself when two settings are present;
with them missing it uses the local file, which is what you want on
your own computer.

One time, in your own accounts (never paste these values into a chat
or a file in this repo):

1. At turso.tech, create a database named `stars-strings-and-cards`.
2. On that database, create a token (Read & Write, never expires).
3. In Render, open the `stars-strings-and-cards` service, then
   Environment, and add four values:
   - `TURSO_DATABASE_URL` — the database URL from Turso
   - `TURSO_AUTH_TOKEN` — the token you just made
   - `ADMIN_PASSWORD` — your admin password, picked by you
   - `SECRET_KEY` — a long random key (on your Mac, Terminal:
     `openssl rand -hex 32`, copy the line it prints)
4. Save and let Render redeploy. The tables make themselves on the
   first visit, and accounts, orders, and reviews then stay saved
   through restarts and redeploys.

Note: Stripe's payment link lets the buyer type their own amount and
does not tell the shop when they pay, so marking an order paid in
Admin is still done by hand after checking Stripe.
