"""Хранилище SQLite. Один файл БД; в проде — шифрованный диск/сервер в РК (проверить требования закона о ПДн)."""
import os
import secrets
import sqlite3
import threading
from datetime import datetime

DB = os.environ.get("TAMERU_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "tameru.sqlite3"))

SCHEMA = """
create table if not exists users(id text primary key, name text, payday integer, income integer, created text);
create table if not exists tx(id integer primary key, user text, ts text, amount integer, kind text, category text, note text);
create table if not exists inst(id integer primary key, user text, name text, monthly integer, total integer, paid integer, day integer, active integer default 1);
create table if not exists bills(id integer primary key, user text, name text, amount integer, day integer, active integer default 1);
create table if not exists goals(id integer primary key, user text, name text, target integer, saved integer default 0, deadline text);
create table if not exists sent(user text, key text, primary key(user, key));
create table if not exists log(id integer primary key, user text, ts text, dir text, text text);
create table if not exists deposits(id integer primary key, user text, name text, amount integer, rate real, opened text);
create table if not exists hits(id integer primary key, ts text, day text, vid text, kind text, path text, src text, dev text, owner integer default 0);
create table if not exists visits(id integer primary key, ts text, kind text, source text, medium text, campaign text);
create table if not exists payreq(id integer primary key, ts text, user text, plan text, status text default 'wait');
create table if not exists tokens(token text primary key, user text, kind text, created text);
create table if not exists members(id integer primary key, user text, name text, relation text, income integer, payday integer);
create table if not exists cashback(id integer primary key, user text, bank text, category text, pct real, month text);
create table if not exists referrals(user text, friend text primary key, created text, rewarded integer default 0);
create table if not exists inbox(id integer primary key, user text, ts text, kind text, payload text, read integer default 0);
create table if not exists debts(id integer primary key, user text, person text, dir text, amount integer, left_ integer, due text, created text, closed integer default 0);
"""

# миграции: (таблица, колонка)
MIGRATIONS = [("users", "lang text"), ("users", "profile text"), ("users", "household text"),
              ("tx", "member text"), ("bills", "kind text default 'bill'"),
              ("goals", "family integer default 0"), ("tx", "card text"),
              ("users", "ref_code text"), ("users", "prefs text"), ("users", "phone text"), ("users", "plus_until text"), ("users", "plan text"), ("users", "paid_count integer default 0"), ("payreq", "receipt text"), ("payreq", "note text")]


class Store:
    def __init__(self, path=DB):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.lock = threading.RLock()  # соединение одно на все потоки сервера: запросы идут по очереди
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        for table, col in MIGRATIONS:  # язык (ru/kk), аватар (JSON), общий бюджет, чья трата, подписки
            try:
                self.db.execute(f"alter table {table} add column {col}")
            except sqlite3.OperationalError:
                pass

    def wipe(self, uid):
        """Удалить данные человека по его просьбе. Возвращает True, если удалён и бюджет целиком;
        False — если бюджет общий (семья или привязанный аккаунт сайта) и в нём остались другие."""
        u = self.q("select household from users where id=?", uid)
        hid = (u[0]["household"] if u else None) or uid
        others = [r["id"] for r in self.q("select id from users where household=? or id=?", hid, hid) if r["id"] != uid]
        own = ("sent", "log", "tokens", "inbox")
        budget = ("tx", "inst", "bills", "goals", "members", "cashback", "debts", "deposits")
        with self.lock, self.db:
            for t in own + (() if others else budget):
                self.db.execute(f"delete from {t} where user=?", (uid,))
            self.db.execute("delete from referrals where user=? or friend=?", (uid, uid))
            self.db.execute("delete from users where id=?", (uid,))
        return not others

    def q(self, sql, *args):
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, args).fetchall()]

    def x(self, sql, *args):
        with self.lock, self.db:  # commit сам; при ошибке — откат
            return self.db.execute(sql, args).lastrowid

    def user(self, uid, name=None):
        r = self.q("select * from users where id=?", uid)
        if r:
            return r[0]
        self.x("insert into users(id,name,created) values(?,?,?)", uid, name, datetime.now().isoformat())
        return self.q("select * from users where id=?", uid)[0]

    def set_user(self, uid, **kw):
        for k, v in kw.items():
            self.x(f"update users set {k}=? where id=?", v, uid)

    def add_tx(self, uid, ts, amount, kind, category, note, member=None, card=None):
        return self.x("insert into tx(user,ts,amount,kind,category,note,member,card) values(?,?,?,?,?,?,?,?)",
                      uid, ts.isoformat(), amount, kind, category, note, member, card)

    def tx_between(self, uid, a, b, kind=None):
        sql = "select * from tx where user=? and ts>=? and ts<?"
        args = [uid, a.isoformat(), b.isoformat()]
        if kind:
            sql += " and kind=?"
            args.append(kind)
        return self.q(sql + " order by ts", *args)

    def last_tx(self, uid):
        r = self.q("select * from tx where user=? order by id desc limit 1", uid)
        return r[0] if r else None

    def del_tx(self, tid):
        self.x("delete from tx where id=?", tid)

    def once(self, uid, key):
        """True, если напоминание с этим ключом ещё не отправляли (и помечает отправленным)."""
        if self.q("select 1 from sent where user=? and key=?", uid, key):
            return False
        self.x("insert into sent(user,key) values(?,?)", uid, key)
        return True

    def visit(self, kind, qs):
        """Переход по ссылке с utm-метками (только метки и время — без IP и личных данных)."""
        g = lambda k: (qs.get(k) or "")[:40]
        if g("utm_source"):
            self.x("insert into visits(ts,kind,source,medium,campaign) values(?,?,?,?,?)",
                   datetime.now().isoformat(), kind, g("utm_source"), g("utm_medium"), g("utm_campaign"))

    def log(self, uid, direction, text):
        self.x("insert into log(user,ts,dir,text) values(?,?,?,?)", uid, datetime.now().isoformat(), direction, text)

    # ---------- личные ключи: вход в приложение по ссылке из WhatsApp ("app") и запись оплат Apple Pay ("pay")
    def new_token(self, uid, kind):
        if kind == "pay":  # ключ Apple Pay у пользователя один: новый заменяет старый
            self.x("delete from tokens where user=? and kind='pay'", uid)
        token = secrets.token_urlsafe(24)
        self.x("insert into tokens(token,user,kind,created) values(?,?,?,?)", token, uid, kind, datetime.now().isoformat())
        return token

    def token_user(self, token, kind):
        if not token:
            return None
        r = self.q("select user from tokens where token=? and kind=?", token, kind)
        return r[0]["user"] if r else None
