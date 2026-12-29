//+------------------------------------------------------------------+
//| StraddleTrailDemo - one-trade gold straddle, DEMO ACCOUNTS ONLY    |
//| Simulator twin: src/straddle/simulator/trail_sim.cpp              |
//+------------------------------------------------------------------+
#property version     "1.10"
#property description "Two entry lines follow the gold price. The first one hit opens one trade with a stop loss."
#property description "Research bot for DEMO accounts only. A profit is not proven."

#include <Trade/Trade.mqh>

input group  "Entry (distances are multiples of the average 5-minute range)"
input double InpLots          = 0.01;     // Lots per trade
input double InpGap           = 2.0;      // Distance of the two entry lines
input int    InpRangeBars     = 50;       // 5-minute bars in the average range
input double InpMaxSpread     = 0.15;     // Largest spread, as a part of the entry distance
input int    InpStartHour     = 10;       // First hour for new trades (server time)
input int    InpEndHour       = 20;       // No new trades from this hour (server time)
input int    InpTrendDays     = 50;       // Trade only with the trend of this many days (0 = both directions)
input double InpMaxRisk       = 50.0;     // Skip trades that could lose more than this, US dollars
input group  "Exit"
input double InpStop          = 4.0;      // Stop loss distance
input double InpTrail         = 16.0;     // Trailing stop: starts at this profit, follows at this distance
input int    InpFlatHour      = 23;       // Close everything from this hour (server time)
input double InpDailyLoss     = 100.0;    // Stop for the day at this equity loss, US dollars
input group  "News filter (MT5 calendar, high-impact USD news)"
input bool   InpNewsFilter    = true;     // Open no trade around red news
input int    InpNewsBefore    = 20;       // Minutes before the news
input int    InpNewsAfter     = 20;       // Minutes after the news
input group  "Other"
input long   InpMagic         = 26122901; // Magic number (unique to this bot)

#define MAX_LOTS 0.03
#define DAY_SEC  86400

CTrade     trade;
bool       g_waiting    = false;          // the two entry lines are active
double     g_buy        = 0;
double     g_sell       = 0;
double     g_gap        = 0;
double     g_stop       = 0;
int        g_trend      = 0;              // 1 only buys, -1 only sells, 0 both
double     g_trail      = 0;              // of the open trade; saved
ulong      g_ticket     = 0;              // position being managed; saved
long       g_day        = 0;
double     g_day_equity = 0;
long       g_blocked    = -1;             // day on which the daily limit was hit
ulong      g_retry_at   = 0;
string     g_note       = "";
datetime   g_news[];                      // times of high-impact USD news, server clock
bool       g_news_ok    = false;          // the calendar has been read
ulong      g_news_next  = 0;

//--- safety -----------------------------------------------------------
bool IsDemo()
  {
   return MQLInfoInteger(MQL_TESTER) != 0 || AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO;
  }

string SetupProblem()
  {
   if(!IsDemo())
      return "this is not a demo account. The bot runs on demo accounts only";
   if(AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
      return "the account must be a hedging account";
   if(AccountInfoString(ACCOUNT_CURRENCY) != "USD")
      return "the account currency must be USD, because the daily limit is in dollars";
   if(StringFind(_Symbol, "XAU") < 0 && StringFind(_Symbol, "GOLD") < 0)
      return "attach the bot to a gold chart (XAUUSD)";
   if(SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE) != 100.0)
      return "one lot must be 100 oz";
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(InpLots > MAX_LOTS + 1e-9 || InpLots < SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN) - 1e-9
      || step <= 0 || MathAbs(InpLots / step - MathRound(InpLots / step)) > 1e-6)
      return "lots must fit the broker's steps and be at most 0.03";
   if(InpGap < 0.5 || InpStop < 0.5 || InpTrail < 0.5 || InpRangeBars < 10 || InpMaxSpread <= 0 || InpMaxSpread > 0.5)
      return "a distance setting is out of range";
   if(InpStartHour < 0 || InpEndHour <= InpStartHour || InpFlatHour < InpEndHour || InpFlatHour > 23)
      return "the hours must run in the order start, end, close, up to 23";
   if(InpTrendDays < 0 || InpTrendDays > 300 || InpMaxRisk <= 0)
      return "trend days must be 0 to 300 and the largest risk above zero";
   if(InpDailyLoss <= 0)
      return "the daily loss limit must be above zero";
   if(InpNewsFilter && (InpNewsBefore < 0 || InpNewsAfter < 0 || InpNewsBefore > 240 || InpNewsAfter > 240))
      return "the news minutes must be between 0 and 240";
   return "";
  }

