import sqlite3
from datetime import datetime, date

DB = "paper_trades.db"

def connect():
    return sqlite3.connect(DB, check_same_thread=False)

def init_db():
    with connect() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT, side TEXT, entry REAL, stop REAL, target REAL,
            quantity INTEGER, capital_required REAL, planned_risk REAL,
            status TEXT, entry_time TEXT, exit_price REAL, exit_time TEXT,
            pnl REAL
        )""")

def record_trade(plan):
    with connect() as con:
        con.execute("""INSERT INTO trades
        (symbol,side,entry,stop,target,quantity,capital_required,planned_risk,status,entry_time)
        VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (plan["symbol"],plan["side"],plan["entry"],plan["stop"],plan["target"],
         plan["quantity"],plan["capital_required"],plan["planned_risk"],"OPEN",datetime.now().isoformat(timespec="seconds")))

def get_open_trades():
    with connect() as con:
        rows = con.execute("SELECT id,symbol,side,entry,stop,target,quantity,capital_required,planned_risk,entry_time FROM trades WHERE status='OPEN' ORDER BY id DESC").fetchall()
    cols = ["id","symbol","side","entry","stop","target","quantity","capital_required","planned_risk","entry_time"]
    return [dict(zip(cols,r)) for r in rows]

def close_trade(trade_id, exit_price):
    with connect() as con:
        row = con.execute("SELECT side,entry,quantity FROM trades WHERE id=? AND status='OPEN'",(trade_id,)).fetchone()
        if not row: return
        side, entry, qty = row
        pnl = (exit_price-entry)*qty if side=="LONG" else (entry-exit_price)*qty
        con.execute("UPDATE trades SET status='CLOSED',exit_price=?,exit_time=?,pnl=? WHERE id=?",
                    (exit_price,datetime.now().isoformat(timespec="seconds"),round(pnl,2),trade_id))

def get_trades():
    with connect() as con:
        rows = con.execute("SELECT id,symbol,side,entry,stop,target,quantity,status,entry_time,exit_price,exit_time,pnl FROM trades ORDER BY id DESC").fetchall()
    cols = ["id","symbol","side","entry","stop","target","quantity","status","entry_time","exit_price","exit_time","pnl"]
    return [dict(zip(cols,r)) for r in rows]

def get_summary():
    today = date.today().isoformat()
    with connect() as con:
        today_count = con.execute("SELECT COUNT(*) FROM trades WHERE substr(entry_time,1,10)=?",(today,)).fetchone()[0]
        today_pnl = con.execute("SELECT COALESCE(SUM(pnl),0) FROM trades WHERE substr(exit_time,1,10)=?",(today,)).fetchone()[0]
        all_pnl = con.execute("SELECT COALESCE(SUM(pnl),0) FROM trades WHERE status='CLOSED'").fetchone()[0]
    return {"today_count":today_count,"today_pnl":float(today_pnl),"all_pnl":float(all_pnl)}
