import json, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from fastapi.testclient import TestClient

from main import app


class Stub(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.dumps({"path": self.path, "auth": self.headers["Authorization"],
                           "body": self.rfile.read(int(self.headers["Content-Length"])).decode()}).encode()
        self.send_response(201)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class GatewayTest(unittest.TestCase):
    def test_gateway(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with TestClient(app) as c:
            self.assertEqual(c.post("/products", content="x").status_code, 503)
            c.post("/registry/register", json={"name": "catalog-service",
                   "url": f"http://127.0.0.1:{server.server_port}"})
            r = c.post("/products/1?q=a&q=b", content="abc", headers={"Authorization": "Bearer t"})
            self.assertEqual(r.status_code, 201)
            self.assertEqual(r.json(), {"path": "/products/1?q=a&q=b", "auth": "Bearer t", "body": "abc"})
            self.assertNotIn("access-control-allow-origin", r.headers)
            server.shutdown()
            server.server_close()
            self.assertEqual(c.post("/products", content="x").status_code, 503)
            self.assertEqual(c.get("/inconnu").status_code, 404)


if __name__ == "__main__":
    unittest.main()
