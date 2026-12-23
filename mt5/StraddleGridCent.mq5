//+------------------------------------------------------------------+
//| StraddleGridCent - XAUUSD grid for CENT accounts, DEMO ONLY       |
//| Simulator twin: src/straddle/simulator/bot.py                     |
//+------------------------------------------------------------------+
#property version     "1.20"
#property description "Research grid for XAUUSD on CENT accounts. Runs on DEMO accounts only."
#property description "Simulations showed no dependable profit. Use it to collect evidence, not to earn."

#include <Trade/Trade.mqh>

input group  "Grid"
input double InpLots          = 0.01;     // Lots per level
input int    InpLevels        = 10;       // Levels on each side
input double InpSpacingPct    = 0.125;    // Level spacing, % of price
input int    InpRestartSec    = 33;       // Seconds before a new grid
input group  "Exits (account cents: 100 = 1 US dollar)"
input double InpTarget        = 6.0;      // Close all at this open profit after costs
input double InpMaxLoss       = 100.0;    // Close all at this open loss after costs
input double InpDailyLoss     = 150.0;    // Stop for the day at this equity loss
input group  "Spike guard"
input bool   InpSpikeGuard    = true;     // Close all on an extreme 5-minute bar
input double InpSpikeMultiple = 4.0;      // Bar range, times average range
input int    InpSpikePeriod   = 50;       // Bars in the average
input int    InpPauseBars     = 31;       // Pause after a spike or max loss, 5-minute bars
input group  "News filter (MT5 calendar, high-impact USD news)"
input bool   InpNewsFilter    = true;     // Stop around red news
input int    InpNewsBefore    = 20;       // Minutes before the news
input int    InpNewsAfter     = 20;       // Minutes after the news
input bool   InpNewsCloseAll  = false;     // true: close open trades too; false: only start no new grid
input group  "Other"
input long   InpMagic         = 26122301; // Magic number (unique to this bot)
input bool   InpUsdAsCents    = false;    // Rehearsal: USD demo account, count each dollar as one cent

#define MAX_LOTS 0.20                     // largest size in the tested presets
#define BAR_SEC  300
#define DAY_SEC  86400

enum BotState   { WAITING, BUILDING, TRADING, CLOSING };
enum ExitReason { NONE, TARGET, SPIKE, MAX_LOSS, DAY_LIMIT, ROLLBACK, NEWS };

struct Book
  {
   int               positions;
   int               orders;
   double            net;                 // open profit + swap - round-trip commission
   bool              costs_known;         // false until every entry commission has been read
  };

CTrade     trade;
BotState   g_state      = WAITING;
ExitReason g_reason     = NONE;
datetime   g_wake       = 0;
long       g_day        = 0;
double     g_day_equity = 0;
double     g_start_bal  = 0;
int        g_failures   = 0;
ulong      g_retry_at   = 0;
ulong      g_com_id[];
double     g_com_value[];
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
   string currency = AccountInfoString(ACCOUNT_CURRENCY);
   StringToUpper(currency);
   if(currency != "USC" && !(InpUsdAsCents && currency == "USD"))
      return "this is the cent version and needs a US-cent account (USC). This account uses " + currency;
   if(StringFind(_Symbol, "XAU") < 0 && StringFind(_Symbol, "GOLD") < 0)
      return "attach the bot to a gold chart (XAUUSD)";
   // Brokers define a "cent lot" differently, so measure it: a $1 gold move on one lot must be worth 100 cents.
   double value = 0;
   if(!OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, 1.0, 4000.0, 4001.0, value))
      return "could not read the value of one lot. Wait for prices to load, then attach the bot again";
   if(MathAbs(value - 100.0) > 1.0)
      return "one lot earns " + DoubleToString(value, 2) + " cents per $1 gold move here, not 100. The limits would be wrong";
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(InpLots > MAX_LOTS + 1e-9 || InpLots < SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN) - 1e-9
      || step <= 0 || MathAbs(InpLots / step - MathRound(InpLots / step)) > 1e-6)
      return "lots must fit the broker's steps and be at most 0.20";
   if(InpLevels < 1 || InpLevels > 10 || InpSpacingPct < 0.02 || InpRestartSec < 1 || InpPauseBars < 1)
      return "a grid setting is out of range";
   if(InpTarget <= 0 || InpMaxLoss <= 0 || InpDailyLoss <= 0)
      return "the target and both loss limits must be above zero";
   if(InpSpikeGuard && (InpSpikeMultiple <= 1 || InpSpikePeriod < 5))
      return "a spike-guard setting is out of range";
   if(InpNewsFilter && (InpNewsBefore < 0 || InpNewsAfter < 0 || InpNewsBefore > 240 || InpNewsAfter > 240))
      return "the news minutes must be between 0 and 240";
   long limit = AccountInfoInteger(ACCOUNT_LIMIT_ORDERS);
   if(limit > 0 && limit < 2 * InpLevels)
      return "the broker allows too few pending orders";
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

