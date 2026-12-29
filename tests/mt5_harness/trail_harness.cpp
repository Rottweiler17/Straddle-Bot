// Runs the real StraddleTrailDemo.mq5 source against a small simulated broker with server-side stop losses.
// usage: trail_harness ticks.bin scenario [red news times in seconds, comma separated]; env TRAIL_CLOSES = file with "day close" lines
#define _CRT_SECURE_NO_WARNINGS
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <sstream>
#include <string>
#include <vector>
using std::string;
typedef unsigned long long ulong; typedef unsigned int uint; typedef long long datetime; typedef int color;
template <class T> struct Arr { std::vector<T> v; T &operator[](int i) { return v.at(i); } };
template <class T> int ArraySize(Arr<T> &a) { return (int)a.v.size(); }
template <class T> int ArrayResize(Arr<T> &a, int n, int = 0) { a.v.resize(n); return n; }
template <class T> void ArraySetAsSeries(Arr<T> &, bool) {}
struct Tick { int64_t t; double bid, ask; };
struct MqlTick { datetime time; double bid, ask; };
struct MqlRates { datetime time; double high, low, close; };
struct Pos { ulong id; bool buy; double price, sl, lots; int64_t opened; };

enum { MQL_TESTER, MQL_TRADE_ALLOWED, MQL_VISUAL_MODE, TERMINAL_TRADE_ALLOWED, TERMINAL_CONNECTED };
enum { ACCOUNT_TRADE_MODE, ACCOUNT_MARGIN_MODE, ACCOUNT_LOGIN, ACCOUNT_TRADE_EXPERT, ACCOUNT_CURRENCY, ACCOUNT_EQUITY, ACCOUNT_BALANCE, ACCOUNT_MARGIN_FREE };
enum { ACCOUNT_TRADE_MODE_DEMO, ACCOUNT_TRADE_MODE_CONTEST, ACCOUNT_TRADE_MODE_REAL, ACCOUNT_MARGIN_MODE_RETAIL_HEDGING };
enum { SYMBOL_TRADE_CONTRACT_SIZE, SYMBOL_VOLUME_STEP, SYMBOL_VOLUME_MIN, SYMBOL_TRADE_TICK_SIZE };
enum { POSITION_MAGIC, POSITION_SYMBOL, POSITION_IDENTIFIER, POSITION_TICKET, POSITION_TYPE, POSITION_TYPE_BUY, POSITION_TYPE_SELL, POSITION_PRICE_OPEN,
       POSITION_SL, POSITION_TIME, ORDER_TYPE_BUY, PERIOD_M5, PERIOD_D1 };
enum { DEAL_PROFIT, DEAL_SWAP, DEAL_COMMISSION, DEAL_FEE, DEAL_ENTRY, DEAL_ENTRY_IN, DEAL_TIME, DEAL_PRICE, DEAL_VOLUME, DEAL_TYPE, DEAL_TYPE_BUY, DEAL_REASON, DEAL_REASON_SL };
enum { FILE_READ = 1, FILE_WRITE = 2, FILE_CSV = 4, FILE_ANSI = 8, FILE_SHARE_READ = 16, INVALID_HANDLE = -1, SEEK_END_ = 2, TIME_DATE = 1, TIME_SECONDS = 2,
       INIT_SUCCEEDED = 0, INIT_FAILED = 1, LOG_LEVEL_ERRORS = 1, OBJ_HLINE, OBJPROP_COLOR, OBJPROP_STYLE, OBJPROP_SELECTABLE, OBJPROP_PRICE, STYLE_DASH,
       clrNONE, clrDodgerBlue, clrTomato };
enum { TRADE_RETCODE_DONE = 10009, TRADE_RETCODE_PLACED = 10008, TRADE_RETCODE_REJECT = 10006 };

