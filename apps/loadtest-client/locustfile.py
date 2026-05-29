"""Locust load test for CodeArts Demo Web Service."""

import os
import random

from locust import HttpUser, between, task


class WebServiceUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        self.client.get("/")

    @task(5)
    def health_check(self):
        self.client.get("/health")

    @task(3)
    def get_info(self):
        self.client.get("/api/info")

    @task(2)
    def cpu_load(self):
        self.client.post(
            "/api/compute",
            json={
                "duration": random.randint(3, 8),
                "complexity": random.randint(5000, 15000),
            },
        )

    @task(1)
    def memory_load(self):
        self.client.post(
            "/api/memory",
            json={
                "size_mb": random.randint(50, 200),
                "duration": random.randint(5, 15),
            },
        )
