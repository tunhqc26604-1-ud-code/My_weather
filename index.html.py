import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
from threading import Timer
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen
import webbrowser


API_URL = "https://eth.cnnd.vn/api-weather.htm"
DEFAULT_LOCATION = "Hà Nội"

PAGE = """<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#101a30">
  <title>Dự báo thời tiết Việt Nam</title>
  <style>
    :root {
      color-scheme: dark;
      --ink: #f5f7ff;
      --muted: #aab6d0;
      --line: #ffffff20;
      --panel: #ffffff0d;
      --cyan: #86e4f4;
      --gold: #ffd88a;
    }
    * { box-sizing: border-box; }
    body {
      min-height: 100vh;
      margin: 0;
      color: var(--ink);
      background:
        radial-gradient(ellipse at 12% 0%, #274d79 0, transparent 38rem),
        radial-gradient(ellipse at 100% 20%, #41427a 0, transparent 34rem),
        #101a30;
      font: 15px/1.55 "Segoe UI", Arial, sans-serif;
    }
    .shell { width: min(1120px, calc(100% - 36px)); margin: 0 auto; padding: 38px 0 56px; }
    header { display: flex; justify-content: space-between; align-items: flex-end; gap: 24px; margin-bottom: 28px; }
    .eyebrow { color: var(--cyan); font-size: 12px; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; }
    h1 { margin: 6px 0 0; font-size: clamp(28px, 5vw, 42px); letter-spacing: -.04em; }
    .intro { max-width: 430px; margin: 0; color: var(--muted); }
    .search {
      display: flex; gap: 10px; padding: 8px; border: 1px solid var(--line);
      border-radius: 16px; background: #0e1729bb; box-shadow: 0 14px 40px #0002;
    }
    input, button, select { font: inherit; }
    input {
      width: min(320px, 54vw); padding: 10px 12px; color: var(--ink);
      border: 0; outline: 0; background: transparent;
    }
    button {
      padding: 10px 18px; color: #142037; font-weight: 700; cursor: pointer;
      border: 0; border-radius: 11px; background: linear-gradient(135deg, #a4eff5, #9fb6ff);
    }
    button:disabled { cursor: wait; opacity: .65; }
    .toolbar { display: flex; justify-content: space-between; align-items: center; gap: 16px; margin: 24px 0 14px; }
    .toolbar label { color: var(--muted); }
    select {
      margin-left: 8px; padding: 9px 34px 9px 12px; color: var(--ink);
      border: 1px solid var(--line); border-radius: 10px; background: #17243b;
    }
    #status { min-height: 24px; color: var(--muted); }
    #status.error { color: #ffb1b1; }
    .place { margin-top: 20px; overflow: hidden; border: 1px solid var(--line); border-radius: 22px; background: var(--panel); box-shadow: 0 20px 60px #0002; }
    .place-head { display: flex; justify-content: space-between; align-items: center; gap: 18px; padding: 22px 24px 16px; }
    .place-head h2 { margin: 0; font-size: 23px; }
    .place-head p { margin: 3px 0 0; color: var(--muted); }
    .current {
      display: grid; grid-template-columns: minmax(210px, 1.15fr) minmax(0, 1fr);
      gap: 20px; margin: 0 16px 18px; padding: 20px;
      border: 1px solid #ffffff1b; border-radius: 17px;
      background: linear-gradient(120deg, #ffffff12, #ffffff06);
    }
    .now { display: flex; align-items: center; gap: 12px; }
    .now img { width: 76px; height: 76px; object-fit: contain; }
    .temp { font-size: 48px; font-weight: 300; line-height: 1; letter-spacing: -.06em; }
    .condition { margin-top: 7px; color: var(--muted); }
    .metrics { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    .metric { padding: 10px 12px; border-radius: 12px; background: #07122555; }
    .metric span { display: block; color: var(--muted); font-size: 12px; }
    .metric strong { display: block; margin-top: 3px; font-size: 15px; }
    .section-title { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; margin: 18px 22px 10px; }
    .section-title h3 { margin: 0; font-size: 16px; }
    .section-title span { color: var(--muted); font-size: 12px; }
    .days { display: grid; grid-template-columns: repeat(auto-fit, minmax(142px, 1fr)); gap: 10px; padding: 0 16px 18px; }
    .day { min-width: 0; padding: 13px; border: 1px solid var(--line); border-radius: 15px; background: #09142666; }
    .day-date { font-weight: 700; }
    .day img { display: block; width: 46px; height: 46px; margin: 8px auto; object-fit: contain; }
    .day-status { min-height: 42px; color: var(--muted); font-size: 12px; }
    .temps { display: flex; justify-content: space-between; gap: 6px; margin-top: 8px; }
    .temps strong:first-child { color: var(--gold); }
    .chance { margin-top: 5px; color: var(--cyan); font-size: 12px; }
    details { margin: 0 16px 18px; border-top: 1px solid var(--line); }
    summary { padding: 14px 6px 4px; color: var(--muted); cursor: pointer; }
    .hourly { display: flex; gap: 10px; overflow-x: auto; padding: 12px 0 8px; }
    .hour { flex: 0 0 92px; padding: 10px; text-align: center; border: 1px solid var(--line); border-radius: 12px; background: #09142666; }
    .hour img { width: 36px; height: 36px; object-fit: contain; }
    .hour span { display: block; color: var(--muted); font-size: 12px; }
    .hour strong { display: block; margin: 2px 0; }
    .empty { padding: 36px 20px; color: var(--muted); text-align: center; }
    footer { padding-top: 24px; color: var(--muted); font-size: 12px; text-align: center; }
    footer a { color: var(--cyan); }
    @media (max-width: 700px) {
      .shell { width: min(100% - 22px, 1120px); padding-top: 25px; }
      header { display: block; }
      .intro { margin-top: 10px; }
      .search { margin-top: 18px; }
      .search button { padding: 9px 12px; }
      .toolbar { align-items: flex-start; flex-direction: column; }
      .current { grid-template-columns: 1fr; }
      .place-head { align-items: flex-start; flex-direction: column; }
    }
  </style>
</head>
<body>
  <main class="shell">
    <header>
      <div>
        <div class="eyebrow">Weather · Vietnam</div>
        <h1>Dự báo thời tiết</h1>
      </div>
      <p class="intro">Theo dõi thời tiết hiện tại và dự báo từng ngày theo tỉnh, thành phố.</p>
    </header>
    <form class="search" id="search-form">
      <input id="location" value="Hà Nội" aria-label="Tên tỉnh hoặc thành phố" placeholder="Nhập tỉnh / thành phố">
      <button id="search-button" type="submit">Tra cứu</button>
    </form>
    <div class="toolbar">
      <div id="status" role="status">Đang tải dự báo...</div>
      <label for="date-filter">Ngày dự báo
        <select id="date-filter" aria-label="Lọc theo ngày"><option value="all">Tất cả ngày</option></select>
      </label>
    </div>
    <section id="results" aria-live="polite"></section>
    <footer>Nguồn dữ liệu: <a href="https://eth.cnnd.vn/" target="_blank" rel="noopener">eth.cnnd.vn</a></footer>
  </main>
  <script>
    const form = document.getElementById("search-form");
    const locationInput = document.getElementById("location");
    const button = document.getElementById("search-button");
    const statusBox = document.getElementById("status");
    const results = document.getElementById("results");
    const dateFilter = document.getElementById("date-filter");
    let weatherData = [];

    function text(value, fallback = "—") {
      return value === undefined || value === null || value === "" ? fallback : String(value);
    }
    function dateKey(value) {
      return value ? String(value).slice(0, 10) : "";
    }
    function dateLabel(value, options = { weekday: "long", day: "numeric", month: "long" }) {
      const key = dateKey(value);
      if (!key) return "Ngày chưa xác định";
      const date = new Date(key + "T12:00:00");
      return new Intl.DateTimeFormat("vi-VN", options).format(date);
    }
    function safeIcon(value) {
      return typeof value === "string" && value.startsWith("https://") ? value : "";
    }
    function add(tag, className, content, parent) {
      const element = document.createElement(tag);
      if (className) element.className = className;
      if (content !== undefined && content !== null) element.textContent = content;
      if (parent) parent.appendChild(element);
      return element;
    }
    function metric(parent, label, value) {
      const box = add("div", "metric", null, parent);
      add("span", "", label, box);
      add("strong", "", text(value), box);
    }
    function renderCurrent(place, data) {
      const current = data.current_weather || {};
      const air = data.air_quality || {};
      const box = add("div", "current", null, place);
      const now = add("div", "now", null, box);
      const icon = safeIcon(current.status_icon);
      if (icon) {
        const image = add("img", "", null, now);
        image.src = icon;
        image.alt = text(current.status, "Thời tiết hiện tại");
      }
      const summary = add("div", "", null, now);
      add("div", "temp", text(current.temperature, text(data.high)) + "°", summary);
      add("div", "condition", text(current.status), summary);
      const metrics = add("div", "metrics", null, box);
      metric(metrics, "Cảm giác như", current.real_feel ? current.real_feel + "°C" : "—");
      metric(metrics, "Độ ẩm", current.humidity);
      metric(metrics, "Mưa", current.precipitations);
      const wind = current.wind || {};
      metric(metrics, "Gió", wind.index ? wind.index + text(wind.unit, " km/h") : "—");
      metric(metrics, "Chất lượng không khí", air.index ? "AQI " + air.index + " · " + text(air.status) : text(current.air_quality));
      metric(metrics, "Cập nhật", current.hour ? current.hour + " giờ" : dateLabel(current.date, { hour: "2-digit", minute: "2-digit" }));
    }
    function renderForecast(place, data) {
      const forecast = Array.isArray(data.forecast) ? data.forecast : [];
      const heading = add("div", "section-title", null, place);
      add("h3", "", "Dự báo theo ngày", heading);
      add("span", "", forecast.length + " ngày", heading);
      const days = add("div", "days", null, place);
      forecast.forEach((day) => {
        const card = add("article", "day", null, days);
        card.dataset.date = dateKey(day.date);
        add("div", "day-date", dateLabel(day.date), card);
        const icon = safeIcon(day.status_icon);
        if (icon) {
          const image = add("img", "", null, card);
          image.src = icon;
          image.alt = text(day.status, "Biểu tượng thời tiết");
          image.loading = "lazy";
        }
        add("div", "day-status", text(day.status), card);
        const temps = add("div", "temps", null, card);
        add("strong", "", text(day.high) + "°", temps);
        add("span", "", text(day.low) + "°", temps);
        add("div", "chance", "Khả năng mưa: " + text(day.predictability), card);
      });

      const hourlyData = Array.isArray(data.hourly_temperature) ? data.hourly_temperature : [];
      const details = add("details", "", null, place);
      const summary = add("summary", "", "Xem dự báo theo giờ", details);
      summary.addEventListener("click", () => {
        if (!details.dataset.loaded) {
          renderHourly(details, hourlyData);
          details.dataset.loaded = "true";
        }
      });
    }
    function renderHourly(parent, hours) {
      const list = add("div", "hourly", null, parent);
      hours.forEach((hour) => {
        const card = add("div", "hour", null, list);
        add("span", "", dateLabel(hour.date, { day: "numeric", month: "short" }), card);
        add("strong", "", text(hour.hour, "--") + ":00", card);
        const icon = safeIcon(hour.status_icon);
        if (icon) {
          const image = add("img", "", null, card);
          image.src = icon;
          image.alt = text(hour.status);
          image.loading = "lazy";
        }
        add("strong", "", text(hour.temperature) + "°", card);
        add("span", "", text(hour.status), card);
      });
    }
    function render() {
      results.replaceChildren();
      const selectedDate = dateFilter.value;
      let visiblePlaces = 0;
      weatherData.forEach((data) => {
        const forecast = Array.isArray(data.forecast) ? data.forecast : [];
        const visibleForecast = selectedDate === "all"
          ? forecast
          : forecast.filter((day) => dateKey(day.date) === selectedDate);
        if (selectedDate !== "all" && visibleForecast.length === 0) return;
        visiblePlaces += 1;
        const place = add("article", "place", null, results);
        const header = add("div", "place-head", null, place);
        const heading = add("div", "", null, header);
        add("h2", "", text(data.current_weather?.location || data.location || data.address), heading);
        add("p", "", text(data.current_weather?.address || data.address), heading);
        const currentDate = data.current_weather?.date || data.date;
        add("p", "", "Hôm nay · " + dateLabel(currentDate), header);
        renderCurrent(place, data);
        renderForecast(place, { ...data, forecast: visibleForecast });
      });
      if (!visiblePlaces) add("div", "empty", "Không có dự báo cho ngày đã chọn.", results);
    }
    function updateDateOptions() {
      const dates = new Map();
      weatherData.forEach((place) => (place.forecast || []).forEach((day) => {
        const key = dateKey(day.date);
        if (key) dates.set(key, day.date);
      }));
      const previous = dateFilter.value;
      dateFilter.replaceChildren(new Option("Tất cả ngày", "all"));
      [...dates.entries()].sort(([a], [b]) => a.localeCompare(b)).forEach(([key, value]) => {
        dateFilter.add(new Option(dateLabel(value), key));
      });
      if ([...dateFilter.options].some((option) => option.value === previous)) dateFilter.value = previous;
    }
    async function loadWeather(location) {
      const query = location.trim();
      if (!query) {
        statusBox.textContent = "Hãy nhập tên tỉnh hoặc thành phố.";
        statusBox.className = "error";
        return;
      }
      button.disabled = true;
      statusBox.className = "";
      statusBox.textContent = "Đang tải dự báo cho " + query + "...";
      try {
        const response = await fetch("/api/weather?location=" + encodeURIComponent(query));
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Không thể lấy dữ liệu thời tiết.");
        if (result.code !== 200 || !Array.isArray(result.data) || result.data.length === 0) {
          throw new Error(result.message || "Không tìm thấy dữ liệu cho địa điểm này.");
        }
        weatherData = result.data;
        updateDateOptions();
        render();
        statusBox.textContent = "Đã tìm thấy " + weatherData.length + " địa điểm · " + new Intl.DateTimeFormat("vi-VN", { dateStyle: "medium", timeStyle: "short" }).format(new Date());
      } catch (error) {
        weatherData = [];
        results.replaceChildren();
        add("div", "empty", error.message, results);
        statusBox.textContent = "Không tải được dự báo.";
        statusBox.className = "error";
      } finally {
        button.disabled = false;
      }
    }
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      loadWeather(locationInput.value);
    });
    dateFilter.addEventListener("change", render);
    loadWeather(locationInput.value);
  </script>
</body>
</html>
"""


