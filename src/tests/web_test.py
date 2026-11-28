import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

from web import WarehouseService, make_handler


class TestWarehouseService(unittest.TestCase):
    def setUp(self):
        self.service = WarehouseService()

    def test_create_and_list_warehouse(self):
        created = self.service.create(" Mehu ", 10)

        self.assertEqual(created["name"], "Mehu")
        self.assertEqual(created["capacity"], 10)
        self.assertEqual(self.service.list(), [created])

    def test_add_and_remove_stock(self):
        created = self.service.create("Olut", 10)

        self.service.change(created["id"], "lisaa", 8)
        result = self.service.change(created["id"], "ota", 12)

        self.assertEqual(result["removed"], 8)
        self.assertEqual(result["warehouse"]["saldo"], 0)

    def test_rejects_invalid_warehouse(self):
        for name, capacity in (("", 10), ("Mehu", 0), ("Mehu", float("inf"))):
            with self.subTest(name=name, capacity=capacity):
                with self.assertRaises(ValueError):
                    self.service.create(name, capacity)

    def test_rejects_invalid_amount(self):
        warehouse = self.service.create("Mehu", 10)
        for amount in (0, -1, "invalid", float("nan")):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    self.service.change(warehouse["id"], "lisaa", amount)

    def test_unknown_warehouse_raises_not_found(self):
        with self.assertRaises(KeyError):
            self.service.change(404, "lisaa", 1)


class TestVarastoHttpHandler(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(WarehouseService()))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, payload=None):
        connection = HTTPConnection("127.0.0.1", self.port)
        body = json.dumps(payload) if payload is not None else None
        headers = {"Content-Type": "application/json"} if body else {}
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        result = response.read()
        connection.close()
        content_type = response.getheader("Content-Type", "")
        if "application/json" in content_type:
            result = json.loads(result)
        return response.status, result

    def test_homepage_is_served(self):
        status, body = self.request("GET", "/")

        self.assertEqual(status, 200)
        self.assertIn("<html lang=\"fi\">", body.decode("utf-8"))

    def test_create_list_and_update_over_http(self):
        status, warehouse = self.request("POST", "/api/varastot", {"name": "Mehu", "capacity": 12})
        self.assertEqual(status, 201)

        status, result = self.request("POST", f"/api/varastot/{warehouse['id']}/lisaa", {"amount": 5})
        self.assertEqual(status, 200)
        self.assertEqual(result["warehouse"]["saldo"], 5)

        status, warehouses = self.request("GET", "/api/varastot")
        self.assertEqual(status, 200)
        self.assertEqual(warehouses[0]["saldo"], 5)

    def test_invalid_request_returns_bad_request(self):
        status, result = self.request("POST", "/api/varastot", {"name": "", "capacity": -1})

        self.assertEqual(status, 400)
        self.assertIn("error", result)


if __name__ == "__main__":
    unittest.main()
