// One-trade straddle with a trailing stop, on (time ms, bid, ask) ticks. Distances are multiples of the average 5-minute range.
// usage: trail_sim out.csv costs_slippage ticks.bin... < configs   (one per line: follow gap stop trail session)
// follow 1: the waiting orders chase the price (entry on a bounce, as in the video). 0: they stay put for an hour (breakout).
// follow 2: as 1, but trades the opposite side (a control).
// session 0: entries 01-22h, 1: entries 10-20h, or hours as HHHH (0918 = 09-18h), server clock. Everything is flat from 23h. Stops fill at the market quote.
// environment: TRAIL_DAILY = daily loss limit in $ per 0.01 lots; TRAIL_NEWS = start:end,... in ms, no entries inside;
//   TRAIL_RISK = skip trades whose stop is further away than this ($/oz); TRAIL_TREND = days:file, trade only with the average of that many daily closes (file: "day close" lines)
// The MT5 version is mt5/StraddleTrailDemo.mq5. Keep the two in step.
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <cstdlib>
#include <map>
#include <vector>
#include <algorithm>
using namespace std;
struct Tick { int64_t t; double b, a; };
struct Cfg { int follow; double gap, stop, trail; int session; };
struct Day { double pnl = 0; int n = 0, wins = 0; };
static const int64_t BAR = 300000, DAY = 86400000;
static const int PERIOD = 50;

static double DAILY = 0, RISK = 0; static int TDAYS = 0; static vector<pair<int64_t, double>> CLOSES;
static int trend(int64_t day) {                               // 1 up, -1 down, 0 both; completed days only
  if (!TDAYS) return 0; int n = 0; while (n < (int)CLOSES.size() && CLOSES[n].first < day) n++;
  if (n < TDAYS) return 2; double s = 0; for (int i = n - TDAYS; i < n; i++) s += CLOSES[i].second; return CLOSES[n - 1].second > s / TDAYS ? 1 : -1; }
static vector<pair<int64_t, int64_t>> NEWS;
static double cent(double x) { return round(round(x / .01) * .01 * 100) / 100; }   // same steps as the bot, no residue
struct Trade { int64_t opened, closed; int side; double entry, exit; };

void run(const vector<Tick> &k, const Cfg &c, double slip, map<int64_t, Day> &days, vector<Trade> *log) {
  vector<double> tr; double sum = 0, hi = 0, lo = 0, last = 0, prev = 0; int64_t bar = -1;
  int pos = 0, dir = 0; double e = 0, sl = 0, trail = 0, bs = 0, ss = 0, gap = 0, stop = 0; bool wait = false; int64_t placed = 0, opened = 0, today = -1, blocked = -1; double cash = 0, start = 0;
  auto done = [&](int64_t t, double p) {
    p -= pos * slip; double x = pos * (p - e); cash += x; auto &d = days[t / DAY]; d.pnl += x; d.n++; d.wins += x > 0;
    if (log) log->push_back({opened, t, pos, e, p});
    pos = 0; };
  for (auto &q : k) {
    int64_t m = q.t / BAR;
    if (m != bar) {
      if (bar >= 0) { double r = prev > 0 ? max(hi, prev) - min(lo, prev) : hi - lo; tr.push_back(r); sum = 0; for (size_t i = tr.size() > PERIOD ? tr.size() - PERIOD : 0; i < tr.size(); i++) sum += tr[i]; prev = last; }
      bar = m; hi = lo = q.b;
    }
    hi = max(hi, q.b); lo = min(lo, q.b); last = q.b;
    double equity = cash + (pos ? pos * ((pos > 0 ? q.b : q.a) - e) : 0);
    if (q.t / DAY != today) { today = q.t / DAY; start = equity; }
    if ((int)tr.size() <= PERIOD) continue;
    int h = (int)(q.t / 3600000 % 24);
    if (pos) {
      if (pos > 0 ? q.b <= sl : q.a >= sl) { done(q.t, pos > 0 ? q.b : q.a); continue; }
      if (DAILY > 0 && equity - start <= -DAILY) { blocked = today; done(q.t, pos > 0 ? q.b : q.a); continue; }
      if (h >= 23 || q.t / DAY != opened / DAY) { done(q.t, pos > 0 ? q.b : q.a); continue; }
      double px = pos > 0 ? q.b : q.a;
      if (pos * (px - e) >= trail && pos * (cent(px - pos * trail) - sl) >= .05 * trail) sl = cent(px - pos * trail);   // moved in steps
      continue;
    }
    int h0 = c.session > 1 ? c.session / 100 : c.session ? 10 : 1, h1 = c.session > 1 ? c.session % 100 : c.session ? 20 : 22;
    bool open = h >= h0 && h < h1;
    if (blocked == today || (DAILY > 0 && equity - start <= -DAILY)) open = false;
    for (auto &x : NEWS) if (q.t >= x.first && q.t < x.second) open = false;
    if (!open) { wait = false; continue; }
    if (wait && !c.follow && q.t - placed >= 3600000) wait = false;
    if (!wait) {
      double avg = sum / PERIOD; if (q.a - q.b > .15 * c.gap * avg) continue;      // spread too wide for this distance
      if (RISK > 0 && c.stop * avg > RISK) continue;
      dir = trend(q.t / DAY); if (dir == 2) continue;
      gap = c.gap * avg; stop = c.stop * avg; trail = c.trail * avg; bs = cent(q.a + gap); ss = cent(q.b - gap); wait = true; placed = q.t; continue; }
    if (q.a >= bs || q.b <= ss) { pos = q.a >= bs ? 1 : -1; if (dir && pos != dir) { pos = 0; wait = false; continue; } if (c.follow == 2) pos = -pos; e = (pos > 0 ? q.a : q.b) + pos * slip; sl = cent(e - pos * stop); wait = false; opened = q.t; continue; }
    if (c.follow) { bs = min(bs, cent(q.a + gap)); ss = max(ss, cent(q.b - gap)); }
  }
  if (pos) done(k.back().t, pos > 0 ? k.back().b : k.back().a);
}

