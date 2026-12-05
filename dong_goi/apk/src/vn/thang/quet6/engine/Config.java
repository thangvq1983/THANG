package vn.thang.quet6.engine;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Cấu hình – giá trị mặc định giống hệt quet6/config.yaml của bản máy tính. */
public final class Config {
    // api
    public String baseUrl = "https://fapi.binance.com";
    public String fallbackUrl = "https://www.binance.com";
    public int timeoutMs = 15000;
    public int retries = 5;
    public long pauseMs = 50;
    public double weightPct = 70;
    public int threads = 4;
    // lọc
    public boolean scanAll = true;          // true: quét TOÀN BỘ cặp USDT perpetual; false: chỉ top tăng + top giảm 24h
    public double minVolume = 0;            // volume 24h tối thiểu (USDT); 0 = không lọc
    public double lowVolWarn = 5000000;     // cảnh báo "volume thấp" (dễ trượt giá) dưới mức này
    public int topGainers = 30;
    public int topLosers = 30;
    public List<String> always = new ArrayList<String>();
    public boolean cryptoOnly = true;
    // chỉ báo
    public int candles = 200;
    public int rsiN = 14;
    public int atrN = 14;
    public int macdFast = 12, macdSlow = 26, macdSignal = 9;
    public int swingK = 3;
    public int divLookback = 60;
    public int bosRecent = 3;
    public int volAvg = 20;
    // chấm điểm
    public boolean trendBothFrames = true;
    public double zoneAtr = 1.0;
    public int oiHours = 4;
    public double oiMinPct = 1.0;
    public double priceMinPct = 0.5;
    public double fundingShort = 0.05;
    public double fundingLong = -0.05;
    public double entryZoneAtr = 0.25;
    public double slPadAtr = 0.5;
    public double minRR = 2.0;
    public double tpMinR = 1.0;
    // kế hoạch lệnh (đã kiểm chứng 6 tháng – backtest/KET_QUA_6TC.md)
    public double slWiden = 1.5;            // cắt lỗ rộng hơn 1.5 lần khoảng gốc (swing + 0.5 ATR)
    public double tp1R = 1.0;               // TP1 = 1R: chốt tp1Part%, dời cắt lỗ về giá vào
    public double tp2R = 2.0;               // TP2 = 2R
    public double tp1Part = 50;
    public double slFarWarnPct = 8;         // cảnh báo SL xa
    public double slSkipPct = 25;           // BỎ QUA khi SL quá xa
    public double volSkip = 1000000;        // BỎ QUA khi volume 24h dưới mức này
    public int maxLeverage = 20;
    public double liqGap = 2;               // đòn bẩy sao cho giá thanh lý xa hơn liqGap lần khoảng cắt lỗ
    public int expiryHours = 2;
    public int minScore = 4;
    // coin tăng nóng
    public double hotPct = 30;
    public double hotDangerFunding = -0.3;
    public double hotHighFunding = 0.05;
    public double hotMinVolume = 20e6;
    public double hotOiRise = 10;
    public double btcRise4h = 2;
    // vốn
    public double capital = 1000;
    public double riskPct = 1.0;
    // điện thoại
    public int intervalMin = 30;
    public int notifyScore = 5;
    public boolean wifiOnly = false;
    public double notifyRepeatHours = 4;

    public Config() {
        always.add("BTCUSDT");
        always.add("ETHUSDT");
    }

    /** Các mục người dùng chỉnh được trên điện thoại. */
    public Map<String, Object> toMap() {
        Map<String, Object> m = new LinkedHashMap<String, Object>();
        m.put("capital", capital);
        m.put("riskPct", riskPct);
        m.put("scanAll", scanAll);
        m.put("minVolume", minVolume);
        m.put("minScore", minScore);
        m.put("notifyScore", notifyScore);
        m.put("intervalMin", intervalMin);
        m.put("wifiOnly", wifiOnly);
        m.put("topGainers", topGainers);
        m.put("topLosers", topLosers);
        m.put("fundingShort", fundingShort);
        m.put("fundingLong", fundingLong);
        m.put("minRR", minRR);
        m.put("hotPct", hotPct);
        m.put("notifyRepeatHours", notifyRepeatHours);
        return m;
    }

    /** Đọc lại cấu hình; giá trị sai/ngoài khoảng bị bỏ qua (giữ mặc định). */
    public static Config fromMap(Map<String, Object> m) {
        Config c = new Config();
        if (m == null) return c;
        c.capital = pick(m, "capital", c.capital, 1, 1e12);
        c.riskPct = pick(m, "riskPct", c.riskPct, 0.01, 100);
        c.minVolume = pick(m, "minVolume", c.minVolume, 0, 1e13);
        c.minScore = (int) pick(m, "minScore", c.minScore, 0, 6);
        c.notifyScore = (int) pick(m, "notifyScore", c.notifyScore, 1, 7);
        c.intervalMin = (int) pick(m, "intervalMin", c.intervalMin, 15, 1440);
        c.topGainers = (int) pick(m, "topGainers", c.topGainers, 0, 300);
        c.topLosers = (int) pick(m, "topLosers", c.topLosers, 0, 300);
        c.fundingShort = pick(m, "fundingShort", c.fundingShort, -5, 5);
        c.fundingLong = pick(m, "fundingLong", c.fundingLong, -5, 5);
        c.minRR = pick(m, "minRR", c.minRR, 0.1, 20);
        c.hotPct = pick(m, "hotPct", c.hotPct, 1, 10000);
        c.notifyRepeatHours = pick(m, "notifyRepeatHours", c.notifyRepeatHours, 0, 168);
        Object sa = m.get("scanAll");
        if (sa instanceof Boolean) c.scanAll = (Boolean) sa;
        else if (Json.num(m.get("minVolume")) == 20000000) c.minVolume = 0;   // cài đặt của bản 1.0.0 (mặc định cũ)
        Object w = m.get("wifiOnly");
        if (w instanceof Boolean) c.wifiOnly = (Boolean) w;
        return c;
    }

    private static double pick(Map<String, Object> m, String k, double def, double lo, double hi) {
        double v = Json.num(m.get(k));
        if (Double.isNaN(v) || v < lo || v > hi) return def;
        return v;
    }
}
