// Runs the real StraddleGridDemo.mq5 source against a small simulated MT5 broker.
// usage: harness ticks.bin bars.bin scenario currency [red news times in seconds, comma separated]
// The broker fills stops at the triggering quote and charges $9 per lot at entry. bot.inc is made by test_mt5.py.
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
typedef unsigned long long ulong; typedef unsigned int uint; typedef long long datetime;
template <class T> struct Arr { std::vector<T> v; T &operator[](int i) { return v.at(i); } };
template <class T> int ArraySize(Arr<T> &a) { return (int)a.v.size(); }
template <class T> int ArrayResize(Arr<T> &a, int n, int = 0) { a.v.resize(n); return n; }
template <class T> void ArraySetAsSeries(Arr<T> &, bool) {}

struct Tick { int64_t t; double bid, ask; };
struct Bar { int64_t t; double high, low, close; };
struct MqlTick { datetime time; double bid, ask; };
struct MqlRates { datetime time; double high, low, close; };
struct Pos { ulong id; bool buy; double price, lots, com; string tag; };
struct Ord { ulong id; bool buy; double price, lots; string tag; };

enum { MQL_TESTER, MQL_TRADE_ALLOWED, TERMINAL_TRADE_ALLOWED, TERMINAL_CONNECTED };
enum { ACCOUNT_TRADE_MODE, ACCOUNT_MARGIN_MODE, ACCOUNT_LIMIT_ORDERS, ACCOUNT_LOGIN, ACCOUNT_TRADE_EXPERT, ACCOUNT_CURRENCY,
       ACCOUNT_EQUITY, ACCOUNT_BALANCE, ACCOUNT_MARGIN_FREE };
enum { ACCOUNT_TRADE_MODE_DEMO, ACCOUNT_TRADE_MODE_CONTEST, ACCOUNT_TRADE_MODE_REAL, ACCOUNT_MARGIN_MODE_RETAIL_HEDGING };
enum { SYMBOL_TRADE_CONTRACT_SIZE, SYMBOL_VOLUME_STEP, SYMBOL_VOLUME_MIN, SYMBOL_TRADE_TICK_SIZE };
enum { DEAL_ENTRY, DEAL_ENTRY_IN, DEAL_COMMISSION, DEAL_FEE, POSITION_MAGIC, POSITION_SYMBOL, POSITION_PROFIT, POSITION_SWAP,
       POSITION_IDENTIFIER, POSITION_TICKET, ORDER_MAGIC, ORDER_SYMBOL, ORDER_TIME_GTC, ORDER_TYPE_BUY, PERIOD_M5 };
enum { FILE_READ = 1, FILE_WRITE = 2, FILE_CSV = 4, FILE_ANSI = 8, FILE_SHARE_READ = 16, INVALID_HANDLE = -1, SEEK_END_ = 2,
       TIME_DATE = 1, TIME_SECONDS = 2, INIT_SUCCEEDED = 0, INIT_FAILED = 1, LOG_LEVEL_ERRORS = 1 };
enum { TRADE_RETCODE_DONE = 10009, TRADE_RETCODE_PLACED = 10008, TRADE_RETCODE_REJECT = 10006 };

// ---- broker state
std::vector<Tick> TK; std::vector<Bar> BR;
size_t I = 0, K = 0; double hi_ = 0, lo_ = 0;
std::vector<Pos> P; std::vector<Ord> O; std::map<ulong, double> COM;
std::map<string, double> GV;
double BAL = 100000; ulong NEXT = 1, SEL = 0; size_t SELP = 0, SELO = 0;
int MODE = ACCOUNT_TRADE_MODE_DEMO, REJECT_FROM = -1, REJECT_N = 0, PLACED = 0, CLOSE_FAILS = 0, REMOVED = 0, ALERTS = 0, MAXO = 0;
string _Symbol = "XAUUSD"; int _Digits = 2;

double profit(const Pos &p) { return (p.buy ? TK[I].bid - p.price : p.price - TK[I].ask) * p.lots * 100; }
double equity() { double e = BAL; for (auto &p : P) e += profit(p); return e; }

long long MQLInfoInteger(int k) { return k == MQL_TESTER ? 0 : 1; }
long long TerminalInfoInteger(int) { return 1; }
long long AccountInfoInteger(int k) {
  if (k == ACCOUNT_TRADE_MODE) return MODE;
  if (k == ACCOUNT_MARGIN_MODE) return ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
  return k == ACCOUNT_LIMIT_ORDERS ? 200 : 1; }
