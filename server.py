"""Academic e-commerce store: catalogue, session carts, stock and local demo orders."""
from pathlib import Path
import re
from common import *
ROOT=Path(__file__).resolve().parent
NAME='Campus Cart'
NAV=[('/','Shop'),('/cart','Cart'),('/orders','Orders')]
PRODUCTS=[
 ('Notebook set','Stationery','Set of three ruled A5 notebooks for everyday notes.',24900,25),
 ('Gel pen pack','Stationery','Six smooth black-ink pens for classes and exams.',12900,40),
 ('Desk organizer','Desk accessories','Compact tray with compartments for pens and small items.',34900,15),
 ('USB-C charging cable','Tech accessories','One-metre braided cable for compatible USB-C devices.',29900,25),
 ('Laptop sleeve','Tech accessories','Padded 14-inch sleeve with a zip closure.',69900,12),
 ('Reusable water bottle','Everyday essentials','750 ml reusable bottle with screw cap.',39900,20),
 ('Weekly planner','Stationery','Undated weekly planner with space for priorities.',19900,30),
 ('Mouse pad','Desk accessories','Soft desk mat with a non-slip base.',19900,18),
 ('Canvas tote bag','Everyday essentials','Lightweight reusable bag for books and daily essentials.',29900,15)]
def money(paise):return '₹'+f'{paise/100:,.2f}'
def initialize(path):
    with database(path) as db:
        db.executescript("""CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,name TEXT NOT NULL,category TEXT NOT NULL,description TEXT NOT NULL,price INTEGER NOT NULL CHECK(price>=0),stock INTEGER NOT NULL CHECK(stock>=0));
        CREATE TABLE IF NOT EXISTS carts(session TEXT NOT NULL,product_id INTEGER NOT NULL REFERENCES products(id),quantity INTEGER NOT NULL CHECK(quantity>0),PRIMARY KEY(session,product_id));
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,session TEXT NOT NULL,customer TEXT NOT NULL,email TEXT NOT NULL,address TEXT NOT NULL,created TEXT NOT NULL,total INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS order_items(id INTEGER PRIMARY KEY,order_id INTEGER NOT NULL REFERENCES orders(id),product_name TEXT NOT NULL,quantity INTEGER NOT NULL,unit_price INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);""")
        if not db.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone():
            db.executemany('INSERT INTO products(name,category,description,price,stock) VALUES(?,?,?,?,?)',PRODUCTS)
            db.execute("INSERT INTO settings VALUES('seeded','yes')")
def cart_rows(db,session):
    return db.execute('SELECT products.*,carts.quantity FROM carts JOIN products ON product_id=products.id WHERE session=? ORDER BY name',(session,)).fetchall()
def cart_count(db,session):
    return db.execute('SELECT coalesce(sum(quantity),0) FROM carts WHERE session=?',(session,)).fetchone()[0]
def set_cart(db,session,product_id,quantity,add=False):
    db.execute('BEGIN IMMEDIATE')
    product=db.execute('SELECT * FROM products WHERE id=?',(product_id,)).fetchone()
    if not product:raise ValidationError('Product not found.')
    if add:
        old=db.execute('SELECT quantity FROM carts WHERE session=? AND product_id=?',(session,product_id)).fetchone()
        quantity+=old['quantity'] if old else 0
    if quantity<0 or quantity>99:raise ValidationError('Quantity must be between 0 and 99.')
    if quantity>product['stock']:raise ValidationError(f"Only {product['stock']} units are in stock.")
    if quantity==0:db.execute('DELETE FROM carts WHERE session=? AND product_id=?',(session,product_id));return
    db.execute('INSERT INTO carts(session,product_id,quantity) VALUES(?,?,?) ON CONFLICT(session,product_id) DO UPDATE SET quantity=excluded.quantity',(session,product_id,quantity))
