"""Smart waste management demo server. Run with: python app.py"""
import json
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('WASTE_DB', ROOT / 'waste.db'))


def connect():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db


def init_db():
    with connect() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS bins (id INTEGER PRIMARY KEY, name TEXT NOT NULL, location TEXT NOT NULL, fill INTEGER NOT NULL CHECK(fill BETWEEN 0 AND 100), status TEXT NOT NULL DEFAULT 'active');
        CREATE TABLE IF NOT EXISTS routes (id INTEGER PRIMARY KEY, driver TEXT NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, status TEXT NOT NULL DEFAULT 'assigned');
        CREATE TABLE IF NOT EXISTS stops (route_id INTEGER NOT NULL REFERENCES routes(id), bin_id INTEGER NOT NULL REFERENCES bins(id), position INTEGER NOT NULL, collected INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(route_id, bin_id));
        ''')


def get_data():
    with connect() as db:
        bins = [dict(x) for x in db.execute('SELECT * FROM bins ORDER BY id')]
        routes = [dict(x) for x in db.execute('SELECT * FROM routes ORDER BY id DESC')]
        for route in routes:
            route['stops'] = [dict(x) for x in db.execute('SELECT stops.bin_id, stops.collected, bins.name, bins.location FROM stops JOIN bins ON bins.id=stops.bin_id WHERE route_id=? ORDER BY position', (route['id'],))]
    return {'bins': bins, 'routes': routes}


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, data, kind='application/json'):
        body = json.dumps(data).encode() if kind == 'application/json' else data
        self.send_response(status)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/api/data':
            return self.respond(200, get_data())
        files = {'/': ('index.html', 'text/html'), '/app.js': ('app.js', 'text/javascript'), '/style.css': ('style.css', 'text/css')}
        if path in files:
            filename, mime = files[path]
            return self.respond(200, (ROOT / 'static' / filename).read_bytes(), mime)
        self.respond(404, {'error': 'Not found'})

    def do_POST(self):
        try:
            size = int(self.headers.get('Content-Length', 0))
            if size < 1 or size > 16384: raise ValueError('Invalid request size')
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict): raise ValueError('Expected an object')
            with connect() as db:
                if self.path == '/api/bins':
                    name, location = str(data.get('name', '')).strip(), str(data.get('location', '')).strip()
                    fill = data.get('fill')
                    if not name or not location or len(name)>100 or len(location)>200 or type(fill) is not int or not 0 <= fill <= 100: raise ValueError('Provide a name, location and fill level from 0 to 100')
                    db.execute('INSERT INTO bins(name,location,fill) VALUES(?,?,?)', (name,location,fill))
                elif self.path == '/api/fill':
                    fill, bin_id = data.get('fill'), data.get('id')
                    if type(fill) is not int or not 0 <= fill <= 100 or type(bin_id) is not int: raise ValueError('Invalid bin or fill level')
                    if not db.execute('UPDATE bins SET fill=? WHERE id=?', (fill,bin_id)).rowcount: raise ValueError('Bin not found')
                elif self.path == '/api/routes':
                    driver, ids = str(data.get('driver','')).strip(), data.get('bin_ids')
                    if not driver or len(driver)>100 or not isinstance(ids,list) or not ids or len(ids)>100 or any(type(i) is not int for i in ids) or len(ids)!=len(set(ids)): raise ValueError('Provide a driver and select bins')
                    for bin_id in ids:
                        if not db.execute('SELECT 1 FROM bins WHERE id=?', (bin_id,)).fetchone(): raise ValueError('Bin not found')
                    route_id = db.execute('INSERT INTO routes(driver) VALUES(?)', (driver,)).lastrowid
                    db.executemany('INSERT INTO stops(route_id,bin_id,position) VALUES(?,?,?)', [(route_id, i, n) for n,i in enumerate(ids)])
                elif self.path == '/api/collect':
                    route_id, bin_id = data.get('route_id'), data.get('bin_id')
                    if type(route_id) is not int or type(bin_id) is not int: raise ValueError('Invalid stop')
                    if not db.execute('UPDATE stops SET collected=1 WHERE route_id=? AND bin_id=? AND collected=0', (route_id,bin_id)).rowcount: raise ValueError('Stop not found or already collected')
                    db.execute('UPDATE bins SET fill=0 WHERE id=?', (bin_id,))
                    if not db.execute('SELECT 1 FROM stops WHERE route_id=? AND collected=0', (route_id,)).fetchone(): db.execute("UPDATE routes SET status='completed' WHERE id=?", (route_id,))
                else: return self.respond(404, {'error':'Not found'})
            self.respond(200, {'ok':True})
        except (ValueError, TypeError, json.JSONDecodeError) as e:
            self.respond(400, {'error': str(e)})


if __name__ == '__main__':
    init_db()
    print('Open http://127.0.0.1:8000', flush=True)
    ThreadingHTTPServer(('127.0.0.1', 8000), Handler).serve_forever()