string CURRENCY = "USD"; double LOT_VALUE = 100;
string AccountInfoString(int) { return CURRENCY; }
void StringToUpper(string &s) { for (auto &c : s) c = (char)toupper(c); }
bool OrderCalcProfit(int, const string &, double lots, double a, double b, double &v) { v = (b - a) * lots * LOT_VALUE; return true; }
double AccountInfoDouble(int k) { return k == ACCOUNT_BALANCE ? BAL : equity(); }
double SymbolInfoDouble(const string &, int k) { return k == SYMBOL_TRADE_CONTRACT_SIZE ? 100.0 : .01; }
bool SymbolInfoTick(const string &, MqlTick &q) { q = {TK[I].t / 1000, TK[I].bid, TK[I].ask}; return true; }
bool OrderCalcMargin(int, const string &, double lots, double price, double &m) { m = lots * price; return true; }
datetime TimeCurrent() { return TK[I].t / 1000; }
ulong GetTickCount64() { return (ulong)TK[I].t; }
int StringFind(const string &a, const string &b) { auto k = a.find(b); return k == string::npos ? -1 : (int)k; }
string IntegerToString(long long x) { return std::to_string(x); }
string DoubleToString(double x, int d) { char b[64]; snprintf(b, 64, "%.*f", d, x); return b; }
string TimeToString(datetime t, int) { return std::to_string(t); }
double MathAbs(double x) { return fabs(x); } double MathRound(double x) { return round(x); }
template <class A, class B> double MathMax(A a, B b) { return a > b ? (double)a : (double)b; }
template <class A, class B> double MathMin(A a, B b) { return a < b ? (double)a : (double)b; }
double NormalizeDouble(double x, int d) { double k = pow(10, d); return round(x * k) / k; }
bool GlobalVariableGet(const string &k, double &v) { auto i = GV.find(k); if (i == GV.end()) return false; v = i->second; return true; }
void GlobalVariableSet(const string &k, double v) { GV[k] = v; } void GlobalVariablesFlush() {}
int PositionsTotal() { return (int)P.size(); } int OrdersTotal() { return (int)O.size(); }
ulong PositionGetTicket(int i) { SELP = i; return P.at(i).id; }
long long PositionGetInteger(int k);
string PositionGetString(int) { return _Symbol; }
double PositionGetDouble(int k) { return k == POSITION_PROFIT ? profit(P[SELP]) : 0; }
ulong OrderGetTicket(int i) { SELO = i; return O.at(i).id; }
long long OrderGetInteger(int); string OrderGetString(int) { return _Symbol; }
bool HistorySelectByPosition(ulong id) { SEL = id; return COM.count(id) > 0; }
int HistoryDealsTotal() { return 1; } ulong HistoryDealGetTicket(int) { return 1; }
long long HistoryDealGetInteger(ulong, int) { return DEAL_ENTRY_IN; }
double HistoryDealGetDouble(ulong, int k) { return k == DEAL_COMMISSION ? -COM[SEL] : 0; }
int CopyRates(const string &, int, int, int n, Arr<MqlRates> &r) {
  if ((int)K + 1 < n) return -1;
  r.v.resize(n);
  for (int i = 0; i < n; i++) { auto &b = BR[K + 1 - n + i]; r.v[i] = {b.t / 1000, b.high, b.low, b.close}; }
  r.v[n - 1].high = hi_; r.v[n - 1].low = lo_; r.v[n - 1].close = TK[I].bid;
  return n; }
template <class... A> void PrintFormat(A...) {} template <class... A> void Print(A...) {} template <class... A> void Comment(A...) {}
template <class... A> void Alert(A...) { ALERTS++; }
void ExpertRemove() { REMOVED = 1; } void EventSetTimer(int) {} void EventKillTimer() {}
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
  bool put(bool buy, double lots, double price, const string &tag) {
    int n = PLACED++;
    if (n >= REJECT_FROM && n < REJECT_FROM + REJECT_N && REJECT_FROM >= 0) { code = TRADE_RETCODE_REJECT; return false; }
    O.push_back({NEXT++, buy, price, lots, tag}); if ((int)O.size() > MAXO) MAXO = (int)O.size();
    code = TRADE_RETCODE_DONE; return true; }
  bool BuyStop(double l, double p, const string &, double, double, int, int, const string &t) { return put(true, l, p, t); }
  bool SellStop(double l, double p, const string &, double, double, int, int, const string &t) { return put(false, l, p, t); }
  bool PositionClose(ulong id) {
    if (CLOSE_FAILS > 0) { CLOSE_FAILS--; return false; }
    for (size_t i = 0; i < P.size(); i++) if (P[i].id == id) { BAL += round(profit(P[i]) * 100) / 100; P.erase(P.begin() + i); return true; }
    return false; }
  bool OrderDelete(ulong id) { for (size_t i = 0; i < O.size(); i++) if (O[i].id == id) { O.erase(O.begin() + i); return true; } return false; }
};
void ContinueClose(); void Journal(const datetime, const double); void Save();
#include "bot.inc"
long long PositionGetInteger(int k) { return k == POSITION_MAGIC ? InpMagic : (long long)P[SELP].id; }
long long OrderGetInteger(int) { return InpMagic; }

