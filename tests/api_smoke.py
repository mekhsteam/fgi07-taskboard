# -*- coding: utf-8 -*-
"""Автономная дымовая проверка MVP (только стандартная библиотека Python).

Запускает server.py на свободном порту с временной базой, проверяет:
  - /api/health, /api/config, /api/me без сессии;
  - вход под первым демо-аккаунтом (полные права) и загрузку /api/bootstrap;
  - запрет API без сессии (401) и запрет управления пользователями для
    ограниченной роли (403);
  - отдачу главной страницы.

Запуск из корня проекта:  python tests/api_smoke.py
"""
import http.cookiejar
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


class Client:
    def __init__(self, base):
        self.base = base
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def req(self, method, path, body=None):
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        r = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with self.opener.open(r, timeout=10) as resp:
                raw = resp.read().decode('utf-8', 'replace')
                try:
                    return resp.status, json.loads(raw)
                except Exception:
                    return resp.status, raw
        except urllib.error.HTTPError as e:
            raw = e.read().decode('utf-8', 'replace')
            try:
                return e.code, json.loads(raw)
            except Exception:
                return e.code, raw


def main():
    port = free_port()
    base = 'http://127.0.0.1:%d' % port
    tmp = tempfile.mkdtemp(prefix='tracker-smoke-')
    env = dict(os.environ)
    env.update({'PORT': str(port), 'HOST': '127.0.0.1', 'DB_PATH': os.path.join(tmp, 'app.db'),
                'RESET_DB': '1', 'PYTHONUTF8': '1'})
    proc = subprocess.Popen([sys.executable, 'server.py'], cwd=str(ROOT), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    checks = []

    def check(name, ok, detail=''):
        checks.append((name, bool(ok), detail))
        print('[%s] %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else ' :: ' + str(detail)[:200]))

    try:
        ready = False
        for _ in range(60):
            try:
                with urllib.request.urlopen(base + '/api/health', timeout=1) as r:
                    if r.status == 200:
                        ready = True
                        break
            except Exception:
                time.sleep(0.2)
        check('server starts', ready)
        if not ready:
            return 1

        c = Client(base)
        st, cfg = c.req('GET', '/api/config')
        check('GET /api/config', st == 200 and isinstance(cfg, dict) and cfg.get('brand', {}).get('title'), st)
        accounts = cfg.get('demo_accounts', [])
        check('demo accounts >= 2', len(accounts) >= 2, len(accounts))

        st, me = c.req('GET', '/api/me')
        check('GET /api/me without session', st == 200 and me.get('user') is None, (st, me))
        st, _ = c.req('GET', '/api/bootstrap')
        check('GET /api/bootstrap without session -> 401', st == 401, st)

        st, html = c.req('GET', '/')
        check('GET / serves SPA', st == 200 and '<div id="app"' in html and '/static/app.js' in html, st)

        admin = accounts[0]
        st, res = c.req('POST', '/api/login', {'email': admin['email'], 'password': admin['password']})
        check('login as %s' % admin['role'], st == 200 and res.get('user', {}).get('role') == admin['role'], (st, res))
        st, boot = c.req('GET', '/api/bootstrap')
        need = ['config', 'user', 'users', 'items', 'catalog', 'notifications', 'moves', 'settings']
        check('GET /api/bootstrap', st == 200 and all(k in boot for k in need), st)
        st, exp = c.req('GET', '/api/export.csv')
        check('GET /api/export.csv', st == 200 and isinstance(exp, str) and len(exp) > 50, st)

        c.req('POST', '/api/logout')
        limited = accounts[-1]
        st, res = c.req('POST', '/api/login', {'email': limited['email'], 'password': limited['password']})
        check('login as %s' % limited['role'], st == 200, (st, res))
        st, _ = c.req('POST', '/api/users', {'name': 'Smoke Test', 'email': 'smoke@example.test', 'role': limited['role']})
        check('limited role cannot manage users -> 403', st == 403, st)
        st, me = c.req('GET', '/api/me')
        check('session persists', st == 200 and me.get('user', {}).get('role') == limited['role'], (st, me))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

    failed = [x for x in checks if not x[1]]
    print('----- TOTAL: %d, PASS: %d, FAIL: %d -----' % (len(checks), len(checks) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