//--- news filter ----------------------------------------------------------
// The calendar uses the trade server's clock. It does not exist in the Strategy Tester, so the filter is off there.
bool NewsOn() { return InpNewsFilter && MQLInfoInteger(MQL_TESTER) == 0; }

void RefreshNews(const datetime now)
  {
   if(!NewsOn() || GetTickCount64() < g_news_next)
      return;
   g_news_next = GetTickCount64() + 60000;
   MqlCalendarValue v[];
   CalendarValueHistory(v, now - DAY_SEC, now + 7 * DAY_SEC, NULL, "USD");
   int total = ArraySize(v), n = 0;
   if(total == 0)                                            // a normal week always has some USD entries: treat as a failed read
     {
      if(g_news_ok || ArraySize(g_news) == 0)
         Print("News calendar could not be read. No new grid until it works");
      g_news_ok = false;
      return;
     }
   datetime found[];
   ArrayResize(found, total);
   for(int i = 0; i < total; i++)
     {
      MqlCalendarEvent e;
      if(!CalendarEventById(v[i].event_id, e))
        {
         g_news_ok = false;                                  // one entry could not be checked: read again in a minute
         return;
        }
      if(e.importance == CALENDAR_IMPORTANCE_HIGH && e.time_mode == CALENDAR_TIMEMODE_DATETIME)
         found[n++] = v[i].time;
     }
   ArrayResize(g_news, n);
   for(int i = 0; i < n; i++)
      g_news[i] = found[i];
   if(!g_news_ok)
      for(int i = 0; i < n; i++)
         if(g_news[i] > now)
            Print("Red news this week (server time): ", TimeToString(g_news[i], TIME_DATE | TIME_SECONDS));
   g_news_ok = true;
  }

// End of the news window that contains this moment, joined with any window that overlaps it; 0 if none.
datetime NewsEnd(const datetime now)
  {
   if(!NewsOn())
      return 0;
   datetime end = 0;
   bool grown = true;
   while(grown)
     {
      grown = false;
      for(int i = 0; i < ArraySize(g_news); i++)
        {
         datetime a = g_news[i] - 60 * InpNewsBefore, b = g_news[i] + 60 * InpNewsAfter;
         if(end == 0 ? (now >= a && now < b) : (a <= end && b > end))
           {
            end = b;
            grown = true;
           }
        }
     }
   return end;
  }

string NewsLine()
  {
   if(!NewsOn())
      return "\nNews filter: off";
   if(!g_news_ok)
      return "\nNews filter: calendar not read yet";
   datetime next = 0;
   for(int i = 0; i < ArraySize(g_news); i++)
      if(g_news[i] > TimeCurrent() && (next == 0 || g_news[i] < next))
         next = g_news[i];
   return "\nNext red news: " + (next == 0 ? "none in 7 days" : TimeToString(next, TIME_DATE | TIME_SECONDS));
  }

//--- saved state: survives a restart of the terminal --------------------
string Key(const string name)
  {
   return "STD_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + _Symbol + "_" + IntegerToString(InpMagic) + "_" + name;
  }

double Load(const string name, const double other)
  {
   double v;
   return GlobalVariableGet(Key(name), v) ? v : other;
  }

void Save()
  {
   GlobalVariableSet(Key("trail"), g_trail);
   GlobalVariableSet(Key("ticket"), (double)g_ticket);
   GlobalVariableSet(Key("day"), (double)g_day);
   GlobalVariableSet(Key("day_equity"), g_day_equity);
   GlobalVariableSet(Key("blocked"), (double)g_blocked);
   GlobalVariablesFlush();
  }

//--- helpers ------------------------------------------------------------
double ToTick(const double price)
  {
   double t = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   return NormalizeDouble(MathRound(price / t) * t, _Digits);
  }