bool NewsBlocks(const datetime now)
  {
   if(!NewsOn())
      return false;
   if(!g_news_ok)
      return true;                                           // unknown news: do not open a grid
   datetime end = NewsEnd(now);
   if(end == 0)
      return false;
   g_wake = end;
   Save();
   return true;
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
   return "SGC_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + _Symbol + "_" + IntegerToString(InpMagic) + "_" + name;
  }

double Load(const string name, const double other)
  {
   double v;
   return GlobalVariableGet(Key(name), v) ? v : other;
  }

void Save()
  {
   GlobalVariableSet(Key("state"), (double)g_state);
   GlobalVariableSet(Key("reason"), (double)g_reason);
   GlobalVariableSet(Key("wake"), (double)g_wake);
   GlobalVariableSet(Key("day"), (double)g_day);
   GlobalVariableSet(Key("day_equity"), g_day_equity);
   GlobalVariableSet(Key("start_bal"), g_start_bal);
   GlobalVariablesFlush();
  }

//--- reading the account ------------------------------------------------
bool EntryCommission(const ulong id, double &value)
  {
   for(int i = ArraySize(g_com_id) - 1; i >= 0; i--)
      if(g_com_id[i] == id)
        {
         value = g_com_value[i];
         return true;
        }
   if(!HistorySelectByPosition(id))
      return false;
   bool found = false;
   value = 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong d = HistoryDealGetTicket(i);
      if(d > 0 && HistoryDealGetInteger(d, DEAL_ENTRY) == DEAL_ENTRY_IN)
        {
         value += HistoryDealGetDouble(d, DEAL_COMMISSION) + HistoryDealGetDouble(d, DEAL_FEE);
         found = true;
        }
     }
   if(found)
     {
      int n = ArraySize(g_com_id);
      ArrayResize(g_com_id, n + 1, 32);
      ArrayResize(g_com_value, n + 1, 32);
      g_com_id[n] = id;
      g_com_value[n] = value;
     }
   return found;
  }

bool SelectMyPosition(const int i)
  {
   return PositionGetTicket(i) > 0 && PositionGetInteger(POSITION_MAGIC) == InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol;
  }

ulong MyOrder(const int i)
  {
   ulong t = OrderGetTicket(i);
   return t > 0 && OrderGetInteger(ORDER_MAGIC) == InpMagic && OrderGetString(ORDER_SYMBOL) == _Symbol ? t : 0;
  }

void ReadBook(Book &b)
  {
   b.positions = 0;
   b.orders = 0;
   b.net = 0;
   b.costs_known = true;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      if(!SelectMyPosition(i))
         continue;
      b.positions++;
      b.net += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
      double com = 0;
      if(EntryCommission((ulong)PositionGetInteger(POSITION_IDENTIFIER), com))
         b.net += 2.0 * com;               // commission is negative: reserve it for the exit as well
      else
         b.costs_known = false;
     }
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(MyOrder(i) > 0)
         b.orders++;
  }

// True range of the current 5-minute bar over the average of the completed bars before it; -1 if unknown.
double SpikeRatio()
  {
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = InpSpikePeriod + 2;
   if(CopyRates(_Symbol, PERIOD_M5, 0, n, r) != n)
      return -1;
   double sum = 0, tr = 0;
   for(int i = 1; i < n; i++)
     {
      tr = MathMax(r[i].high, r[i - 1].close) - MathMin(r[i].low, r[i - 1].close);
      if(i < n - 1)
         sum += tr;
     }
   return sum > 0 ? tr / (sum / InpSpikePeriod) : -1;
  }

bool DayLossReached()
  {
   return AccountInfoDouble(ACCOUNT_EQUITY) - g_day_equity <= -InpDailyLoss;
  }