std::vector<Tick> TK; std::vector<MqlRates> BR; size_t I = 0; std::vector<Pos> P; std::map<string, double> GV;
double BAL = 100000; ulong NEXT = 1; size_t SEL = 0;
int MODE = ACCOUNT_TRADE_MODE_DEMO, REJECTS = 0, CLOSE_FAILS = 0, REMOVED = 0, SENT = 0, MAXP = 0, NAKED = 0; string _Symbol = "XAUUSD"; int _Digits = 2;
double profit(const Pos &p) { return (p.buy ? TK[I].bid - p.price : p.price - TK[I].ask) * p.lots * 100; }
double equity() { double e = BAL; for (auto &p : P) e += profit(p); return e; }
void finish(size_t i, const char *why) {
  auto p = P[i]; double x = p.buy ? TK[I].bid : TK[I].ask; BAL += profit(p); P.erase(P.begin() + i);
  printf("TRADE %lld %lld %d %.4f %.4f %s\n", (long long)p.opened, (long long)TK[I].t, p.buy ? 1 : -1, p.price, x, why); }

long long MQLInfoInteger(int k) { return k == MQL_TESTER || k == MQL_VISUAL_MODE ? 0 : 1; }
long long TerminalInfoInteger(int) { return 1; }
long long AccountInfoInteger(int k) { return k == ACCOUNT_TRADE_MODE ? MODE : k == ACCOUNT_MARGIN_MODE ? ACCOUNT_MARGIN_MODE_RETAIL_HEDGING : 1; }
string AccountInfoString(int) { return "USD"; }
double AccountInfoDouble(int k) { return k == ACCOUNT_BALANCE ? BAL : equity(); }
double SymbolInfoDouble(const string &, int k) { return k == SYMBOL_TRADE_CONTRACT_SIZE ? 100.0 : .01; }
bool SymbolInfoTick(const string &, MqlTick &q) { q = {TK[I].t / 1000, TK[I].bid, TK[I].ask}; return true; }
bool OrderCalcMargin(int, const string &, double lots, double price, double &m) { m = lots * price; return true; }
datetime TimeCurrent() { return TK[I].t / 1000; } datetime TimeTradeServer() { return TimeCurrent(); } datetime TimeGMT() { return TimeCurrent() - 7200; }
ulong GetTickCount64() { return (ulong)TK[I].t; }
int StringFind(const string &a, const string &b) { auto k = a.find(b); return k == string::npos ? -1 : (int)k; }
string IntegerToString(long long x) { return std::to_string(x); } string DoubleToString(double x, int d) { char b[64]; snprintf(b, 64, "%.*f", d, x); return b; }
string TimeToString(datetime t, int) { return std::to_string(t); }
double MathAbs(double x) { return fabs(x); } double MathRound(double x) { return round(x); }
double MathMax(double a, double b) { return a > b ? a : b; } double MathMin(double a, double b) { return a < b ? a : b; }
double NormalizeDouble(double x, int d) { double k = pow(10, d); return round(x * k) / k; }
bool GlobalVariableGet(const string &k, double &v) { auto i = GV.find(k); if (i == GV.end()) return false; v = i->second; return true; }
void GlobalVariableSet(const string &k, double v) { GV[k] = v; } void GlobalVariablesFlush() {}
int PositionsTotal() { return (int)P.size(); } ulong PositionGetTicket(int i) { SEL = i; return P.at(i).id; } string PositionGetString(int) { return _Symbol; }
double PositionGetDouble(int k) { return k == POSITION_SL ? P.at(SEL).sl : P.at(SEL).price; } long long PositionGetInteger(int k);
bool HistorySelectByPosition(ulong) { return true; } int HistoryDealsTotal() { return 0; } ulong HistoryDealGetTicket(int) { return 0; }
long long HistoryDealGetInteger(ulong, int) { return 0; } double HistoryDealGetDouble(ulong, int) { return 0; }
int CopyRates(const string &, int, int start, int n, Arr<MqlRates> &r) {
  int end = (int)BR.size() - start; if (end < n) return -1; r.v.assign(BR.begin() + (end - n), BR.begin() + end); return n; }
