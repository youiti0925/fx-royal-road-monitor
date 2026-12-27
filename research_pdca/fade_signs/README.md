# fade_signs: signs that a move has lost force. 実験 (EXPERIMENT), study_gate not passed, nothing owner-approved
USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Year 2 = from 2023-02-01. Rules: PREREG.md. Run (code/): python -B pics.py, then tally.py.
**Sees:** bar OHLC, ATR, small (1.5 ATR) and major (3 ATR) highs/lows, 0.50 round prices, SMA20, MACD, the dow_ride level. **Does not see:** slanted lines, chart patterns, ranges, higher frames, RSI, volume, news, time, swap.
Pictures: docs/research/round116/ (h1_wave, h1_box, h4_01, h4_04, h4_05). Numbers: tables/part1.csv, part1_rides.csv, part3.csv (per sign), part4.csv (exits).
Rides: H1 164 (about 1.6/week; target for small waves: several a day), H4 36 (about 0.35/week; target: 1).

## Results in short
- Given back (best open profit minus realised): H1 11,175 / 8,773 pips (year 1 / 2), H4 5,028 / 4,141.
- No sign predicts a drop better than any in-profit bar (0 of 28 cells p < 0.05).
- No exit beats X0 in all four cells. H1 both years better: X1, X4, X5 (full and half). H4: every exit is below X0 in both years.

