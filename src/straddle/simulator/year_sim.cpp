// The trailing straddle on minute bars of whole years, with optional extra rules. Bars are walked in small steps along both possible paths.
// usage: year_sim out.csv slip year.m1 path(0 O-H-L-C, 1 O-L-H-C, 2 by the direction of the minute) clock_shift_seconds trades(0/1) < configs
// config: follow gap stop trail h0 h1 flat max_trades trend be time_stop skip_mask fixed_spread
//   max_trades: entries per day (0 = any). trend: 0 off, N > 0 only trade with the N-day average, N < 0 only against it, 999 only in the direction of the day so far
//   be: move the stop to the entry price after this many average ranges (0 = off). time_stop: close losing trades after this many hours (0 = off)
//   skip_mask: weekdays without entries, bit 1 = Monday. fixed_spread: $/oz instead of the recorded one (0 = recorded)
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <cstdlib>
#include <vector>
#include <algorithm>
using namespace std;
struct Bar { double t, o, h, l, c, sp; };
struct Cfg { int follow; double gap, stop, trail; int h0, h1, flat, maxn, trend; double be, tstop; int skip; double fs; };
static const int N = 50;

int main(int n, char **v) {
  if (n < 7) return 2;
  double slip = atof(v[2]); int path = atoi(v[4]); long long shift = atoll(v[5]); bool trades = atoi(v[6]) != 0;
  FILE *f = fopen(v[3], "rb"); if (!f) return 3; _fseeki64(f, 0, SEEK_END); size_t z = _ftelli64(f) / sizeof(Bar); _fseeki64(f, 0, 0);
  vector<Bar> b(z); if (fread(b.data(), sizeof(Bar), z, f) != z) return 4; fclose(f);
  for (auto &x : b) x.t += (double)shift;
  // average true range of the last N completed 5-minute bars, and daily closes, both known before each minute
  vector<double> atr(z, 0), dopen(z); vector<int> dayno(z); vector<double> closes; vector<double> tr; double hi = 0, lo = 0, prev = 0, last = 0, sum = 0; int64_t m5 = -1, day = -1; double op = 0;
  for (size_t i = 0; i < z; i++) {
    int64_t t = (int64_t)b[i].t, m = t / 300;
    if (m != m5) { if (m5 >= 0) { double r = prev > 0 ? max(hi, prev) - min(lo, prev) : hi - lo; tr.push_back(r); sum += r; if (tr.size() > N) sum -= tr[tr.size() - N - 1]; prev = last; } m5 = m; hi = b[i].h; lo = b[i].l; }
    hi = max(hi, b[i].h); lo = min(lo, b[i].l);
    if (t / 86400 != day) { if (day >= 0) closes.push_back(last); day = t / 86400; op = b[i].o; }
    last = b[i].c; atr[i] = tr.size() > N ? sum / N : 0; dopen[i] = op; dayno[i] = (int)closes.size(); }
  FILE *o = fopen(v[1], "w"); fprintf(o, "cfg,opened,closed,side,entry,exit,stop,why\n");
  Cfg c; int id = 0;
  while (scanf("%d %lf %lf %lf %d %d %d %d %d %lf %lf %d %lf", &c.follow, &c.gap, &c.stop, &c.trail, &c.h0, &c.h1, &c.flat, &c.maxn, &c.trend, &c.be, &c.tstop, &c.skip, &c.fs) == 13) {
    int pos = 0, count = 0; double e = 0, sl = 0, tl = 0, bs = 0, ss = 0, gap = 0, st = 0, a0 = 0; bool wait = false; int64_t placed = 0, opened = 0, today = -1;
    auto done = [&](int64_t t, double p, int why) { fprintf(o, "%d,%lld,%lld,%d,%.2f,%.2f,%.2f,%d\n", id, (long long)opened, (long long)t, pos, e, p - pos * slip, st, why); pos = 0; };
    for (size_t i = 0; i < z; i++) {
      auto &x = b[i]; int64_t t = (int64_t)x.t; int h = (int)(t / 3600 % 24); if (t / 86400 != today) { today = t / 86400; count = 0; }
      bool open = h >= c.h0 && h < c.h1 && !(c.maxn && count >= c.maxn) && !(c.skip >> ((today + 4) % 7) & 1) && atr[i] > 0;
      if (!pos && !open) { wait = false; continue; }
      bool low1 = path == 2 ? x.c >= x.o : path == 1;                        // 2: a rising minute visits its low first
      double sp = c.fs > 0 ? c.fs : x.sp, q[4] = {x.o, low1 ? x.l : x.h, low1 ? x.h : x.l, x.c};
      int want = 0;
      if (c.trend == 999) want = 2; else if (c.trend) { int k = abs(c.trend), d = dayno[i]; if (d < k) { if (!pos) continue; } else { double s = 0; for (int j = d - k; j < d; j++) s += closes[j]; want = (closes[d - 1] > s / k) == (c.trend > 0) ? 1 : -1; } }
      // steps of 2% of the average range: coarser ones fill entries and stops too late and cost about $1 per trade
      for (int g = 0; g < 3; g++) { int STEPS = max(1, min(400, (int)ceil(fabs(q[g + 1] - q[g]) / (.02 * atr[i])))); for (int s = g ? 1 : 0; s <= STEPS; s++) {
        double bid = q[g] + (q[g + 1] - q[g]) * s / STEPS, ask = bid + sp; int64_t now = t + (int64_t)(g * STEPS + s) * 59 / (3 * STEPS);
        if (pos) {
          double px = pos > 0 ? bid : ask;
          if (pos * (px - sl) <= 0) { done(now, px, 1); continue; }
          if (h >= c.flat || t / 86400 != opened / 86400) { done(now, px, 2); continue; }
          if (c.tstop > 0 && now - opened >= c.tstop * 3600 && pos * (px - e) < 0) { done(now, px, 3); continue; }
          double gain = pos * (px - e);
          if (c.be > 0 && gain >= c.be * a0 && pos * (e - sl) > 0) sl = e;
          if (gain >= tl && pos * (px - pos * tl - sl) >= .05 * tl) sl = px - pos * tl;
          continue; }
        if (!open || (c.maxn && count >= c.maxn)) continue;
        if (wait && !c.follow && now - placed >= 3600) wait = false;
        if (!wait) { a0 = atr[i]; gap = c.gap * a0; if (sp > .15 * gap) continue; st = c.stop * a0; tl = c.trail * a0; bs = ask + gap; ss = bid - gap; wait = true; placed = now; continue; }
        if (ask >= bs || bid <= ss) {
          int side = ask >= bs ? 1 : -1, w = want == 2 ? (bid > dopen[i] ? 1 : -1) : want; wait = false;
          if (w && side != w) continue;
          pos = c.follow == 2 ? -side : side; e = (pos > 0 ? ask : bid) + pos * slip; sl = e - pos * st; opened = now; count++; continue; }
        if (c.follow) { bs = min(bs, ask + gap); ss = max(ss, bid - gap); }
      } }
    }
    if (pos) done((int64_t)b[z - 1].t, b[z - 1].c, 4);
    id++;
  }
  fclose(o); return 0;
}
