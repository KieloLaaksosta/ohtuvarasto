"""Simple browser UI and HTTP API for managing Varasto instances."""

import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from urllib.parse import urlparse

from varasto import Varasto


PAGE = """<!doctype html>
<html lang="fi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Varastot</title>
  <style>
    :root { color-scheme: light; font-family: system-ui, sans-serif; color: #172033; background: #f3f6fb; }
    body { max-width: 880px; margin: 0 auto; padding: 2rem 1rem; }
    h1 { margin-bottom: .35rem; }
    .intro { color: #536078; margin-top: 0; }
    section, .warehouse { background: white; border: 1px solid #dce3ee; border-radius: 12px; padding: 1.25rem; margin: 1rem 0; }
    form { display: flex; flex-wrap: wrap; align-items: end; gap: .75rem; }
    label { display: grid; gap: .3rem; font-size: .9rem; font-weight: 600; }
    input { box-sizing: border-box; min-width: 150px; padding: .65rem; border: 1px solid #b9c5d6; border-radius: 6px; font: inherit; }
    button { border: 0; border-radius: 6px; background: #2459c4; color: white; padding: .7rem 1rem; cursor: pointer; font: inherit; }
    button:hover { background: #19469f; }
    .warehouse h3 { margin: 0 0 .35rem; }
    .level { margin: 0 0 1rem; color: #536078; }
    .actions input { min-width: 120px; }
    .actions { display: flex; flex-wrap: wrap; gap: .65rem; }
    .actions form { gap: .5rem; }
    .actions button { padding: .65rem .8rem; }
    #message { min-height: 1.5rem; color: #a12626; }
    #empty { color: #536078; }
    @media (max-width: 520px) { form, .actions form { align-items: stretch; flex-direction: column; } input { width: 100%; } }
  </style>
</head>
<body>
  <h1>Varastot</h1>
  <p class="intro">Luo varastoja ja hallitse niiden saldoja.</p>
  <section>
    <h2>Luo uusi varasto</h2>
    <form id="create-form">
      <label>Nimi <input name="name" required maxlength="100" placeholder="esim. Mehu" autocomplete="off"></label>
      <label>Tilavuus <input name="capacity" type="number" min="0.01" step="any" required placeholder="200"></label>
      <button type="submit">Luo varasto</button>
    </form>
  </section>
  <p id="message" role="status" aria-live="polite"></p>
  <h2>Varastot</h2>
  <div id="warehouses"><p id="empty">Varastoja ei vielä ole. Luo ensimmäinen yllä.</p></div>
  <script>
    const list = document.querySelector('#warehouses');
    const message = document.querySelector('#message');
    const number = value => Number(value).toLocaleString(undefined, { maximumFractionDigits: 3 });

    async function request(path, body) {
      const response = await fetch(path, {
        method: body ? 'POST' : 'GET',
        headers: body ? { 'Content-Type': 'application/json' } : {},
        body: body ? JSON.stringify(body) : undefined
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Request failed');
      return result;
    }

    async function refresh() {
      const warehouses = await request('/api/varastot');
      list.replaceChildren();
      if (!warehouses.length) {
        const empty = document.createElement('p');
        empty.id = 'empty';
        empty.textContent = 'Varastoja ei vielä ole. Luo ensimmäinen yllä.';
        list.append(empty);
        return;
      }
      for (const warehouse of warehouses) {
        const card = document.createElement('section');
        card.className = 'warehouse';
        const title = document.createElement('h3');
        title.textContent = warehouse.name;
        const level = document.createElement('p');
        level.className = 'level';
        level.textContent = `Saldo ${number(warehouse.saldo)} / ${number(warehouse.capacity)}`;
        const actions = document.createElement('div');
        actions.className = 'actions';
        for (const [action, label] of [['lisaa', 'Lisää'], ['ota', 'Ota']]) {
          const form = document.createElement('form');
          const inputLabel = document.createElement('label');
          inputLabel.textContent = `${label} määrä`;
          const input = document.createElement('input');
          input.type = 'number'; input.min = '0.01'; input.step = 'any'; input.required = true;
          input.setAttribute('aria-label', `${label} määrä varastoon ${warehouse.name}`);
          const button = document.createElement('button');
          button.type = 'submit'; button.textContent = label;
          inputLabel.append(input);
          form.append(inputLabel, button);
          form.addEventListener('submit', async event => {
            event.preventDefault();
            await run(async () => {
              const result = await request(`/api/varastot/${warehouse.id}/${action}`, { amount: input.value });
              if (action === 'ota') message.textContent = `Varastosta ${warehouse.name} otettiin ${number(result.removed)}.`;
              else message.textContent = `Varastoon ${warehouse.name} lisättiin tavaraa.`;
              await refresh();
            });
          });
          actions.append(form);
        }
        card.append(title, level, actions);
        list.append(card);
      }
    }

    async function run(operation) {
      message.textContent = '';
      try { await operation(); }
      catch (error) { message.textContent = error.message; }
    }

    document.querySelector('#create-form').addEventListener('submit', async event => {
      event.preventDefault();
      const form = event.currentTarget;
      await run(async () => {
        await request('/api/varastot', {
          name: form.elements.name.value,
          capacity: form.elements.capacity.value
        });
        form.reset();
        message.textContent = 'Varasto luotu.';
        await refresh();
      });
    });

    refresh().catch(error => { message.textContent = error.message; });
  </script>
</body>
</html>"""