## Exits (rides, wins-losses, win rate, pips, yen at 10,000 units, avg win / loss, given back)
- X0 H1 Y1: 81, 25W 56L, 30.9%, -1,321 pips, -132,120 yen, avg 124.9 / -79.4, given back 11,175
- X0 H1 Y2: 83, 26W 57L, 31.3%, -254 pips, -25,410 yen, avg 117.2 / -57.9, given back 8,773
- X0 H4 Y1: 16, 6W 10L, 37.5%, +767 pips, +76,680 yen, avg 440.8 / -187.8, given back 5,028
- X0 H4 Y2: 20, 7W 13L, 35.0%, +317 pips, +31,740 yen, avg 271.8 / -121.9, given back 4,141
- X1-full H1 Y1: 81, 35W 46L, 43.2%, -1,263 pips, -126,350 yen, avg 75.0 / -84.5, given back 8,269
- X1-full H1 Y2: 83, 42W 41L, 50.6%, +696 pips, +69,600 yen, avg 83.4 / -68.4, given back 6,711
- X1-full H4 Y1: 16, 7W 9L, 43.8%, +166 pips, +16,630 yen, avg 283.7 / -202.2, given back 4,313
- X1-full H4 Y2: 20, 9W 11L, 45.0%, -58 pips, -5,800 yen, avg 152.8 / -130.3, given back 3,454
- X1-half H1 Y1: 81, 30W 51L, 37.0%, -1,292 pips, -129,235 yen, avg 91.7 / -79.3, given back 9,722
- X1-half H1 Y2: 83, 32W 51L, 38.6%, +221 pips, +22,095 yen, avg 99.2 / -57.9, given back 7,742
- X1-half H4 Y1: 16, 6W 10L, 37.5%, +467 pips, +46,655 yen, avg 383.9 / -183.7, given back 4,671
- X1-half H4 Y2: 20, 9W 11L, 45.0%, +130 pips, +12,970 yen, avg 173.6 / -130.3, given back 3,797
- X2-full H1 Y1: 81, 44W 37L, 54.3%, -775 pips, -77,500 yen, avg 54.2 / -85.4, given back 6,608
- X2-full H1 Y2: 83, 46W 37L, 55.4%, -270 pips, -27,030 yen, avg 52.9 / -73.1, given back 5,799
- X2-full H4 Y1: 16, 9W 7L, 56.2%, +39 pips, +3,910 yen, avg 172.1 / -215.6, given back 3,246
- X2-full H4 Y2: 20, 10W 10L, 50.0%, +3 pips, +330 yen, avg 143.5 / -143.2, given back 2,902
- X2-half H1 Y1: 81, 31W 50L, 38.3%, -1,048 pips, -104,810 yen, avg 81.0 / -71.2, given back 8,891
- X2-half H1 Y2: 83, 32W 51L, 38.6%, -262 pips, -26,220 yen, avg 81.3 / -56.1, given back 7,286
- X2-half H4 Y1: 16, 6W 10L, 37.5%, +403 pips, +40,295 yen, avg 338.8 / -163.0, given back 4,137
- X2-half H4 Y2: 20, 10W 10L, 50.0%, +160 pips, +16,035 yen, avg 159.2 / -143.2, given back 3,521
- X3-full H1 Y1: 81, 41W 40L, 50.6%, -1,145 pips, -114,510 yen, avg 53.6 / -83.6, given back 6,434
- X3-full H1 Y2: 83, 41W 42L, 49.4%, -593 pips, -59,280 yen, avg 52.4 / -65.3, given back 5,254
- X3-full H4 Y1: 16, 8W 8L, 50.0%, -20 pips, -2,000 yen, avg 183.9 / -186.4, given back 2,862
- X3-full H4 Y2: 20, 9W 11L, 45.0%, -387 pips, -38,660 yen, avg 127.0 / -139.0, given back 2,489
- X3-half H1 Y1: 81, 28W 53L, 34.6%, -1,233 pips, -123,315 yen, avg 88.5 / -70.0, given back 8,804
- X3-half H1 Y2: 83, 29W 54L, 34.9%, -423 pips, -42,345 yen, avg 86.0 / -54.0, given back 7,013
- X3-half H4 Y1: 16, 6W 10L, 37.5%, +373 pips, +37,340 yen, avg 341.1 / -167.3, given back 3,945
- X3-half H4 Y2: 20, 9W 11L, 45.0%, -35 pips, -3,460 yen, avg 166.1 / -139.0, given back 3,315
- X4-full H1 Y1: 81, 55W 26L, 67.9%, -1,110 pips, -110,970 yen, avg 28.0 / -101.9, given back 4,425
- X4-full H1 Y2: 83, 57W 26L, 68.7%, +314 pips, +31,430 yen, avg 39.2 / -73.9, given back 3,495
- X4-full H4 Y1: 16, 12W 4L, 75.0%, +543 pips, +54,300 yen, avg 113.7 / -205.4, given back 1,457
- X4-full H4 Y2: 20, 12W 8L, 60.0%, -169 pips, -16,920 yen, avg 89.8 / -155.8, given back 1,794
- X4-half H1 Y1: 81, 32W 49L, 39.5%, -1,215 pips, -121,545 yen, avg 64.2 / -66.7, given back 7,800
- X4-half H1 Y2: 83, 35W 48L, 42.2%, +30 pips, +3,010 yen, avg 68.8 / -49.5, given back 6,134
- X4-half H4 Y1: 16, 7W 9L, 43.8%, +655 pips, +65,490 yen, avg 260.9 / -130.2, given back 3,243
- X4-half H4 Y2: 20, 10W 10L, 50.0%, +74 pips, +7,410 yen, avg 139.3 / -131.9, given back 2,967
- X5-full H1 Y1: 81, 40W 41L, 49.4%, -1,055 pips, -105,500 yen, avg 65.7 / -89.8, given back 7,816
- X5-full H1 Y2: 83, 46W 37L, 55.4%, +438 pips, +43,840 yen, avg 66.3 / -70.5, given back 6,339
- X5-full H4 Y1: 16, 9W 7L, 56.2%, +142 pips, +14,160 yen, avg 183.9 / -216.3, given back 3,809
- X5-full H4 Y2: 20, 10W 10L, 50.0%, -551 pips, -55,080 yen, avg 88.1 / -143.2, given back 3,208
- X5-half H1 Y1: 81, 31W 50L, 38.3%, -1,188 pips, -118,810 yen, avg 85.4 / -76.7, given back 9,495
- X5-half H1 Y2: 83, 32W 51L, 38.6%, +92 pips, +9,215 yen, avg 91.6 / -55.7, given back 7,556
- X5-half H4 Y1: 16, 6W 10L, 37.5%, +454 pips, +45,420 yen, avg 354.6 / -167.3, given back 4,419
- X5-half H4 Y2: 20, 9W 11L, 45.0%, -117 pips, -11,670 yen, avg 146.2 / -130.3, given back 3,674
- X6-full H1 Y1: 81, 34W 47L, 42.0%, -1,200 pips, -119,960 yen, avg 75.3 / -80.0, given back 7,635
- X6-full H1 Y2: 83, 32W 51L, 38.6%, -280 pips, -28,030 yen, avg 86.6 / -59.8, given back 6,695
- X6-full H4 Y1: 16, 6W 10L, 37.5%, -285 pips, -28,530 yen, avg 265.5 / -187.8, given back 4,233
- X6-full H4 Y2: 20, 9W 11L, 45.0%, -134 pips, -13,410 yen, avg 155.0 / -139.0, given back 2,939
- X6-half H1 Y1: 81, 30W 51L, 37.0%, -1,260 pips, -126,040 yen, avg 89.4 / -77.3, given back 9,405
- X6-half H1 Y2: 83, 28W 55L, 33.7%, -267 pips, -26,720 yen, avg 101.9 / -56.7, given back 7,734
- X6-half H4 Y1: 16, 6W 10L, 37.5%, +241 pips, +24,075 yen, avg 353.1 / -187.8, given back 4,630
- X6-half H4 Y2: 20, 9W 11L, 45.0%, +92 pips, +9,165 yen, avg 180.1 / -139.0, given back 3,540
- X7-full H1 Y1: 81, 43W 38L, 53.1%, -1,366 pips, -136,570 yen, avg 49.7 / -92.1, given back 6,918
- X7-full H1 Y2: 83, 46W 37L, 55.4%, -346 pips, -34,620 yen, avg 49.1 / -70.4, given back 5,439
- X7-full H4 Y1: 16, 9W 7L, 56.2%, +160 pips, +16,000 yen, avg 184.4 / -214.3, given back 2,771
- X7-full H4 Y2: 20, 11W 9L, 55.0%, -185 pips, -18,470 yen, avg 105.0 / -148.8, given back 2,771
- X7-half H1 Y1: 81, 31W 50L, 38.3%, -1,343 pips, -134,345 yen, avg 78.1 / -75.3, given back 9,046
- X7-half H1 Y2: 83, 31W 52L, 37.3%, -300 pips, -30,015 yen, avg 80.6 / -53.8, given back 7,106
- X7-half H4 Y1: 16, 7W 9L, 43.8%, +463 pips, +46,340 yen, avg 293.3 / -176.6, given back 3,900
- X7-half H4 Y2: 20, 9W 11L, 45.0%, +66 pips, +6,635 yen, avg 160.7 / -125.4, given back 3,456

## Defects
1. No control that gets off at a random in-profit bar, so an exit's difference from X0 cannot be credited to its sign. Part 3 shows no predictive power.
2. Permutation p is optimistic (bars are clustered). Only one test shape (1 ATR, 12 bars).
3. The base rides are dow_ride (loses on H1, late entries). H4 has 16-20 rides a year and a few large ones decide the total.
4. F4 includes every 0.50 price, so it fires very often (about 15% of in-profit bars).
5. Best open profit uses the best minute price, which nobody can catch exactly.
6. Double top / head and shoulders / harami are not coded; F5 drops the slide's 'stall' condition; F6 is tested alone although the slide says to combine it.
7. In pictures, the shading is the uncut two-year ride while marks come from the per-year rides (can differ near 2023-02-01).