def checkout(db,session,name,email,address):
    db.execute('BEGIN IMMEDIATE')
    rows=cart_rows(db,session)
    if not rows:raise ValidationError('Your cart is empty.')
    total=sum(r['price']*r['quantity'] for r in rows)
    for r in rows:
        if r['quantity']>r['stock']:raise ValidationError(f"Insufficient stock for {r['name']}. Update your cart.")
    order=db.execute("INSERT INTO orders(session,customer,email,address,created,total) VALUES(?,?,?,?,datetime('now','localtime'),?)",(session,name,email,address,total)).lastrowid
    for r in rows:
        changed=db.execute('UPDATE products SET stock=stock-? WHERE id=? AND stock>=?',(r['quantity'],r['id'],r['quantity'])).rowcount
        if not changed:raise ValidationError('Stock changed. Review your cart and retry.')
        db.execute('INSERT INTO order_items(order_id,product_name,quantity,unit_price) VALUES(?,?,?,?)',(order,r['name'],r['quantity'],r['price']))
    db.execute('DELETE FROM carts WHERE session=?',(session,))
    return order
def render(req,db,title,description,body):
    extra=f'<a class="btn small secondary" href="/cart">Cart ({cart_count(db,req.session)})</a>'
    req.render(page(NAME,'Campus essentials store',NAV,req.path,title,description,body,req.query.get('message',''),req.query.get('error',''),extra))
def shop(req,db):
    q=req.query.get('q','')[:100];category=req.query.get('category','');cats=[r[0] for r in db.execute('SELECT DISTINCT category FROM products ORDER BY category')]
    needle='%'+q+'%';params=[needle,needle];sql='SELECT * FROM products WHERE (name LIKE ? OR description LIKE ?)'
    if category in cats:sql+=' AND category=?';params.append(category)
    sql+=' ORDER BY category,name';rows=db.execute(sql,params).fetchall()
    hero='<div class="hero"><h2>Everyday essentials for college.</h2><p>Browse stationery, desk accessories and useful tech items. This is a simulated storefront with a working inventory, shopping cart and order workflow.</p></div>'
    opts=''.join(f'<option value="{e(c)}" {"selected" if c==category else ""}>{e(c)}</option>' for c in cats)
    search=f'<form method="get" class="search-form"><input name="q" value="{e(q)}" placeholder="Search products"><select name="category"><option value="">All categories</option>{opts}</select><button class="btn secondary">Search</button><a class="btn secondary" href="/">Clear</a></form>'
    cards=[]
    for p in rows:
        available=badge(f"{p['stock']} in stock",'good') if p['stock'] else badge('Out of stock','bad')
        add=(f'<form method="post" action="/cart/add" class="qty"><input type="hidden" name="id" value="{p["id"]}"><input aria-label="Quantity for {e(p["name"])}" name="quantity" type="number" min="1" max="{min(p["stock"],99)}" value="1" required><button class="btn" type="submit">Add to cart</button></form>' if p['stock'] else '<button class="btn secondary" disabled>Out of stock</button>')
        cards.append(f'<article class="card product"><div class="product-top"><span class="category">{e(p["category"])}</span>{available}</div><h2>{e(p["name"])}</h2><div class="product-description">{e(p["description"])}</div><div class="product-price">{money(p["price"])}</div>{add}</article>')
    body=hero+search+('<div class="product-grid">'+''.join(cards)+'</div>' if cards else '<div class="card empty">No products found. Try another search.</div>')
    render(req,db,'Shop products','Browse and add items to your cart.',body)
