FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY core ./core
ENV FREYA_DATA_DIR=/data FREYA_HOST=0.0.0.0 FREYA_PORT=8765
VOLUME ["/data"]
EXPOSE 8765
CMD ["python", "core/run.py"]
