FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install -r requirements.txt
COPY backend /app
ENV PORT=8000
CMD ["uvicorn", "app.main:APP", "--host", "0.0.0.0", "--port", "8000"]