datetime NextDay(const datetime now)  { return (datetime)(((long)now / DAY_SEC + 1) * DAY_SEC); }
datetime PauseEnd(const datetime now) { return (datetime)(((long)now / BAR_SEC + InpPauseBars) * BAR_SEC); }

//--- closing --------------------------------------------------------------
void BeginClose(const ExitReason why, const double net)
  {
   PrintFormat("Closing grid: %s, open P/L after costs %.2f", EnumToString(why), net);
   g_state = CLOSING;
   g_reason = why;
   g_retry_at = 0;
   Save();
   ContinueClose();
  }

void ContinueClose()
  {
   if(GetTickCount64() < g_retry_at)
      return;
   bool ok = true;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
      if(SelectMyPosition(i))
         ok = trade.PositionClose((ulong)PositionGetInteger(POSITION_TICKET)) && ok;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong t = MyOrder(i);
      if(t > 0)
         ok = trade.OrderDelete(t) && ok;
     }
   Book b;
   ReadBook(b);
   if(b.positions + b.orders > 0)
     {
      g_retry_at = GetTickCount64() + (ok ? 250 : 5000);      // e.g. the market is closed: keep trying
      return;
     }
   datetime now = TimeCurrent();
   if(g_reason == TARGET)
      g_wake = now + InpRestartSec;
   else if(g_reason == DAY_LIMIT)
      g_wake = NextDay(now);
   else if(g_reason == ROLLBACK)
      g_wake = now + 60 * MathMin(MathMax(g_failures, 1), 15);
   else if(g_reason == NEWS) g_wake = NewsEnd(now) > 0 ? NewsEnd(now) : now;   // news
   else
      g_wake = PauseEnd(now);
   Journal(now, AccountInfoDouble(ACCOUNT_BALANCE) - g_start_bal);
   g_state = WAITING;
   ArrayResize(g_com_id, 0);
   ArrayResize(g_com_value, 0);
   Save();
  }

void Journal(const datetime now, const double net)
  {
   PrintFormat("Grid closed: %s, net %.2f, next grid from %s", EnumToString(g_reason), net, TimeToString(g_wake, TIME_DATE | TIME_SECONDS));
   int f = FileOpen("StraddleGridCent_grids.csv", FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_SHARE_READ, ',');
   if(f == INVALID_HANDLE)
      return;
   if(FileSize(f) == 0)
      FileWrite(f, "closed", "reason", "net", "balance", "next_grid");
   FileSeek(f, 0, SEEK_END);
   FileWrite(f, TimeToString(now, TIME_DATE | TIME_SECONDS), EnumToString(g_reason), DoubleToString(net, 2),
             DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2), TimeToString(g_wake, TIME_DATE | TIME_SECONDS));
   FileClose(f);
  }

//--- opening --------------------------------------------------------------
double ToTick(const double price)
  {
   double t = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   return NormalizeDouble(MathRound(price / t) * t, _Digits);
  }

bool PlaceStop(const bool buy, const double price, const int level)
  {
   if(!IsDemo())                                             // checked again before every single order
      return false;
   string tag = (buy ? "SGC B" : "SGC S") + IntegerToString(level);
   bool sent = buy ? trade.BuyStop(InpLots, price, _Symbol, 0, 0, ORDER_TIME_GTC, 0, tag)
                   : trade.SellStop(InpLots, price, _Symbol, 0, 0, ORDER_TIME_GTC, 0, tag);
   uint code = trade.ResultRetcode();
   return sent && (code == TRADE_RETCODE_DONE || code == TRADE_RETCODE_PLACED);
  }