int main(int n, char **v) {
  if (n < 4) return 2;
  if (getenv("TRAIL_DAILY")) DAILY = atof(getenv("TRAIL_DAILY"));
  if (getenv("TRAIL_RISK")) RISK = atof(getenv("TRAIL_RISK"));
  if (const char *s = getenv("TRAIL_TREND")) { int m = 0; if (sscanf(s, "%d:%n", &TDAYS, &m) == 1 && TDAYS) { FILE *f = fopen(s + m, "r"); if (!f) return 5; long long d; double p; while (fscanf(f, "%lld %lf", &d, &p) == 2) CLOSES.push_back({d, p}); fclose(f); } }
  if (const char *s = getenv("TRAIL_NEWS")) { long long a, b; int m; while (sscanf(s, "%lld:%lld%n", &a, &b, &m) == 2) { NEWS.push_back({a, b}); s += m; if (*s == ',') s++; } }
  vector<Cfg> cfg; Cfg c; while (scanf("%d %lf %lf %lf %d", &c.follow, &c.gap, &c.stop, &c.trail, &c.session) == 5) cfg.push_back(c);
  vector<vector<Tick>> w;
  for (int i = 3; i < n; i++) { FILE *f = fopen(v[i], "rb"); if (!f) return 3; _fseeki64(f, 0, SEEK_END); size_t z = _ftelli64(f) / sizeof(Tick); _fseeki64(f, 0, 0);
    w.emplace_back(z); if (fread(w.back().data(), sizeof(Tick), z, f) != z) return 4; fclose(f); }
  FILE *o = fopen(v[1], "w"); bool one = cfg.size() == 1;
  fprintf(o, one ? "opened,closed,side,entry,exit\n" : "cfg,day,pnl,n,wins\n");
  for (size_t j = 0; j < cfg.size(); j++) {
    map<int64_t, Day> d; vector<Trade> log;
    for (auto &x : w) run(x, cfg[j], atof(v[2]), d, one ? &log : nullptr);
    if (one) for (auto &t : log) fprintf(o, "%lld,%lld,%d,%.2f,%.2f\n", (long long)t.opened, (long long)t.closed, t.side, t.entry, t.exit);
    else for (auto &x : d) fprintf(o, "%d,%lld,%.4f,%d,%d\n", (int)j, (long long)x.first, x.second.pnl, x.second.n, x.second.wins);
  }
  fclose(o); return 0;
}
