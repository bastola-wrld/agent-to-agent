from locust import HttpUser, task, between


class A2AUser(HttpUser):
    wait_time = between(1, 3)

    @task(10)
    def solve_problem(self):
        self.client.post(
            "/solve",
            json={
                "problem": "Check order status for order 1 and report any shipment or payment issues."
            },
            timeout=60,
        )

    @task(3)
    def reindex_rag(self):
        self.client.post("/reindex-rag", timeout=120)


# Baseline: run locust with 50 users and capture p95 latency / error rate via the UI.
# Use: `locust -f locustfile.py --host=http://localhost:8000`