void TryBuild(const datetime now)
  {
   MqlTick q;
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED) || !AccountInfoInteger(ACCOUNT_TRADE_EXPERT))
      return;
   if(!SymbolInfoTick(_Symbol, q) || q.bid <= 0 || q.ask <= q.bid || now - q.time > 30)
      return;                                                // no live gold price: market closed
   if(NewsBlocks(now)) return;                               // news
   if(DayLossReached())
     {
      g_wake = NextDay(now);
      Save();
      return;
     }
   if(InpSpikeGuard)
     {
      double ratio = SpikeRatio();
      if(ratio < 0)
         return;                                             // history still loading
      if(ratio >= InpSpikeMultiple)
        {
         Print("Spike in progress: no new grid yet");
         g_wake = PauseEnd(now);
         Save();
         return;
        }
     }
   double margin = 0;
   if(!OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, InpLots * InpLevels, q.ask, margin)
      || margin > 0.5 * AccountInfoDouble(ACCOUNT_MARGIN_FREE))
     {
      Print("Not enough free margin for one full side of the grid (at most half may be used). Waiting 10 minutes");
      g_wake = now + 600;
      Save();
      return;
     }
   g_start_bal = AccountInfoDouble(ACCOUNT_BALANCE);
   g_state = BUILDING;
   Save();
   double mid = (q.bid + q.ask) / 2.0;
   double gap = ToTick(mid * InpSpacingPct / 100.0);
   bool ok = true;
   for(int k = 1; k <= InpLevels && ok; k++)
      ok = PlaceStop(true, ToTick(mid + k * gap), k) && PlaceStop(false, ToTick(mid - k * gap), k);
   if(!ok)                                                   // never trade half a grid
     {
      g_failures++;
      PrintFormat("Grid incomplete (%s). Removing it", trade.ResultRetcodeDescription());
      BeginClose(ROLLBACK, 0);
      return;
     }
   g_failures = 0;
   g_state = TRADING;
   Save();
   PrintFormat("Grid placed: centre %.2f, spacing %.2f", mid, gap);
  }

//--- main step ------------------------------------------------------------
void Watch(const datetime now)
  {
   Book b;
   ReadBook(b);
   if(b.positions + b.orders == 0)                            // removed by hand or by the broker
     {
      Print("Grid is gone without the bot closing it. Starting again after the pause");
      g_wake = PauseEnd(now);
      g_state = WAITING;
      Save();
      return;
     }
   if(b.positions > 0)
     {
      if(b.costs_known && b.net >= InpTarget - 1e-6)
        {
         BeginClose(TARGET, b.net);
         return;
        }
      if(DayLossReached())
        {
         BeginClose(DAY_LIMIT, b.net);
         return;
        }
      if(b.net <= -InpMaxLoss)
        {
         BeginClose(MAX_LOSS, b.net);
         return;
        }
     }
   if(InpSpikeGuard && SpikeRatio() >= InpSpikeMultiple)
      BeginClose(SPIKE, b.net);
   if(g_state == TRADING && (InpNewsCloseAll || b.positions == 0) && NewsEnd(now) > 0) BeginClose(NEWS, b.net);   // news
  }

void Step()
  {
   if(!IsDemo())
     {
      Alert("StraddleGridCent: not a demo account. Bot removed");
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
   RefreshNews(now);                                         // news
   if(g_state == CLOSING)
      ContinueClose();
   else if(g_state == TRADING)
      Watch(now);
   else if(now >= g_wake)
      TryBuild(now);
   if(!MQLInfoInteger(MQL_TESTER))
      Comment("StraddleGridCent - DEMO ONLY\nState: ", EnumToString(g_state),
              "\nLast exit: ", EnumToString(g_reason),
              NewsLine(),                                    // news
              "\nEquity change today: ", DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY) - g_day_equity, 2),
              g_state == WAITING ? "\nNext grid from: " + TimeToString(g_wake, TIME_DATE | TIME_SECONDS) : "");
  }

int OnInit()
  {
   string problem = SetupProblem();
   if(problem != "")
     {
      Alert("StraddleGridCent did not start: ", problem);
      return INIT_FAILED;
     }
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(200);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.LogLevel(LOG_LEVEL_ERRORS);
   g_state      = (BotState)(int)Load("state", WAITING);
   g_reason     = (ExitReason)(int)Load("reason", NONE);
   g_wake       = (datetime)(long)Load("wake", 0);
   g_day        = (long)Load("day", 0);
   g_day_equity = Load("day_equity", 0);
   g_start_bal  = Load("start_bal", AccountInfoDouble(ACCOUNT_BALANCE));
   Book b;
   ReadBook(b);
   bool holding = b.positions + b.orders > 0;
   if(g_state == BUILDING || (g_state == WAITING && holding))  // interrupted while placing, or left over: clear it
     {
      Print("Found an unfinished grid. Removing it");
      g_state = CLOSING;
      g_reason = ROLLBACK;
     }
   EventSetTimer(1);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   Comment("");
  }

void OnTick()  { Step(); }
void OnTimer() { Step(); }
//+------------------------------------------------------------------+