bool SelectMine()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
      if(PositionGetTicket(i) > 0 && PositionGetInteger(POSITION_MAGIC) == InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol)
         return true;
   return false;
  }

// Average true range of the completed 5-minute bars; -1 while history is loading.
double AverageRange()
  {
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = InpRangeBars + 1;
   if(CopyRates(_Symbol, PERIOD_M5, 1, n, r) != n)
      return -1;
   double sum = 0;
   for(int i = 1; i < n; i++)
      sum += MathMax(r[i].high, r[i - 1].close) - MathMin(r[i].low, r[i - 1].close);
   return sum / InpRangeBars;
  }

// 1 = up, -1 = down, 0 = both directions allowed, 2 = daily history is still loading. Uses completed days only.
int Trend()
  {
   if(InpTrendDays == 0)
      return 0;
   double c[];
   ArraySetAsSeries(c, false);
   if(CopyClose(_Symbol, PERIOD_D1, 1, InpTrendDays, c) != InpTrendDays)
      return 2;
   double sum = 0;
   for(int i = 0; i < InpTrendDays; i++)
      sum += c[i];
   return c[InpTrendDays - 1] > sum / InpTrendDays ? 1 : -1;
  }

void Line(const string name, const double price, const color shade)
  {
   if(MQLInfoInteger(MQL_TESTER) != 0 && MQLInfoInteger(MQL_VISUAL_MODE) == 0)
      return;
   if(price <= 0)
     {
      ObjectDelete(0, name);
      return;
     }
   if(ObjectFind(0, name) < 0)
     {
      ObjectCreate(0, name, OBJ_HLINE, 0, 0, price);
      ObjectSetInteger(0, name, OBJPROP_COLOR, shade);
      ObjectSetInteger(0, name, OBJPROP_STYLE, STYLE_DASH);
      ObjectSetInteger(0, name, OBJPROP_SELECTABLE, false);
     }
   ObjectSetDouble(0, name, OBJPROP_PRICE, price);
  }

void StopWaiting(const string why)
  {
   g_waiting = false;
   g_note = why;
   Line("STD buy", 0, clrNONE);
   Line("STD sell", 0, clrNONE);
  }

//--- closed trades --------------------------------------------------------
void Journal()
  {
   ulong id = g_ticket;
   double net = 0, lots = 0, entry = 0, out = 0;
   datetime opened = 0, closed = 0;
   string side = "", why = "bot";
   if(!HistorySelectByPosition(id))
      return;
   for(int i = 0; i < HistoryDealsTotal(); i++)
     {
      ulong d = HistoryDealGetTicket(i);
      net += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION)
             + HistoryDealGetDouble(d, DEAL_FEE);
      if(HistoryDealGetInteger(d, DEAL_ENTRY) == DEAL_ENTRY_IN)
        {
         opened = (datetime)HistoryDealGetInteger(d, DEAL_TIME);
         entry = HistoryDealGetDouble(d, DEAL_PRICE);
         lots = HistoryDealGetDouble(d, DEAL_VOLUME);
         side = HistoryDealGetInteger(d, DEAL_TYPE) == DEAL_TYPE_BUY ? "buy" : "sell";
        }
      else
        {
         closed = (datetime)HistoryDealGetInteger(d, DEAL_TIME);
         out = HistoryDealGetDouble(d, DEAL_PRICE);
         if(HistoryDealGetInteger(d, DEAL_REASON) == DEAL_REASON_SL)
            why = "stop loss";
        }
     }
   PrintFormat("Trade closed: %s %.2f to %.2f by %s, net %.2f", side, entry, out, why, net);
   int f = FileOpen("StraddleTrailDemo_trades.csv", FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_SHARE_READ, ',');
   if(f == INVALID_HANDLE)
      return;
   if(FileSize(f) == 0)
      FileWrite(f, "opened", "closed", "side", "lots", "entry", "exit", "by", "net", "balance");
   FileSeek(f, 0, SEEK_END);
   FileWrite(f, TimeToString(opened, TIME_DATE | TIME_SECONDS), TimeToString(closed, TIME_DATE | TIME_SECONDS), side, DoubleToString(lots, 2),
             DoubleToString(entry, 2), DoubleToString(out, 2), why, DoubleToString(net, 2), DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2));
   FileClose(f);
  }