class WeatherHandler(BaseHTTPRequestHandler):
    def send_body(self, status, content_type, body):
        body = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.send_body(200, "text/html; charset=utf-8", PAGE)
            return
        if parsed.path != "/api/weather":
            self.send_body(404, "text/plain; charset=utf-8", "Không tìm thấy trang.")
            return

        location = parse_qs(parsed.query).get("location", [DEFAULT_LOCATION])[0].strip()
        if not location:
            self.send_json(400, {"error": "Vui lòng nhập tên tỉnh hoặc thành phố."})
            return

        query = urlencode({"query": "location=" + location})
        request = Request(
            f"{API_URL}?{query}",
            headers={"User-Agent": "Mozilla/5.0 (compatible; WeatherDashboard/1.0)"},
        )
        try:
            with urlopen(request, timeout=25) as response:
                payload = response.read()
            # Validate the upstream JSON before passing it to the browser.
            json.loads(payload)
        except HTTPError as error:
            self.send_json(502, {"error": f"API thời tiết trả về HTTP {error.code}."})
        except URLError as error:
            self.send_json(502, {"error": f"Không kết nối được API thời tiết: {error.reason}"})
        except TimeoutError:
            self.send_json(504, {"error": "API thời tiết phản hồi quá thời gian chờ."})
        except json.JSONDecodeError:
            self.send_json(502, {"error": "API thời tiết trả về dữ liệu JSON không hợp lệ."})
        else:
            self.send_body(200, "application/json; charset=utf-8", payload)

    def send_json(self, status, data):
        self.send_body(
            status,
            "application/json; charset=utf-8",
            json.dumps(data, ensure_ascii=False),
        )

    def log_message(self, format_string, *args):
        print(f"[web] {self.address_string()} - {format_string % args}")


def open_chrome(url):
    candidates = [
        shutil.which("chrome"),
        shutil.which("chrome.exe"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        str(Path.home() / "AppData/Local/Google/Chrome/Application/chrome.exe"),
    ]
    chrome = next(
        (path for path in candidates if path and Path(path).is_file()),
        None,
    )
    if chrome:
        subprocess.Popen([chrome, url])
    else:
        webbrowser.open(url)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), WeatherHandler)
    address, port = server.server_address
    app_url = f"http://{address}:{port}/"
    print(f"Trang dự báo đang chạy tại {app_url} (nhấn Ctrl+C để dừng)")
    Timer(0.8, open_chrome, args=(app_url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng máy chủ dự báo.")
    finally:
        server.server_close()