std::vector<std::pair<long long, double>> CL;
int CopyClose(const string &, int, int start, int n, Arr<double> &r) {
  int end = 0; while (end < (int)CL.size() && CL[end].first < TK[I].t / 86400000) end++; end -= start - 1; if (end < n) return -1;
  r.v.clear(); for (int i = end - n; i < end; i++) r.v.push_back(CL[i].second); return n; }
template <class... A> void PrintFormat(A...) {} template <class... A> void Print(A...) {} template <class... A> void Comment(A...) {} template <class... A> void Alert(A...) {}
void ExpertRemove() { REMOVED = 1; } void EventSetTimer(int) {} void EventKillTimer() {}
int ObjectFind(int, const string &) { return -1; } template <class... A> void ObjectCreate(A...) {} template <class... A> void ObjectSetInteger(A...) {}
template <class... A> void ObjectSetDouble(A...) {} template <class... A> void ObjectDelete(A...) {}
int FileOpen(const string &, int, char) { return INVALID_HANDLE; } int FileSize(int) { return 0; } void FileClose(int) {}
void FileSeek(int, int, int) {} template <class... A> void FileWrite(int, A...) {}

// ---- calendar: the given red events, plus a minor and an all-day event every hour that must be ignored
enum { CALENDAR_IMPORTANCE_LOW, CALENDAR_IMPORTANCE_HIGH, CALENDAR_TIMEMODE_DATETIME, CALENDAR_TIMEMODE_DATE };
struct MqlCalendarValue { ulong event_id; datetime time; };
struct MqlCalendarEvent { int importance, time_mode; };
std::vector<datetime> RED; bool CALENDAR_DOWN = false;
bool CalendarValueHistory(Arr<MqlCalendarValue> &r, datetime a, datetime b, const void *, const string &) {
  r.v.clear(); if (CALENDAR_DOWN) return false;
  for (datetime t = a / 3600 * 3600; t <= b; t += 3600) { r.v.push_back({2, t}); r.v.push_back({3, t}); }
  for (auto t : RED) if (t >= a && t <= b) r.v.push_back({1, t});
  return true; }
bool CalendarEventById(ulong id, MqlCalendarEvent &e) {
  e = {id == 2 ? CALENDAR_IMPORTANCE_LOW : CALENDAR_IMPORTANCE_HIGH, id == 3 ? CALENDAR_TIMEMODE_DATE : CALENDAR_TIMEMODE_DATETIME}; return true; }

struct CTrade {
  uint code = 0;
  void SetExpertMagicNumber(long long) {} void SetDeviationInPoints(int) {} void SetTypeFillingBySymbol(const string &) {} void LogLevel(int) {}
  uint ResultRetcode() { return code; } string ResultRetcodeDescription() { return "x"; }
  bool put(bool buy, double lots, double sl) {
    SENT++; if (REJECTS > 0) { REJECTS--; code = TRADE_RETCODE_REJECT; printf("REJECTED %lld\n", (long long)TK[I].t); return false; }
    if (sl <= 0 || (buy ? sl >= TK[I].bid : sl <= TK[I].ask)) { printf("BAD_STOP\n"); return false; }
    P.push_back({NEXT++, buy, buy ? TK[I].ask : TK[I].bid, sl, lots, TK[I].t}); if ((int)P.size() > MAXP) MAXP = (int)P.size(); code = TRADE_RETCODE_DONE; return true; }
  bool Buy(double l, const string &, double, double sl, double, const string &) { return put(true, l, sl); }
  bool Sell(double l, const string &, double, double sl, double, const string &) { return put(false, l, sl); }
  bool PositionModify(ulong id, double sl, double) {
    for (auto &p : P) if (p.id == id) { if (p.sl > 0 && (p.buy ? sl < p.sl : sl > p.sl)) printf("STOP_LOOSENED\n"); p.sl = sl; return true; } return false; }
  bool PositionClose(ulong id) {
    if (CLOSE_FAILS > 0) { CLOSE_FAILS--; return false; }
    for (size_t i = 0; i < P.size(); i++) if (P[i].id == id) { finish(i, "bot"); return true; } return false; }
};
#include "bot.inc"
long long PositionGetInteger(int k) { auto &p = P.at(SEL); return k == POSITION_MAGIC ? InpMagic : k == POSITION_TYPE ? (p.buy ? POSITION_TYPE_BUY : POSITION_TYPE_SELL) : k == POSITION_TIME ? p.opened / 1000 : (long long)p.id; }