//--- open trade -----------------------------------------------------------
void ClosePosition(const string why)
  {
   if(GetTickCount64() < g_retry_at)
      return;
   PrintFormat("Closing the trade: %s", why);
   if(!trade.PositionClose((ulong)PositionGetInteger(POSITION_TICKET)))
      g_retry_at = GetTickCount64() + 5000;                  // e.g. the market is closed: keep trying
  }

void Manage(const MqlTick &q, const int hour)
  {
   bool buy = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
   double side = buy ? 1.0 : -1.0, price = buy ? q.bid : q.ask;
   double entry = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL);
   ulong ticket = (ulong)PositionGetInteger(POSITION_TICKET);
   if(AccountInfoDouble(ACCOUNT_EQUITY) - g_day_equity <= -InpDailyLoss)
     {
      if(g_blocked != g_day)
        {
         g_blocked = g_day;
         Save();
        }
      ClosePosition("daily loss limit");
      return;
     }
   if(hour >= InpFlatHour)
     {
      ClosePosition("end of the day");
      return;
     }
   if((long)PositionGetInteger(POSITION_TIME) / DAY_SEC != (long)q.time / DAY_SEC)
     {
      ClosePosition("left over from another day (the market closed early)");
      return;
     }
   if(GetTickCount64() < g_retry_at)
      return;
   double want = sl;
   if(sl <= 0)                                               // never leave a trade without a stop
     {
      double range = AverageRange();
      if(range <= 0)
         return;
      want = ToTick(entry - side * InpStop * range);
      if(side * (price - want) <= 0)
        {
         ClosePosition("no stop loss and price is beyond it");
         return;
        }
     }
   else if(g_trail > 0 && side * (price - entry) >= g_trail && side * (ToTick(price - side * g_trail) - sl) >= 0.05 * g_trail)
      want = ToTick(price - side * g_trail);
   if(want != sl && !trade.PositionModify(ticket, want, 0))
      g_retry_at = GetTickCount64() + 5000;
  }

//--- entry ----------------------------------------------------------------
void Open(const bool buy, const MqlTick &q)
  {
   StopWaiting("entry line hit");
   if(!IsDemo())                                             // checked again before every single order
      return;
   double margin = 0, price = buy ? q.ask : q.bid;
   if(!OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, InpLots, q.ask, margin) || margin > 0.5 * AccountInfoDouble(ACCOUNT_MARGIN_FREE))
     {
      Print("Not enough free margin (at most half may be used). Waiting 10 minutes");
      g_retry_at = GetTickCount64() + 600000;
      return;
     }
   double sl = ToTick(buy ? price - g_stop : price + g_stop);
   bool sent = buy ? trade.Buy(InpLots, _Symbol, 0, sl, 0, "STD") : trade.Sell(InpLots, _Symbol, 0, sl, 0, "STD");
   uint code = trade.ResultRetcode();
   if(!sent || (code != TRADE_RETCODE_DONE && code != TRADE_RETCODE_PLACED))
     {
      PrintFormat("Order failed (%s). Starting again in a minute", trade.ResultRetcodeDescription());
      g_retry_at = GetTickCount64() + 60000;
     }
  }

