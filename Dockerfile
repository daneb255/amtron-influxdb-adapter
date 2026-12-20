FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY ./core/settings.py /app/core/settings.py
COPY amtron.py amtron_power.py influx_handler.py scheduler.py /app/

CMD [ "python", "scheduler.py" ]