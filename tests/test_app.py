import unittest
import app as watering


class DashboardApiTests(unittest.TestCase):
    def setUp(self):
        watering.SIMULATION_MODE = True
        with watering.state_lock:
            watering.latest.update({
                "moisture": 55, "temperature": 25.0, "pump": "OFF",
                "mode": "AUTO", "connected": True, "simulation": True,
                "updated": "test", "error": None
            })
        self.client = watering.app.test_client()

    def test_dashboard_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Smart Garden", response.data)

    def test_data_includes_simulation_and_threshold(self):
        response = self.client.get("/api/data")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertTrue(data["simulation"])
        self.assertEqual(data["threshold"], watering.MOISTURE_THRESHOLD)
        self.assertIn("history", data)

    def test_health_endpoint(self):
        self.assertTrue(self.client.get("/api/health").get_json()["ok"])

    def test_rejects_invalid_mode(self):
        response = self.client.post("/api/mode", json={"mode": "UNKNOWN"})
        self.assertEqual(response.status_code, 400)

    def test_manual_pump_controls(self):
        response = self.client.post("/api/mode", json={"mode": "MANUAL"})
        self.assertEqual(response.status_code, 200)
        response = self.client.post("/api/pump", json={"action": "ON"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["pump"], "ON")

    def test_pump_requires_manual_mode(self):
        response = self.client.post("/api/pump", json={"action": "ON"})
        self.assertEqual(response.status_code, 409)


if __name__ == "__main__":
    unittest.main()