void Wait(const MqlTick &q, const int hour)
  {
   string closed = "";
   if(hour < InpStartHour || hour >= InpEndHour)
      closed = "outside trading hours";
   else if(g_blocked == g_day || AccountInfoDouble(ACCOUNT_EQUITY) - g_day_equity <= -InpDailyLoss)
      closed = "daily loss limit reached";
   else if(NewsOn() && !g_news_ok)
      closed = "news calendar not read yet";
   else if(NewsEnd(TimeCurrent()) > 0)
      closed = "red news";
   if(closed != "")
     {
      if(g_waiting || g_note != closed)
         StopWaiting(closed);
      return;
     }
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED) || !AccountInfoInteger(ACCOUNT_TRADE_EXPERT))
     {
      StopWaiting("algo trading is switched off");
      return;
     }
   if(GetTickCount64() < g_retry_at)
      return;
   if(!g_waiting)
     {
      double range = AverageRange();
      if(range <= 0 || q.ask - q.bid > InpMaxSpread * InpGap * range)
         return;
      if(InpStop * range * InpLots * 100.0 > InpMaxRisk)
        {
         g_note = "waiting: the market is too wild for the risk limit";
         return;
        }
      g_trend = Trend();
      if(g_trend == 2)
        {
         g_note = "waiting for daily price history";
         return;
        }
      g_gap = InpGap * range;
      g_stop = InpStop * range;
      g_trail = InpTrail * range;
      g_buy = ToTick(q.ask + g_gap);
      g_sell = ToTick(q.bid - g_gap);
      g_waiting = true;
      g_note = "waiting for an entry line";
      Save();
     }
   else if(q.ask >= g_buy || q.bid <= g_sell)
     {
      bool buy = q.ask >= g_buy;
      if(g_trend == 0 || buy == (g_trend > 0))
         Open(buy, q);
      else
         StopWaiting("line hit against the trend: starting again");
      return;
     }
   g_buy = MathMin(g_buy, ToTick(q.ask + g_gap));            // the lines only ever move closer to price
   g_sell = MathMax(g_sell, ToTick(q.bid - g_gap));
   Line("STD buy", g_buy, clrDodgerBlue);
   Line("STD sell", g_sell, clrTomato);
  }

//--- main step ------------------------------------------------------------
void Step()
  {
   if(!IsDemo())
     {
      Alert("StraddleTrailDemo: not a demo account. Bot removed");
      ExpertRemove();
      return;
     }
   datetime now = TimeCurrent();
   if(now <= 0 || !TerminalInfoInteger(TERMINAL_CONNECTED))
      return;
   if((long)now / DAY_SEC != g_day)
     {
      g_day = (long)now / DAY_SEC;
      g_day_equity = AccountInfoDouble(ACCOUNT_EQUITY);
      Save();
     }
   RefreshNews(now);
   MqlTick q;
   if(!SymbolInfoTick(_Symbol, q) || q.bid <= 0 || q.ask <= q.bid)
      return;
   int hour = (int)((long)now / 3600 % 24);
   if(SelectMine())
     {
      ulong id = (ulong)PositionGetInteger(POSITION_IDENTIFIER);
      if(id != g_ticket)
        {
         g_ticket = id;
         Save();
        }
      if(g_waiting)
         StopWaiting("trade open");
      g_note = "trade open";
      Manage(q, hour);
     }
   else
     {
      if(g_ticket > 0)
        {
         Journal();
         g_ticket = 0;
         Save();
        }
      Wait(q, hour);
     }
  }

void Panel()
  {
   if(MQLInfoInteger(MQL_TESTER) != 0)
      return;
   Comment("StraddleTrailDemo - DEMO ONLY\n", g_note,
           g_waiting ? "\nBuy at " + DoubleToString(g_buy, 2) + ", sell at " + DoubleToString(g_sell, 2) : "",
           InpTrendDays > 0 && g_waiting ? (g_trend > 0 ? "\nTrend is up: only buys" : "\nTrend is down: only sells") : "",
           NewsLine(),
           "\nServer time ", TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS), ", GMT", (TimeTradeServer() >= TimeGMT() ? "+" : "-"),
           IntegerToString((long)MathRound(MathAbs((double)(TimeTradeServer() - TimeGMT())) / 3600.0)), " (tested on a GMT+2 winter clock)",
           "\nEquity change today: ", DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY) - g_day_equity, 2));
  }

int OnInit()
  {
   string problem = SetupProblem();
   if(problem != "")
     {
      Alert("StraddleTrailDemo did not start: ", problem);
      return INIT_FAILED;
     }
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(200);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.LogLevel(LOG_LEVEL_ERRORS);
   g_waiting    = false;
   g_trail      = Load("trail", 0);
   g_ticket     = (ulong)Load("ticket", 0);
   g_day        = (long)Load("day", 0);
   g_day_equity = Load("day_equity", 0);
   g_blocked    = (long)Load("blocked", -1);
   EventSetTimer(1);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   StopWaiting("");
   Comment("");
  }

void OnTick()  { Step(); }
void OnTimer() { Step(); Panel(); }
//+------------------------------------------------------------------+
