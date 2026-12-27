# One image recipe for the three services; compose.yaml chooses the service folder and the port.
FROM python:3.14-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# main.py listens only on 127.0.0.1, which cannot be reached from outside a container
CMD uvicorn main:app --host 0.0.0.0 --port $PORT
