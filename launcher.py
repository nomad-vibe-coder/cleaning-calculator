import http.server
import io
import json
import os
import socket
import sys
import threading
import traceback
import urllib.request
import webbrowser
from functools import partial

try:
    import openpyxl
except Exception:
    openpyxl = None

YANDEX_PUBLIC_KEY = "https://disk.yandex.ru/i/3_v-iqthrUkTNQ"


def resource_dir():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def fetch_yandex_xlsx():
    api = "https://cloud-api.yandex.net/v1/disk/public/resources/download?public_key=" + urllib.request.quote(YANDEX_PUBLIC_KEY, safe="")
    req = urllib.request.Request(api, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        meta = json.loads(resp.read().decode("utf-8"))
    href = meta.get("href")
    if not href:
        raise RuntimeError("Не удалось получить ссылку на файл из Яндекс Диска")
    req2 = urllib.request.Request(href, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req2, timeout=30) as resp:
        return resp.read()


def parse_xlsx_bytes(data):
    if openpyxl is None:
        raise RuntimeError("openpyxl недоступен в сборке")
    wb = openpyxl.load_workbook(io.BytesIO(data))
    out = {}
    for name in wb.sheetnames:
        ws = wb[name]
        headers = [c.value for c in ws[1]]
        rows = []
        for r in ws.iter_rows(min_row=2, values_only=True):
            if all(v is None or str(v).strip() == "" for v in r):
                continue
            row = {}
            for i, h in enumerate(headers):
                key = str(h) if h is not None else f"col_{i+1}"
                val = r[i] if i < len(r) else None
                if isinstance(val, (int, float, str)) or val is None:
                    row[key] = val
                else:
                    row[key] = str(val)
            rows.append(row)
        out[name] = rows
    return out


def make_handler(base_dir):
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=base_dir, **kwargs)

        def log_message(self, fmt, *args):
            try:
                sys.stderr.write("%s - - [%s] %s\n" % (self.address_string(), self.log_date_time_string(), fmt % args))
            except Exception:
                pass

        def _send_json(self, status, payload):
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path.split("?", 1)[0] == "/api/update-data":
                try:
                    data = fetch_yandex_xlsx()
                    parsed = parse_xlsx_bytes(data)
                    self._send_json(200, {"ok": True, "data": parsed, "source": YANDEX_PUBLIC_KEY})
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            return super().do_GET()

    return Handler


def main():
    try:
        base = resource_dir()
        os.chdir(base)
        port = find_free_port()
        handler = make_handler(base)
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)

        url = f"http://127.0.0.1:{port}/index.html"
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()

        # Avoid crashes in PyInstaller --noconsole where stdout/stderr may be None
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")
        try:
            sys.stdout.write(f"Cleaning Calculator running at {url}\n")
            sys.stdout.write("Close this window to stop the app.\n")
            sys.stdout.flush()
        except Exception:
            pass
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            httpd.server_close()
    except Exception as e:
        log = os.path.join(os.environ.get("TEMP", "."), "cleaning_calculator_error.log")
        with open(log, "w", encoding="utf-8") as f:
            traceback.print_exception(e, file=f)
        raise


if __name__ == '__main__':
    main()