def cart(req,db):
    rows=cart_rows(db,req.session);total=sum(r['price']*r['quantity'] for r in rows)
    if not rows:
        render(req,db,'Your cart','Review the products you have selected.',card('Your cart is empty','<div class="empty"><p>Browse the catalogue to add items.</p><a class="btn" href="/">Continue shopping</a></div>'));return
    lines=[]
    for r in rows:
        qty=f'<form class="actions" method="post" action="/cart/update"><input type="hidden" name="id" value="{r["id"]}"><input aria-label="Quantity" type="number" name="quantity" min="0" max="{min(r["stock"],99)}" value="{r["quantity"]}" style="width:76px" required><button class="btn small secondary">Update</button></form>'
        status='<small class="muted">Stock is lower now</small>' if r['quantity']>r['stock'] else ''
        lines.append((f'<strong>{e(r["name"])}</strong>{status}',money(r['price']),qty,money(r['price']*r['quantity']),inline_action('/cart/remove',r['id'],'Remove',class_='danger')))
    cart_card=card('Cart items',table(['Product','Price','Quantity','Subtotal',''],lines)+f'<div class="divider"></div><div class="actions"><strong>Order total:</strong> <span class="price-total">{money(total)}</span></div><p class="field-note">Delivery and payment are simulated. No actual purchase is made.</p>')
    fields=field('Customer name','name',extra='maxlength="100"')+field('Email','email','email',extra='maxlength="150"')+textarea('Demo delivery address','address',required_=True,maxlen=300)
    checkout_card=card('Checkout',form('/checkout',fields,'Place demo order','form-grid single'), 'Use fictional contact details for this demonstration.')
    render(req,db,'Your cart','Update quantities, remove items and submit a demo order.',f'<div class="grid2">{cart_card}{checkout_card}</div>')
def orders(req,db):
    records=db.execute('SELECT id,created,total,customer FROM orders WHERE session=? ORDER BY id DESC LIMIT 100',(req.session,)).fetchall()
    if not records:body=card('No orders yet','<p class="empty">Your completed demo orders will appear here.</p><a class="btn secondary" href="/">Browse products</a>')
    else:
        cards=[]
        for order in records:
            items=db.execute('SELECT * FROM order_items WHERE order_id=? ORDER BY id',(order['id'],)).fetchall()
            lines=[(e(i['product_name']),str(i['quantity']),money(i['unit_price']),money(i['quantity']*i['unit_price'])) for i in items]
            card_body=f'<div class="actions section">{badge("Demo order placed","good")}<span class="muted small">{e(order["created"])} · {e(order["customer"])}</span></div>'+table(['Product','Quantity','Unit price','Subtotal'],lines)+f'<p class="price-total">Total: {money(order["total"])}</p>'
            cards.append('<div class="section">'+card(f"Order #{order['id']:04d}",card_body)+'</div>')
        body=''.join(cards)
    render(req,db,'Order history','Review orders placed in this browser session.',body)
def route(req):
    if req.method=='GET':
        with database(req.db_path) as db:
            page_fn={'/':shop,'/cart':cart,'/orders':orders}.get(req.path)
            if page_fn: page_fn(req,db)
            else:req.respond('Not found.',404,'text/plain; charset=utf-8')
        return
    dest='/' if req.path=='/cart/add' else '/cart'
    try:
        with database(req.db_path) as db:
            if req.path=='/cart/add':set_cart(db,req.session,integer(req.data,'id','Product'),integer(req.data,'quantity','Quantity',1,99),True);message='Product added to your cart.'
            elif req.path=='/cart/update':set_cart(db,req.session,integer(req.data,'id','Product'),integer(req.data,'quantity','Quantity',0,99));message='Cart updated.'
            elif req.path=='/cart/remove':set_cart(db,req.session,integer(req.data,'id','Product'),0);message='Item removed.'
            elif req.path=='/checkout':
                name=required(req.data,'name','Name',100);email=required(req.data,'email','Email',150);address=required(req.data,'address','Delivery address',300)
                if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):raise ValidationError('Enter a valid email address.')
                order=checkout(db,req.session,name,email,address);dest='/orders';message=f'Demo order #{order:04d} placed. No payment has been collected.'
            else:req.respond('Not found.',404,'text/plain; charset=utf-8');return
        req.redirect(dest,message)
    except ValidationError as error:req.redirect(dest,error=str(error))
if __name__=='__main__':run(ROOT,route,initialize,8002,'store.db','E-Commerce Storefront')
