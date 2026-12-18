import unittest, tempfile, threading, http.cookiejar, urllib.request, urllib.error
from pathlib import Path
from urllib.parse import urlencode
import server
from common import database,today,ValidationError
from datetime import date,timedelta

class HttpTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'test.db'
        self.httpd=server.create_server(server.ROOT,server.route,server.initialize,0,self.path)
        self.thread=threading.Thread(target=self.httpd.serve_forever,daemon=True);self.thread.start()
        self.url='http://127.0.0.1:'+str(self.httpd.server_port)
        self.client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def tearDown(self):
        self.httpd.shutdown();self.httpd.server_close();self.thread.join();self.tmp.cleanup()
    def get(self,path='/',client=None):
        with (client or self.client).open(self.url+path) as response:
            self.assertEqual(response.status,200);return response.read().decode()
    def post(self,path,data,client=None):
        req=urllib.request.Request(self.url+path,data=urlencode(data).encode(),headers={'Content-Type':'application/x-www-form-urlencoded'})
        with (client or self.client).open(req) as response:
            self.assertEqual(response.status,200);return response.read().decode()

class StoreTests(HttpTest):
    def test_catalogue_and_search(self):
        self.assertIn('Notebook set',self.get())
        self.assertNotIn('Laptop sleeve',self.get('/?category=Stationery'))
        self.assertIn('USB-C charging cable',self.get('/?q=charging'))
        self.assertIn('No products found',self.get('/?q=nothingxxx'))
    def test_cart_update_remove(self):
        self.assertIn('Product added',self.post('/cart/add',{'id':1,'quantity':2}))
        self.assertIn('Notebook set',self.get('/cart'))
        self.assertIn('₹498.00',self.get('/cart'))
        self.assertIn('Cart updated',self.post('/cart/update',{'id':1,'quantity':3}))
        self.assertIn('₹747.00',self.get('/cart'))
        self.assertIn('Item removed',self.post('/cart/remove',{'id':1}))
        self.assertIn('cart is empty',self.get('/cart'))
    def test_checkout_persists_and_reduces_stock(self):
        self.post('/cart/add',{'id':1,'quantity':2});self.post('/cart/add',{'id':2,'quantity':1})
        self.assertIn('No payment has been collected.',self.post('/checkout',{'name':'Demo Person','email':'demo@example.test','address':'Fictional address'}))
        content=self.get('/orders');self.assertIn('Notebook set',content);self.assertIn('₹627.00',content)
        self.assertIn('cart is empty',self.get('/cart'))
        with database(self.path) as db:
            self.assertEqual(db.execute('SELECT stock FROM products WHERE id=1').fetchone()[0],23)
            self.assertEqual(db.execute('SELECT total FROM orders').fetchone()[0],62700)
            self.assertEqual(db.execute('SELECT count(*) FROM order_items').fetchone()[0],2)
    def test_validation(self):
        self.assertIn('Only 25 units',self.post('/cart/add',{'id':1,'quantity':26}))
        self.assertIn('Quantity must',self.post('/cart/add',{'id':1,'quantity':-1}))
        self.assertIn('cart is empty',self.post('/checkout',{'name':'Demo','email':'demo@example.test','address':'Fictional'}))
    def test_cart_isolation(self):
        self.post('/cart/add',{'id':1,'quantity':1})
        other=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.assertIn('cart is empty',self.get('/cart',other));self.assertIn('Notebook set',self.get('/cart'))
    def test_browser_origin_policy(self):
        # Browsers send their origin for normal same-origin navigation form POSTs
        # with Referrer-Policy: same-origin; the old no-referrer header sent null.
        with self.client.open(self.url+'/') as response:
            self.assertEqual(response.headers.get('Referrer-Policy'),'same-origin')
            self.assertIn('portfolio_session_'+str(self.httpd.server_port)+'=',response.headers.get('Set-Cookie',''))
        for asset,ctype in [('/static/style.css','text/css'),('/static/app.js','application/javascript')]:
            with self.client.open(self.url+asset) as response:
                self.assertEqual(response.headers.get_content_type(),ctype)
        body=urlencode({'id':1,'quantity':1}).encode()
        for origin,site in [('null','same-origin'),('https://example.invalid','cross-site'),(self.url,'same-site')]:
            request=urllib.request.Request(self.url+'/cart/add',data=body,headers={'Content-Type':'application/x-www-form-urlencoded','Origin':origin,'Sec-Fetch-Site':site})
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.client.open(request)
            self.assertEqual(error.exception.code,403)
        request=urllib.request.Request(self.url+'/cart/add',data=body,headers={'Content-Type':'application/x-www-form-urlencoded','Origin':self.url,'Sec-Fetch-Site':'same-origin'})
        with self.client.open(request) as response:
            self.assertEqual(response.status,200)
            self.assertIn('Product added',response.read().decode())
    def test_existing_cart_cookie_migration(self):
        legacy='oldPortfolioSessionToken1234567890'
        with database(self.path) as db:
            server.set_cart(db,legacy,1,2)
        req=urllib.request.Request(self.url+'/cart',headers={'Cookie':'portfolio_session='+legacy})
        with urllib.request.urlopen(req) as response:
            self.assertIn('Notebook set',response.read().decode())
            self.assertIn('portfolio_session_'+str(self.httpd.server_port)+'='+legacy,response.headers.get('Set-Cookie',''))
        # Other localhost apps use a different port-specific cookie name.
        with self.client.open(self.url+'/cart') as response:
            self.assertIn('cart is empty',response.read().decode())
if __name__=='__main__':unittest.main()
