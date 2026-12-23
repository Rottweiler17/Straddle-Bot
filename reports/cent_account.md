# Cent account

On a cent account 0.01 lots trades 1/100 of the gold it does on a standard account, and the balance is shown in cents. The numbers on screen are the same; the money is 100 times smaller. It does not change the strategy's odds.

Simulated weeks on real ticks: 0.01 lots, limits of 100 and 150 cents, no commission, $0.05/oz slippage. Cent accounts often have wider spreads, so several are tested. Runs overlap, so small differences are noise.

## Effect of the spread

| added spread $/oz | typical spread $/oz | runs | mean week (cents) | median week (cents) | winning weeks % | largest drop (cents) |
|---|---|---|---|---|---|---|
| 0 | 0.11 | 22 | -77.53 | -71.87 | 27.27 | 430.03 |
| 0.1 | 0.21 | 22 | -79.2 | -83.23 | 13.64 | 271.99 |
| 0.2 | 0.31 | 22 | -10.6 | -3.86 | 45.45 | 319.26 |
| 0.3 | 0.41 | 22 | 32.18 | 16.02 | 59.09 | 305.68 |

## Size of the drop against the deposit

Uses the largest drop in any run above. Losses over several weeks can add up to more.

| real deposit | balance shown | same risk as a dollar account of | largest simulated one-week drop | share of deposit % |
|---|---|---|---|---|
| $25 | 2,500 cents | $2,500 | $4.30 | 17.2 |
| $50 | 5,000 cents | $5,000 | $4.30 | 8.6 |
| $100 | 10,000 cents | $10,000 | $4.30 | 4.3 |
| $250 | 25,000 cents | $25,000 | $4.30 | 1.7 |