class WarehouseService:
    """Thread-safe in-memory collection of named warehouses."""

    def __init__(self):
        self._warehouses = {}
        self._next_id = 1
        self._lock = Lock()

    def list(self):
        with self._lock:
            return [
                self._serialize(identifier, name, stock)
                for identifier, (name, stock) in self._warehouses.items()
            ]

    def create(self, name, capacity):
        name = name.strip() if isinstance(name, str) else ""
        capacity = self._positive_number(capacity, "Capacity")
        if not name:
            raise ValueError("Name is required")
        with self._lock:
            identifier = self._next_id
            self._next_id += 1
            self._warehouses[identifier] = (name, Varasto(capacity))
            stock = self._warehouses[identifier][1]
            return self._serialize(identifier, name, stock)

    def change(self, identifier, action, amount):
        amount = self._positive_number(amount, "Amount")
        with self._lock:
            warehouse = self._warehouses.get(identifier)
            if warehouse is None:
                raise KeyError("Warehouse not found")
            return self._change_stock(identifier, warehouse, action, amount)

    def _change_stock(self, identifier, warehouse, action, amount):
        name, stock = warehouse
        if action == "lisaa":
            stock.lisaa_varastoon(amount)
            return {"warehouse": self._serialize(identifier, name, stock)}
        if action == "ota":
            removed = stock.ota_varastosta(amount)
            return {
                "removed": removed,
                "warehouse": self._serialize(identifier, name, stock),
            }
        raise KeyError("Unknown action")

    @staticmethod
    def _positive_number(value, label):
        try:
            number = float(value)
        except (TypeError, ValueError) as error:
            raise ValueError(f"{label} must be a number") from error
        if not math.isfinite(number) or number <= 0:
            raise ValueError(f"{label} must be greater than zero")
        return number

    @staticmethod
    def _serialize(identifier, name, stock):
        return {
            "id": identifier,
            "name": name,
            "capacity": stock.tilavuus,
            "saldo": stock.saldo,
        }


def make_handler(service):
    # BaseHTTPRequestHandler requires these uppercase method names.
    # pylint: disable=invalid-name, arguments-differ
    # pylint: disable=too-many-statements
    class VarastoHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/":
                self._send(
                    200, PAGE.encode("utf-8"), "text/html; charset=utf-8"
                )
            elif path == "/api/varastot":
                self._json(200, service.list())
            else:
                self._json(404, {"error": "Not found"})

        # pylint: disable=too-many-statements
        def do_POST(self):
            path = urlparse(self.path).path
            try:
                self._dispatch_post(path, self._read_json())
            except KeyError as error:
                self._json(404, {"error": str(error).strip("'")})
            except ValueError as error:
                self._json(400, {"error": str(error)})

        def _dispatch_post(self, path, payload):
            if path == "/api/varastot":
                warehouse = service.create(
                    payload.get("name"), payload.get("capacity")
                )
                self._json(201, warehouse)
                return
            parts = path.strip("/").split("/")
            if len(parts) != 4 or parts[:2] != ["api", "varastot"]:
                self._json(404, {"error": "Not found"})
                return
            self._change_warehouse(parts, payload)

        def _change_warehouse(self, parts, payload):
            try:
                identifier = int(parts[2])
            except ValueError:
                self._json(404, {"error": "Warehouse not found"})
                return
            result = service.change(identifier, parts[3], payload.get("amount"))
            self._json(200, result)

        def _read_json(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 16_384:
                    raise ValueError
                payload = json.loads(self.rfile.read(length))
            except (ValueError, UnicodeDecodeError) as error:
                raise ValueError("Request body must be valid JSON") from error
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object")
            return payload

        def _json(self, status, data):
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self._send(status, body, "application/json; charset=utf-8")

        def _send(self, status, body, content_type):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format_string, *args):  # pylint: disable=arguments-differ
            print(f"{self.address_string()} - {format_string % args}")

    return VarastoHandler


def main():
    address = ("127.0.0.1", 8000)
    server = ThreadingHTTPServer(address, make_handler(WarehouseService()))
    print("Varasto web UI running at http://127.0.0.1:8000 (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
