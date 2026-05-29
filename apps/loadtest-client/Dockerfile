FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY locustfile.py .

ENV TARGET_URL=http://codearts-demo-web.default.svc.cluster.local:8080
ENV LOCUST_OPTS="--headless -u 50 -r 5 --run-time 30m"

CMD locust -f locustfile.py --host "$TARGET_URL" $LOCUST_OPTS
