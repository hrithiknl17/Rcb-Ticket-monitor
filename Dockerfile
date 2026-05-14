FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY rcb_ticket_monitor.py .

CMD ["python", "-u", "rcb_ticket_monitor.py"]