template <class T> std::vector<T> read(const char *f) {
  FILE *h = fopen(f, "rb"); fseek(h, 0, SEEK_END); _fseeki64(h, 0, SEEK_END); size_t n = _ftelli64(h) / sizeof(T);
  _fseeki64(h, 0, SEEK_SET); std::vector<T> v(n); if (fread(v.data(), sizeof(T), n, h) != n) exit(3); fclose(h); return v; }

bool fills() {
  bool any = false; auto &q = TK[I];
  for (size_t i = 0; i < O.size();) {
    auto o = O[i];
    if (o.buy ? q.ask >= o.price - 1e-9 : q.bid <= o.price + 1e-9) {
      double c = round(9 * o.lots * 100) / 100; BAL -= c; COM[o.id] = c;
      P.push_back({o.id, o.buy, round((o.buy ? q.ask : q.bid) * 100) / 100, o.lots, c, o.tag}); O.erase(O.begin() + i); any = true;
    } else i++; }
  return any; }

void restart() {                                              // what a terminal restart does to the bot's memory
  OnDeinit(0); g_state = WAITING; g_reason = NONE; g_wake = 0; g_day = 0; g_day_equity = g_start_bal = 0; g_failures = 0; g_retry_at = 0;
  ArrayResize(g_com_id, 0); ArrayResize(g_com_value, 0); if (OnInit() != INIT_SUCCEEDED) exit(4); }

int main(int n, char **a) {
  TK = read<Tick>(a[1]); BR = read<Bar>(a[2]); string sc = a[3];
  if (string(a[4]) != "") CURRENCY = a[4];
  if (sc == "calendar_down") CALENDAR_DOWN = true;
  if (n > 5) { std::stringstream s(a[5]); string x; while (std::getline(s, x, ',')) RED.push_back(atoll(x.c_str())); }
  if (sc == "full_size_lot") LOT_VALUE = 10000;
  if (sc == "real") MODE = ACCOUNT_TRADE_MODE_REAL;
  if (sc == "contest") MODE = ACCOUNT_TRADE_MODE_CONTEST;
  if (sc == "reject") { REJECT_FROM = 7; REJECT_N = 1; }
  if (OnInit() != INIT_SUCCEEDED) { printf("INIT_FAILED placed=%d\n", PLACED); return 0; }
  double b0 = BAL; int st = WAITING, held = 0, worst = 0; bool started = false; int64_t opened = 0, first_retry = 0;
  for (I = 0; I < TK.size() && !REMOVED; I++) {
    int64_t bar = TK[I].t / 300000 * 300000; size_t k0 = K;
    while (K + 1 < BR.size() && BR[K + 1].t <= bar) K++;
    if (K != k0 || I == 0 || bar != TK[I - 1].t / 300000 * 300000) hi_ = lo_ = TK[I].bid;
    hi_ = std::fmax(hi_, TK[I].bid); lo_ = std::fmin(lo_, TK[I].bid);
    if (fills()) continue;                                    // the Python engine also decides on the next tick
    if (sc == "restarts" && I % 50000 == 25000) restart();
    if (sc == "crash" && !started && g_state == TRADING) { started = true; GV[Key("state")] = BUILDING; restart(); }
    if (sc == "goes_real" && I == TK.size() / 2) { MODE = ACCOUNT_TRADE_MODE_REAL; PLACED = 0; }
    if (sc == "close_fails" && g_state == TRADING && P.size() >= 2 && !started) { started = true; CLOSE_FAILS = 3; }
    st = g_state; held = (int)P.size(); double before = BAL;
    OnTick();
    if (g_state == TRADING && st != TRADING) { b0 = before; opened = TK[I].t; if (sc == "reject" && !first_retry) first_retry = opened; }
    if (st == TRADING && g_state == WAITING && held) printf("GRID %lld %lld %s %d %.2f\n", (long long)opened, (long long)TK[I].t, EnumToString(g_reason).c_str(), held, BAL - b0);
    if (st == CLOSING && g_state == WAITING) printf("LATE_CLOSE %lld %s\n", (long long)TK[I].t, EnumToString(g_reason).c_str());
    if (g_state == WAITING && P.size() + O.size()) worst++;
  }
  printf("END placed=%d max_orders=%d removed=%d open=%d leftovers=%d alerts=%d first_grid=%lld\n", PLACED, MAXO, REMOVED, (int)P.size(), worst, ALERTS, (long long)first_retry);
}