void restart() {                                              // what a terminal restart does to the bot's memory
  OnDeinit(0); g_waiting = false; g_trend = 0; g_buy = g_sell = g_gap = g_stop = g_trail = 0; g_ticket = 0; g_day = 0; g_day_equity = 0; g_blocked = -1; g_retry_at = 0;
  g_news_ok = false; g_news_next = 0; ArrayResize(g_news, 0); if (OnInit() != INIT_SUCCEEDED) exit(4); }

int main(int n, char **a) {
  FILE *f = fopen(a[1], "rb"); if (!f) return 3; _fseeki64(f, 0, SEEK_END); size_t z = _ftelli64(f) / sizeof(Tick); _fseeki64(f, 0, SEEK_SET);
  TK.resize(z); if (fread(TK.data(), sizeof(Tick), z, f) != z) return 3; fclose(f);
  if (const char *s = getenv("TRAIL_CLOSES")) { FILE *g = fopen(s, "r"); if (!g) return 3; long long d; double p; while (fscanf(g, "%lld %lf", &d, &p) == 2) CL.push_back({d, p}); fclose(g); }
  string sc = a[2]; if (n > 3) { std::stringstream s(a[3]); string x; while (std::getline(s, x, ',')) RED.push_back(atoll(x.c_str())); }
  if (sc == "real") MODE = ACCOUNT_TRADE_MODE_REAL; if (sc == "contest") MODE = ACCOUNT_TRADE_MODE_CONTEST;
  if (sc == "calendar_down") CALENDAR_DOWN = true; if (sc == "reject") REJECTS = 1; if (sc == "close_fails") CLOSE_FAILS = 2;
  if (OnInit() != INIT_SUCCEEDED) { printf("INIT_FAILED sent=%d\n", SENT); return 0; }
  bool stripped = false;
  for (I = 0; I < TK.size() && !REMOVED; I++) {
    auto &q = TK[I]; datetime bar = q.t / 300000 * 300;
    if (BR.empty() || BR.back().time != bar) BR.push_back({bar, q.bid, q.bid, q.bid});
    auto &b = BR.back(); b.high = std::fmax(b.high, q.bid); b.low = std::fmin(b.low, q.bid); b.close = q.bid;
    if (!P.empty() && P[0].sl > 0 && (P[0].buy ? q.bid <= P[0].sl : q.ask >= P[0].sl)) { finish(0, "stop"); continue; }   // the simulator also acts on the next tick
    if (sc == "restarts" && !P.empty() && I % 20000 == 0) restart();
    if (sc == "no_stop" && !P.empty() && !stripped && I % 1000 == 0) { P[0].sl = 0; stripped = true; }
    if (sc == "goes_real" && I == TK.size() / 2) { MODE = ACCOUNT_TRADE_MODE_REAL; SENT = 0; }
    OnTick(); if (!P.empty() && P[0].sl <= 0) NAKED++;
  }
  I = I < TK.size() ? I : TK.size() - 1;
  printf("END sent=%d max_positions=%d open=%d removed=%d naked_ticks=%d\n", SENT, MAXP, (int)P.size(), REMOVED, NAKED);
}
