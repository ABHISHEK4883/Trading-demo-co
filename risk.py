def build_trade_plan(symbol, side, entry, capital, risk_rupees):
    # Version 1 uses a fixed 1% price stop for demonstration; validate against chart structure manually.
    stop_pct = 0.01
    stop = entry * (1 - stop_pct) if side == "LONG" else entry * (1 + stop_pct)
    target = entry * (1 + 2*stop_pct) if side == "LONG" else entry * (1 - 2*stop_pct)
    per_share_risk = abs(entry-stop)
    qty_by_risk = int(risk_rupees // per_share_risk) if per_share_risk else 0
    qty_by_capital = int(capital // entry)
    quantity = max(0, min(qty_by_risk, qty_by_capital))
    return {
        "symbol": symbol, "side": side, "entry": round(entry,2),
        "stop": round(stop,2), "target": round(target,2),
        "quantity": quantity, "capital_required": round(quantity*entry,2),
        "planned_risk": round(quantity*per_share_risk,2), "rr": 2.0
    }

def validate_plan(plan, capital, daily_loss_limit, daily_pnl, open_count, max_positions):
    if plan["quantity"] < 1:
        return False, "Quantity is zero. Price may be too high for your capital/risk limit."
    if plan["capital_required"] > capital:
        return False, "Required capital exceeds your configured capital."
    if open_count >= max_positions:
        return False, "Maximum open positions reached."
    if daily_pnl <= -abs(daily_loss_limit):
        return False, "Daily loss limit reached. New trades are disabled."
    return True, "OK"
