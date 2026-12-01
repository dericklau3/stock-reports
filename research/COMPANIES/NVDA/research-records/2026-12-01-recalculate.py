"""复算近期实际业绩与同期市场定价情景；不预测未来财务。"""
import json
from decimal import Decimal as D
from pathlib import Path

root = Path(__file__).resolve().parent
data = json.loads((root / '2026-12-01-valuation-input.json').read_text(), parse_float=D)
q1, q2, q3 = data['quarterly']
shares = data['share_proxy']
net_cash = data['cash'] + data['marketable_debt_securities'] - data['debt']
bridge = data['ttm_bridge']
ttm = {k: bridge['fy2026'][k] - bridge['fy2026_nine_months'][k]
       + bridge['fy2027_nine_months'][k] for k in bridge['fy2026']}
observations = []
for item in data['market_observations']:
    ev = item['price'] * item['shares'] - item['net_cash']
    observations.append({**item, 'equity_value': item['price'] * item['shares'],
                         'ev': ev, 'ev_ebit': ev / item['ttm_ebit']})
latest_multiple = observations[-1]['ev_ebit']
earlier_multiple = observations[1]['ev_ebit']
fcf_multiple = observations[-1]['equity_value'] / ttm['fcf']

def ev_price(ebit, multiple):
    return (ebit * 4 * multiple + net_cash) / shares

scenarios = {
    'bear': [q2['fcf'] * 4 * fcf_multiple / shares, ev_price(q1['ebit'], latest_multiple)],
    'base': [ev_price(q2['ebit'], latest_multiple), ev_price(q3['ebit'], latest_multiple)],
    'bull': [ev_price(q3['ebit'], latest_multiple), ev_price(q3['ebit'], earlier_multiple)],
}
for quarter in data['quarterly']:
    assert quarter['ocf'] - quarter['capex'] - quarter['equipment_principal'] == quarter['fcf']
    assert quarter['gross_profit'] <= quarter['revenue']
assert net_cash == D('21.141')
assert ttm['ebit'] == D('239.090') and ttm['fcf'] == D('148.572')
assert max(scenarios['bear']) <= min(scenarios['base'])
assert max(scenarios['base']) <= min(scenarios['bull'])
for values in scenarios.values():
    assert 0 < values[0] <= values[1]
output = {
    'net_cash': net_cash, 'economic_shares_proxy': shares, 'ttm': ttm,
    'observations': observations, 'latest_price_fcf': fcf_multiple,
    'current_ev_ebit': (data['reference_price'] * shares - net_cash) / ttm['ebit'],
    'current_fcf_yield_pct': ttm['fcf'] / (data['reference_price'] * shares) * 100,
    'scenarios': {k: {'prices': v, 'price_gaps_pct': [(p / data['reference_price'] - 1) * 100 for p in v]}
                  for k, v in scenarios.items()},
    'formula': 'EV endpoints=(quarter EBIT*4*observed EV/TTM EBIT+net cash)/share proxy; bear low=Q2 FCF*4*observed P/TTM FCF/share proxy',
    'status': 'conditional_market_relative_only; intrinsic_value_unverified; Q3_10Q_and_current_actual_shares_pending',
}
def serial(value):
    if isinstance(value, D):
        return float(value)
    raise TypeError(type(value))
text = json.dumps(output, ensure_ascii=False, indent=2, default=serial) + '\n'
(root / '2026-12-01-valuation-output.json').write_text(text)
print(text)
